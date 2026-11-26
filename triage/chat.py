"""Sesión de seguimiento sobre un ticket ya triado.

El chat mantiene el ticket y el reporte redactado como contexto. No modifica
el ticket automáticamente: explica, redacta y sugiere; la decisión es humana.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from .models import TriageResult
from .pii import redact
from .providers import ProviderError, call_chat, get_provider
from .triage import estimate_cost

MAX_HISTORY_MESSAGES = 8

CHAT_SYSTEM_PROMPT = """Eres un asistente de triage para un equipo de desarrollo de software.
Recibes el ticket actual y el reporte redactado. Responde en español, breve y accionable.

Reglas:
- No inventes datos. Si falta información, dilo.
- No repitas datos personales.
- Responde solo lo que se pregunta. Si la pregunta no pide explícitamente un comentario para Jira ni una respuesta al usuario, no incluyas esas secciones.
- Escala de severidad: P0 = Crítica, P1 = Alta, P2 = Media, P3 = Baja.
- Si el usuario pide cambiar la severidad, categoría o componente, explica el impacto y sugiere volver a triar o ajustar manualmente.
- Si pide una respuesta para el usuario, redáctala en tono claro y profesional.
- Si pide un comentario para Jira, usa formato breve con contexto, impacto y próximos pasos.
- Máximo 180 palabras, salvo que pidan más detalle."""


@dataclass
class ChatReply:
    content: str
    provider: str
    model: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    fallback_used: bool = False
    fallback_reason: str | None = None
    primary_provider: str | None = None
    primary_model: str | None = None


def build_chat_system_prompt(
    result: TriageResult,
    redacted_text: str,
) -> str:
    ticket = json.dumps(result.model_dump(), ensure_ascii=False, indent=2)
    return (
        f"{CHAT_SYSTEM_PROMPT}\n\n"
        f"Ticket actual:\n```json\n{ticket}\n```\n\n"
        f"Reporte redactado:\n```\n{redacted_text}\n```"
    )


def _safe_messages(
    history: list[dict[str, str]] | None,
    question: str,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    for message in (history or [])[-MAX_HISTORY_MESSAGES:]:
        role = message.get("role")
        content = message.get("content", "")
        if role in {"user", "assistant"} and content:
            messages.append(
                {"role": role, "content": redact(content).text}
            )
    messages.append({"role": "user", "content": redact(question).text})
    return messages


def ask_followup(
    question: str,
    result: TriageResult,
    redacted_text: str,
    history: list[dict[str, str]] | None = None,
    provider: str = "mock",
    model: str = "mock",
    fallback_provider: str | None = None,
    fallback_model: str | None = None,
) -> ChatReply:
    """Responde una pregunta de seguimiento con el ticket como contexto."""

    if not question or not question.strip():
        raise ValueError("La pregunta está vacía.")

    system_prompt = build_chat_system_prompt(result, redacted_text)
    messages = [
        {"role": "system", "content": system_prompt},
        *_safe_messages(history, question),
    ]

    started = time.perf_counter()
    try:
        content, prompt_tokens, completion_tokens = call_chat(
            provider,
            model,
            messages,
        )
        used_provider, used_model = provider, model
        fallback_used = False
        fallback_reason: str | None = None
        primary_provider: str | None = None
        primary_model: str | None = None
    except ProviderError as primary_error:
        if not fallback_provider or fallback_provider == provider:
            raise

        fallback_model = fallback_model or get_provider(fallback_provider).default_model
        try:
            content, prompt_tokens, completion_tokens = call_chat(
                fallback_provider,
                fallback_model,
                messages,
            )
        except ProviderError as fallback_error:
            raise ProviderError(
                f"Falló {provider} ({primary_error}) y también "
                f"{fallback_provider} ({fallback_error})."
            ) from fallback_error

        used_provider, used_model = fallback_provider, fallback_model
        fallback_used = True
        fallback_reason = str(primary_error)
        primary_provider, primary_model = provider, model

    latency_ms = (time.perf_counter() - started) * 1000
    return ChatReply(
        content=content.strip(),
        provider=used_provider,
        model=used_model,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cost_usd=estimate_cost(prompt_tokens, completion_tokens),
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
        primary_provider=primary_provider,
        primary_model=primary_model,
    )
