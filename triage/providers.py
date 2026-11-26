"""Clientes para proveedores compatibles con la API de OpenAI.

Todos los proveedores elegidos (Gemini, Groq, OpenRouter y Ollama)
exponen un endpoint compatible, así que cambia solo la base URL y la key.

Incluye:
- auto-detección del proveedor disponible,
- resolución de fallback,
- caché de clientes,
- prueba de conexión,
- llamada de chat con historial.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any

from .mock import mock_triage


class ProviderError(RuntimeError):
    """Error de configuración, red o cuota del proveedor."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    label: str
    base_url: str | None
    api_key_env: str | None
    default_model: str
    requires_key: bool
    supports_json_mode: bool
    docs_url: str


PROVIDERS: dict[str, ProviderConfig] = {
    "mock": ProviderConfig(
        name="mock",
        label="Mock offline",
        base_url=None,
        api_key_env=None,
        default_model="mock",
        requires_key=False,
        supports_json_mode=False,
        docs_url="",
    ),
    "gemini": ProviderConfig(
        name="gemini",
        label="Google Gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        api_key_env="GEMINI_API_KEY",
        default_model="gemini-3.1-flash-lite",
        requires_key=True,
        supports_json_mode=True,
        docs_url="https://aistudio.google.com/apikey",
    ),
    "groq": ProviderConfig(
        name="groq",
        label="Groq",
        base_url="https://api.groq.com/openai/v1",
        api_key_env="GROQ_API_KEY",
        default_model="qwen/qwen3.8-27b",
        requires_key=True,
        supports_json_mode=True,
        docs_url="https://console.groq.com/keys",
    ),
    "openrouter": ProviderConfig(
        name="openrouter",
        label="OpenRouter",
        base_url="https://openrouter.ai/api/v1",
        api_key_env="OPENROUTER_API_KEY",
        default_model="meta-llama/llama-3.3-70b-instruct:free",  # verificar ID vigente
        requires_key=True,
        supports_json_mode=True,
        docs_url="https://openrouter.ai/keys",
    ),
    "ollama": ProviderConfig(
        name="ollama",
        label="Ollama local",
        base_url="http://localhost:11434/v1",
        api_key_env="OLLAMA_API_KEY",
        default_model="llama3.2",
        requires_key=False,
        supports_json_mode=True,
        docs_url="https://ollama.com/download",
    ),
}

DEFAULT_PROVIDER_ORDER = ("gemini", "groq", "openrouter")


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name, default) or ""
    return value.strip().lstrip("\ufeff")


def get_provider(name: str) -> ProviderConfig:
    try:
        return PROVIDERS[name]
    except KeyError as exc:
        raise ProviderError(f"Proveedor desconocido: {name}") from exc


def provider_requires_key(config: ProviderConfig) -> bool:
    return config.requires_key


def provider_key_present(config: ProviderConfig) -> bool:
    if not config.requires_key:
        return True
    return bool(_env(config.api_key_env or ""))


def configured_provider_name() -> str:
    configured = _env("LLM_PROVIDER", "mock").lower()
    return configured if configured in PROVIDERS else "mock"


def default_provider_name() -> str:
    """Proveedor con el que arranca la app.

    Respeta LLM_PROVIDER si tiene key; si no, busca Gemini, Groq u OpenRouter.
    """

    configured = configured_provider_name()
    if configured != "mock":
        config = PROVIDERS[configured]
        if configured == "ollama" or provider_key_present(config):
            return configured

    for name in DEFAULT_PROVIDER_ORDER:
        if provider_key_present(PROVIDERS[name]):
            return name
    return "mock"


def default_model_name(provider: str) -> str:
    """Modelo inicial para un proveedor.

    LLM_MODEL solo se usa si coincide con el proveedor configurado; así,
    al bajar a un fallback no se arrastra un modelo de otro proveedor.
    """

    configured_provider = configured_provider_name()
    configured_model = _env("LLM_MODEL")
    if (
        provider == configured_provider
        and configured_model
        and configured_model.lower() != "mock"
    ):
        return configured_model
    return PROVIDERS[provider].default_model


def fallback_provider_name(primary: str) -> str | None:
    """Primer proveedor disponible distinto del primario."""

    if primary == "mock":
        return None

    configured = _env("LLM_FALLBACK").lower()
    candidates: list[str] = []
    if configured in PROVIDERS and configured not in {"mock", primary}:
        candidates.append(configured)

    for name in DEFAULT_PROVIDER_ORDER:
        if name != primary and name not in candidates:
            candidates.append(name)

    for name in candidates:
        if provider_key_present(PROVIDERS[name]):
            return name
    return None


def fallback_model_name(provider: str) -> str:
    configured_fallback = _env("LLM_FALLBACK").lower()
    configured_model = _env("LLM_FALLBACK_MODEL")
    if provider == configured_fallback and configured_model:
        return configured_model
    return PROVIDERS[provider].default_model


def set_runtime_api_key(provider: str, key: str) -> None:
    config = get_provider(provider)
    if config.api_key_env and key.strip():
        os.environ[config.api_key_env] = key.strip()
        clear_client_cache()


def resolve_api_key(config: ProviderConfig) -> str:
    if config.name == "ollama":
        return _env("OLLAMA_API_KEY", "ollama")
    if not config.api_key_env:
        return "no-key"
    key = _env(config.api_key_env)
    if not key:
        raise ProviderError(
            f"Falta {config.api_key_env}. Configúrala en .env o pégala en la barra lateral.",
            retryable=True,
        )
    return key


_CLIENTS: dict[tuple[str, str, str], Any] = {}


def clear_client_cache() -> None:
    _CLIENTS.clear()


