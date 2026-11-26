"""Redacción best-effort de datos personales antes de enviar al LLM.

No reemplaza una revisión humana: cubre los patrones más comunes en
reportes de soporte (email, RUT, teléfono, IP, secretos y URLs con tokens).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RedactionResult:
    text: str
    counts: dict[str, int] = field(default_factory=dict)


EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

RUT_RE = re.compile(
    r"\b\d{1,2}(?:\.\d{3}){2}-[\dkK]\b"
    r"|\b\d{7,8}-[\dkK]\b"
)

PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?56\s?)?"
    r"(?:9\s?\d{4}\s?\d{4}|2\s?\d{4}\s?\d{4})"
    r"(?!\d)"
)

IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

SECRET_RE = re.compile(
    r"\b(?:"
    r"sk-[A-Za-z0-9_-]{20,}"
    r"|ghp_[A-Za-z0-9]{20,}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}"
    r"|Bearer\s+[A-Za-z0-9._-]{20,}"
    r")\b"
)

URL_SECRET_RE = re.compile(
    r"(https?://[^\s]*?(?:token|key|password|secret|api_key)=)([^\s&]+)",
    re.IGNORECASE,
)


def _add(counts: dict[str, int], key: str, amount: int) -> None:
    if amount:
        counts[key] = counts.get(key, 0) + amount


def _redact_ip(match: re.Match[str]) -> str:
    parts = match.group(0).split(".")
    if len(parts) == 4 and all(0 <= int(part) <= 255 for part in parts):
        return "[IP]"
    return match.group(0)


def _redact_url_secret(match: re.Match[str]) -> str:
    return f"{match.group(1)}[REDACTADO]"


def redact(text: str) -> RedactionResult:
    """Reemplaza PII por marcadores y devuelve cuántos reemplazos hizo."""

    counts: dict[str, int] = {}

    text, n = SECRET_RE.subn("[SECRETO]", text)
    _add(counts, "secretos", n)

    text, n = URL_SECRET_RE.subn(_redact_url_secret, text)
    _add(counts, "URLs con credenciales", n)

    text, n = EMAIL_RE.subn("[EMAIL]", text)
    _add(counts, "emails", n)

    text, n = RUT_RE.subn("[RUT]", text)
    _add(counts, "RUT", n)

    text, n = PHONE_RE.subn("[TELEFONO]", text)
    _add(counts, "teléfonos", n)

    text, n = IP_RE.subn(_redact_ip, text)
    _add(counts, "IPs", n)

    return RedactionResult(text=text, counts=counts)
