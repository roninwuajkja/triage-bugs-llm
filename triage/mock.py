"""Proveedor offline determinista.

Sirve para tres cosas:
1. Desarrollar y probar la app sin gastar cuota de API.
2. Tener una línea base de reglas contra la cual comparar a los LLM.
3. Evitar que una demo dependa de internet.
"""

from __future__ import annotations

import re
from typing import Any

from .taxonomy import CATEGORY_LABELS, COMPONENT_LABELS


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def _has(text: str, *words: str) -> bool:
    return any(word in text for word in words)


def _category(text: str) -> str:
    if _has(
        text,
        "fuga",
        "filtración",
        "filtracion",
        "sin autorización",
        "sin autorizacion",
        "datos de otra",
        "contraseña en texto plano",
        "clave en texto plano",
        "vulnerabilidad",
        "xss",
        "sql injection",
        "robo",
    ):
        return "seguridad"
    if _has(
        text,
        "lentísimo",
        "lentisimo",
        "lentísima",
        "lentisima",
        "demora",
        "timeout",
        "tarda",
        "rendimiento",
        "45 segundos",
        "10+ segundos",
        "minutos tarde",
    ):
        return "rendimiento"
    if _has(
        text,
        "servidor",
        "se cayó",
        "se cayo",
        "caída",
        "caida",
        "deploy",
        "despliegue",
        "certificado",
        "backup",
        "respaldo",
        "monitoreo",
        "503",
        "contenedor",
    ):
        return "infraestructura"
    if _has(
        text,
        "no coincide",
        "duplicado",
        "se duplica",
        "datos incorrectos",
        "se borró",
        "se borro",
        "pérdida de datos",
        "perdida de datos",
        "decimales",
        "un día antes",
    ):
        return "datos"
    if _has(
        text,
        "color",
        "diseño",
        "diseno",
        "se ve",
        "borrosa",
        "recortada",
        "logo",
        "texto cortado",
        "estilo",
        "modo oscuro",
        "caracteres raros",
    ):
        return "bug_visual"
    if _has(
        text,
        "error",
        "falla",
        "no funciona",
        "no puedo",
        "no puede",
        "no carga",
        "se cierra",
        "excepción",
        "excepcion",
        "crash",
        "no hace nada",
        "no aparece",
        "no encuentra",
        "no devuelve",
        "permite",
        "se pierde",
        "queda en blanco",
        "queda pendiente",
        "ya existe",
        "401",
    ):
        return "bug_funcional"
    return "otro"


def _severity(text: str) -> str:
    if _has(
        text,
        "pérdida de datos",
        "perdida de datos",
        "fuga",
        "filtración",
        "filtracion",
        "datos de otra empresa",
        "contraseña en texto plano",
        "clave en texto plano",
        "todos los usuarios",
        "caída total",
        "caida total",
        "servidor de producción se cayó",
        "servidor de produccion se cayo",
        "producción se cayó",
        "produccion se cayo",
        "no hay respaldo",
        "robo",
    ):
        return "P0"
    if _has(
        text,
        "no puedo entrar",
        "no puede entrar",
        "no puedo pagar",
        "no se puede pagar",
        "no podemos cobrar",
        "pago",
        "pagar",
        "checkout",
        "login",
        "contraseña",
        "clave",
        "no aparece",
        "no funciona",
        "bloquea",
        "no se envía",
        "no se envia",
        "urgente",
        "cliente no pudo",
        "duplica",
        "no coincide",
        "certificado vencido",
        "backup",
        "se cayó",
        "se cayo",
        "lentísima",
        "lentisima",
        "45 segundos",
        "monitoreo",
        "401",
        "ya existe",
    ):
        return "P1"
    if _has(
        text,
        "a veces",
        "algunos",
        "intermitente",
        "lento",
        "demora",
        "tarda",
        "solo en",
        "en safari",
        "un día antes",
        "decimales",
        "caracteres raros",
        "se pierde",
        "no encuentra",
        "minutos tarde",
        "se cierra",
        "permite",
    ):
        return "P2"
    if _has(
        text,
        "color",
        "texto",
        "logo",
        "diseño",
        "diseno",
        "ortografía",
        "ortografia",
        "mejora",
        "cosmético",
        "cosmetico",
        "política de privacidad",
        "politica de privacidad",
        "borrosa",
        "recortada",
    ):
        return "P3"
    return "P2"