def _get_client(
    config: ProviderConfig,
    api_key: str,
    base_url: str | None,
) -> Any:
    cache_key = (config.name, api_key, base_url or "")
    cached = _CLIENTS.get(cache_key)
    if cached is not None:
        return cached

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ProviderError(
            "Falta el paquete openai. Ejecuta: pip install -r requirements.txt"
        ) from exc

    client_kwargs: dict[str, object] = {
        "api_key": api_key,
        "base_url": base_url,
        "timeout": 60.0,
        "max_retries": 1,
    }
    if config.name == "openrouter":
        client_kwargs["default_headers"] = {
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Triage de bugs con LLM",
        }

    client = OpenAI(**client_kwargs)
    _CLIENTS[cache_key] = client
    return client


def _base_url(config: ProviderConfig) -> str | None:
    if config.name == "ollama":
        return _env("OLLAMA_BASE_URL", config.base_url or "")
    return config.base_url


def _is_json_mode_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return "response_format" in text or "json_object" in text or "json mode" in text


_RETRYABLE_MARKERS = (
    "429",
    "rate limit",
    "timeout",
    "timed out",
    "503",
    "502",
    "500",
    "connection",
    "overloaded",
    "temporarily unavailable",
    "service unavailable",
)


def _is_retryable(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(marker in text for marker in _RETRYABLE_MARKERS)


def _friendly_error(config: ProviderConfig, exc: Exception) -> str:
    text = str(exc)
    lowered = text.lower()
    if "401" in lowered or "unauthorized" in lowered or "invalid api key" in lowered:
        return f"{config.label}: API key inválida o vencida. Revisa {config.api_key_env}."
    if "429" in lowered or "rate limit" in lowered:
        return f"{config.label}: límite de uso alcanzado. Espera un momento o cambia de modelo."
    if "timeout" in lowered or "timed out" in lowered:
        return f"{config.label}: el proveedor no respondió a tiempo. Reintenta o usa otro modelo."
    if "model" in lowered and (
        "not found" in lowered
        or "does not exist" in lowered
        or "model_not_found" in lowered
    ):
        return f"{config.label}: el modelo configurado no existe. Verifica el ID vigente."
    return f"{config.label}: error al llamar al modelo. Detalle: {text[:300]}"


def _create_completion(
    config: ProviderConfig,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
    max_tokens: int,
    json_mode: bool,
) -> tuple[str, int, int]:
    api_key = resolve_api_key(config)
    client = _get_client(config, api_key, _base_url(config))

    request: dict[str, object] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if config.supports_json_mode and json_mode:
        request["response_format"] = {"type": "json_object"}

    try:
        response = client.chat.completions.create(**request)
    except Exception as exc:
        if config.supports_json_mode and json_mode and _is_json_mode_error(exc):
            request.pop("response_format", None)
            try:
                response = client.chat.completions.create(**request)
            except Exception as retry_exc:
                raise ProviderError(
                    _friendly_error(config, retry_exc),
                    retryable=_is_retryable(retry_exc),
                ) from retry_exc
        else:
            raise ProviderError(
                _friendly_error(config, exc),
                retryable=_is_retryable(exc),
            ) from exc

    content = response.choices[0].message.content or ""
    if isinstance(content, list):
        content = "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    content = str(content).strip()
    if not content:
        raise ProviderError(
            f"{config.label}: el modelo devolvió una respuesta vacía.",
            retryable=True,
        )

    usage = response.usage
    prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
    completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
    return content, prompt_tokens, completion_tokens


def call_llm(
    provider: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.0,
    max_tokens: int = 900,
    json_mode: bool = True,
) -> tuple[str, int, int]:
    """Devuelve (contenido, prompt_tokens, completion_tokens)."""

    config = get_provider(provider)
    if config.name == "mock":
        return json.dumps(mock_triage(user_prompt), ensure_ascii=False), 0, 0

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    return _create_completion(
        config,
        model,
        messages,
        temperature,
        max_tokens,
        json_mode,
    )


def _mock_chat_reply(messages: list[dict[str, str]]) -> str:
    question = messages[-1]["content"] if messages else ""
    return (
        "Modo mock: no hay un LLM conectado. "
        f"Tu pregunta fue: {question[:180]}. "
        "Configura Gemini o Groq para obtener una respuesta real."
    )


def call_chat(
    provider: str,
    model: str,
    messages: list[dict[str, str]],
    temperature: float = 0.2,
    max_tokens: int = 700,
) -> tuple[str, int, int]:
    """Llamada de chat con historial. Devuelve (contenido, tokens_in, tokens_out)."""

    config = get_provider(provider)
    if config.name == "mock":
        return _mock_chat_reply(messages), 0, 0
    return _create_completion(
        config,
        model,
        messages,
        temperature,
        max_tokens,
        json_mode=False,
    )


def test_connection(provider: str, model: str) -> tuple[bool, str, float]:
    """Prueba mínima de conexión. Devuelve (ok, mensaje, latencia_ms)."""

    started = time.perf_counter()
    try:
        if provider == "mock":
            return True, "Mock offline listo (sin llamada externa).", 0.0

        content, _, _ = call_llm(
            provider=provider,
            model=model,
            system_prompt="Responde con una sola palabra.",
            user_prompt="Responde OK.",
            temperature=0.0,
            max_tokens=64,
            json_mode=False,
        )
        latency = (time.perf_counter() - started) * 1000
        preview = " ".join(content.split())[:80]
        return True, f"Conexión OK. Respuesta: {preview}", latency
    except Exception as exc:
        latency = (time.perf_counter() - started) * 1000
        return False, str(exc), latency
