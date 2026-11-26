"""Parseo robusto de la respuesta del LLM.

Los modelos a veces devuelven markdown, alias en español o tipos
inesperados. Este módulo normaliza antes de validar con Pydantic.
"""

from __future__ import annotations

import json
import re
from typing import Any

from .models import TriageResult
from .taxonomy import CATEGORY_LABELS, COMPONENT_LABELS, SEVERITY_LABELS


def extract_json(raw: str) -> dict[str, Any]:
    """Extrae el primer objeto JSON, aunque venga dentro de un bloque markdown."""

    if not raw or not raw.strip():
        raise ValueError("La respuesta del modelo está vacía.")

    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No se encontró un objeto JSON en la respuesta.")
        payload = json.loads(text[start : end + 1])

    if not isinstance(payload, dict):
        raise ValueError("La respuesta JSON no es un objeto.")
    return payload


def _normalize_key(value: Any) -> str:
    return re.sub(r"[\s\-]+", "_", str(value).strip().lower())


def _normalize_category(value: Any) -> str:
    key = _normalize_key(value)
    aliases = {
        "funcional": "bug_funcional",
        "functional": "bug_funcional",
        "bug": "bug_funcional",
        "bug_funcional": "bug_funcional",
        "visual": "bug_visual",
        "ui": "bug_visual",
        "ux": "bug_visual",
        "bug_visual": "bug_visual",
        "performance": "rendimiento",
        "rendimiento": "rendimiento",
        "security": "seguridad",
        "seguridad": "seguridad",
        "data": "datos",
        "datos": "datos",
        "database": "datos",
        "infra": "infraestructura",
        "infrastructure": "infraestructura",
        "infraestructura": "infraestructura",
        "other": "otro",
        "otro": "otro",
    }
    result = aliases.get(key, key)
    return result if result in CATEGORY_LABELS else "otro"


def _normalize_severity(value: Any) -> str:
    text = str(value).strip().lower()
    match = re.search(r"p\s*([0-3])", text)
    if match:
        return f"P{match.group(1)}"
    aliases = {
        "crítica": "P0",
        "critica": "P0",
        "bloqueante": "P0",
        "critical": "P0",
        "alta": "P1",
        "high": "P1",
        "media": "P2",
        "medium": "P2",
        "baja": "P3",
        "low": "P3",
    }
    for alias, severity in aliases.items():
        if alias in text:
            return severity
    return "P2"


def _normalize_component(value: Any) -> str:
    key = _normalize_key(value)
    aliases = {
        "front": "frontend",
        "frontend": "frontend",
        "ui": "frontend",
        "back": "backend",
        "backend": "backend",
        "api": "backend",
        "db": "base_de_datos",
        "database": "base_de_datos",
        "base_de_datos": "base_de_datos",
        "auth": "autenticacion",
        "login": "autenticacion",
        "autenticacion": "autenticacion",
        "payment": "pagos",
        "payments": "pagos",
        "pagos": "pagos",
        "reports": "reportes",
        "reportes": "reportes",
        "infra": "infraestructura",
        "infrastructure": "infraestructura",
        "infraestructura": "infraestructura",
        "unknown": "desconocido",
        "desconocido": "desconocido",
    }
    result = aliases.get(key, key)
    return result if result in COMPONENT_LABELS else "desconocido"


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        items = [
            re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
            for line in value.splitlines()
        ]
        items = [item for item in items if item]
        return items or [value.strip()]
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()]


def _as_confidence(value: Any) -> float:
    if isinstance(value, str):
        cleaned = value.strip().replace("%", "")
        number = float(cleaned)
        if "%" in value or number > 1:
            number = number / 100
    else:
        number = float(value)
    return max(0.0, min(1.0, number))


def _as_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "sí", "si", "yes"}
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def normalize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    category = _normalize_category(payload.get("category", "otro"))
    severity = _normalize_severity(payload.get("severity", "P2"))
    component = _normalize_component(payload.get("component", "desconocido"))
    confidence = _as_confidence(payload.get("confidence", 0.5))
    summary = str(payload.get("summary") or "Reporte de bug sin resumen.").strip()
    title = str(payload.get("title") or summary[:80]).strip()
    if len(title) < 5:
        title = "Ticket de bug"
    rationale = str(
        payload.get("rationale")
        or "Clasificación basada en las señales del reporte."
    ).strip()
    if len(rationale) < 10:
        rationale = "Clasificación basada en las señales del reporte."

    return {
        "title": title,
        "category": category,
        "severity": severity,
        "component": component,
        "confidence": confidence,
        "summary": summary,
        "missing_info": _as_list(payload.get("missing_info")),
        "repro_steps": _as_list(payload.get("repro_steps")),
        "suggested_labels": _as_list(payload.get("suggested_labels")),
        "needs_human_review": _as_bool(
            payload.get("needs_human_review"),
            default=severity in ("P0", "P1") or confidence < 0.7,
        ),
        "rationale": rationale,
    }


def parse_triage_result(raw: str) -> TriageResult:
    payload = extract_json(raw)
    return TriageResult.model_validate(normalize_payload(payload))
