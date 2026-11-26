"""Orquestación del triage: redacción, llamada al modelo, validación y métricas."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

from .mock import mock_triage
from .models import TriageResult
from .parsing import parse_triage_result
from .pii import RedactionResult, redact
from .prompts import SYSTEM_PROMPT
from .providers import ProviderError, call_llm, get_provider


class TriageError(RuntimeError):
    """Error controlado que la interfaz puede mostrar al usuario."""


@dataclass
class TriageRun:
    result: TriageResult
    provider: str
    model: str
    raw_response: str
    redacted_text: str
    original_text: str
    redaction_counts: dict[str, int] = field(default_factory=dict)
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    attempts: int = 1
    fallback_used: bool = False
    fallback_reason: str | None = None
    primary_provider: str | None = None
    primary_model: str | None = None


def _price(name: str) -> float:
    try:
        return float(os.getenv(name, "0") or 0)
    except ValueError:
        return 0.0


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    """Costo estimado en USD. Con free tiers, deja los precios en 0."""

    input_price = _price("PRICE_INPUT_PER_1M")
    output_price = _price("PRICE_OUTPUT_PER_1M")
    return (prompt_tokens * input_price + completion_tokens * output_price) / 1_000_000


def run_triage(
    text: str,
    provider: str,
    model: str,
    redact_pii: bool = True,
    max_attempts: int = 2,
) -> TriageRun:
    if not text or not text.strip():
        raise TriageError("El reporte está vacío.")

    config = get_provider(provider)
    redaction = redact(text) if redact_pii else RedactionResult(text=text, counts={})
    base_user_prompt = f"Reporte de bug:\n```\n{redaction.text}\n```"
    user_prompt = base_user_prompt

    started = time.perf_counter()
    total_prompt = 0
    total_completion = 0
    total_cost = 0.0
    last_error: Exception | None = None
    raw = ""

    for attempt in range(1, max_attempts + 1):
        try:
            if config.name == "mock":
                raw = json.dumps(mock_triage(redaction.text), ensure_ascii=False)
                prompt_tokens = 0
                completion_tokens = 0
            else:
                raw, prompt_tokens, completion_tokens = call_llm(
                    provider=config.name,
                    model=model,
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                )

            total_prompt += prompt_tokens
            total_completion += completion_tokens
            total_cost += estimate_cost(prompt_tokens, completion_tokens)

            result = parse_triage_result(raw)
            return TriageRun(
                result=result,
                provider=config.name,
                model=model,
                raw_response=raw,
                redacted_text=redaction.text,
                original_text=text,
                redaction_counts=redaction.counts,
                latency_ms=(time.perf_counter() - started) * 1000,
                prompt_tokens=total_prompt,
                completion_tokens=total_completion,
                cost_usd=total_cost,
                attempts=attempt,
            )
        except ProviderError as exc:
            raise TriageError(str(exc)) from exc
        except Exception as exc:  # JSON inválido o esquema incompleto
            last_error = exc
            user_prompt = (
                f"{base_user_prompt}\n\n"
                "Tu respuesta anterior no fue JSON válido o no cumplió el esquema. "
                f"Error: {exc}. Devuelve SOLO el objeto JSON corregido, sin markdown."
            )

    raise TriageError(
        f"No se pudo obtener un triage válido después de {max_attempts} intentos: {last_error}"
    )


def run_triage_with_fallback(
    text: str,
    provider: str,
    model: str,
    fallback_provider: str | None = None,
    fallback_model: str | None = None,
    redact_pii: bool = True,
) -> TriageRun:
    """Intenta el proveedor principal y, si falla, el de respaldo.

    El fallback se usa en la app y en la demo. La evaluación NO lo usa:
    cada corrida debe quedar asociada a un solo modelo para comparar.
    """

    if not text or not text.strip():
        raise TriageError("El reporte está vacío.")

    try:
        return run_triage(text, provider, model, redact_pii=redact_pii)
    except TriageError as primary_error:
        if not fallback_provider or fallback_provider == provider:
            raise

        fallback_model = fallback_model or get_provider(fallback_provider).default_model
        try:
            run = run_triage(
                text,
                fallback_provider,
                fallback_model,
                redact_pii=redact_pii,
            )
        except TriageError as fallback_error:
            raise TriageError(
                f"Falló {provider} ({primary_error}) y también "
                f"{fallback_provider} ({fallback_error})."
            ) from fallback_error

        run.fallback_used = True
        run.fallback_reason = str(primary_error)
        run.primary_provider = provider
        run.primary_model = model
        return run