def _component(text: str) -> str:
    if "base de datos" in text and _has(text, "contraseña", "clave"):
        return "base_de_datos"
    if "base de datos" in text and _has(text, "se duplica", "duplicado"):
        return "base_de_datos"
    if _has(text, "monitoreo", "endpoint de salud"):
        return "infraestructura"
    if _has(
        text,
        "contraseña",
        "clave",
        "login",
        "entrar",
        "registro",
        "email ya existe",
        "sesión",
        "sesion",
        "token",
        "401",
    ):
        return "autenticacion"
    if _has(
        text,
        "pago",
        "pagar",
        "tarjeta",
        "cobrar",
        "checkout",
        "suscripción",
        "suscripcion",
        "factura",
    ):
        return "pagos"
    if _has(text, "base de datos", "sql", "se duplica", "duplicado"):
        return "base_de_datos"
    if _has(text, "reporte", "exportar", "pdf", "totales", "fila"):
        return "reportes"
    if _has(
        text,
        "servidor",
        "deploy",
        "despliegue",
        "certificado",
        "503",
        "contenedor",
        "producción",
        "produccion",
        "backup",
        "respaldo",
    ):
        return "infraestructura"
    if _has(
        text,
        "api",
        "endpoint",
        "backend",
        "servicio",
        "correo",
        "sql injection",
        "lentísima",
        "lentisima",
        "timeout",
        "búsqueda",
        "busqueda",
        "datos de otra",
    ):
        return "backend"
    if _has(
        text,
        "pantalla",
        "botón",
        "boton",
        "formulario",
        "color",
        "diseño",
        "diseno",
        "foto",
        "texto",
        "tabla",
        "filtro",
        "búsqueda",
        "busqueda",
        "mobile",
        "safari",
        "chrome",
        "navegador",
        "app",
        "precio",
        "carrito",
        "política",
        "politica",
        "caracteres",
    ):
        return "frontend"
    return "desconocido"


def _title(text: str) -> str:
    first = re.split(r"(?<=[.!?])\s+|\n", text.strip())[0].strip()
    title = first[:90].strip()
    return title if len(title) >= 5 else "Ticket de bug sin título"


def _summary(text: str, category: str, component: str) -> str:
    clean = " ".join(text.split())
    excerpt = clean[:160].strip()
    if len(clean) > 160:
        excerpt += "..."
    return (
        f"Reporte de {CATEGORY_LABELS[category].lower()} en "
        f"{COMPONENT_LABELS[component].lower()}: {excerpt}"
    )


def _missing_info(text: str) -> list[str]:
    missing: list[str] = []
    if len(text) < 120:
        missing.append("Descripción más detallada del comportamiento observado")
    if not re.search(r"(paso|reproduc|1\.|2\.|3\.)", text):
        missing.append("Pasos para reproducir el problema")
    if not re.search(
        r"(chrome|firefox|safari|edge|android|ios|windows|mac|navegador|versión|version)",
        text,
    ):
        missing.append("Entorno y versión donde ocurre")
    if not re.search(r"(esperaba|debería|deberia|en vez|en lugar|resultado esperado)", text):
        missing.append("Resultado esperado")
    if not re.search(r"(siempre|a veces|intermitente|cada|desde|ayer|hoy)", text):
        missing.append("Frecuencia y fecha de inicio")
    return missing[:6]


def _repro_steps() -> list[str]:
    return [
        "Ingresar a la aplicación con el usuario afectado.",
        "Realizar la acción descrita en el reporte.",
        "Observar el comportamiento y registrar el mensaje de error.",
    ]


def _confidence(text: str, category: str, component: str, severity: str) -> float:
    score = 0.58
    if category != "otro":
        score += 0.12
    if component != "desconocido":
        score += 0.08
    if len(text) > 100:
        score += 0.04
    if severity in ("P0", "P1"):
        score += 0.03
    return round(min(score, 0.88), 2)


def mock_triage(text: str) -> dict[str, Any]:
    """Devuelve un JSON con la misma forma que el esquema real."""

    normalized = _norm(text)
    category = _category(normalized)
    severity = _severity(normalized)
    component = _component(normalized)
    confidence = _confidence(normalized, category, component, severity)
    return {
        "title": _title(text),
        "category": category,
        "severity": severity,
        "component": component,
        "confidence": confidence,
        "summary": _summary(text, category, component),
        "missing_info": _missing_info(normalized),
        "repro_steps": _repro_steps(),
        "suggested_labels": [category, component, severity.lower()],
        "needs_human_review": (
            severity in ("P0", "P1")
            or confidence < 0.7
            or category in ("seguridad", "datos")
        ),
        "rationale": (
            f"Se clasificó como {category} por las señales del reporte; "
            f"la severidad {severity} refleja el impacto descrito y el "
            f"componente {component} es el más probable."
        ),
    }
