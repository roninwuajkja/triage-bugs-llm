"""Taxonomía cerrada para el triage de bugs.

Las claves son las que viajan en el JSON y en la base de datos.
Los valores son las etiquetas que se muestran en la interfaz.
"""

from __future__ import annotations

CATEGORY_LABELS: dict[str, str] = {
    "bug_funcional": "Bug funcional",
    "bug_visual": "Bug visual",
    "rendimiento": "Rendimiento",
    "seguridad": "Seguridad",
    "datos": "Datos",
    "infraestructura": "Infraestructura",
    "otro": "Otro",
}

SEVERITY_LABELS: dict[str, str] = {
    "P0": "P0 · Crítica",
    "P1": "P1 · Alta",
    "P2": "P2 · Media",
    "P3": "P3 · Baja",
}

COMPONENT_LABELS: dict[str, str] = {
    "frontend": "Frontend",
    "backend": "Backend",
    "base_de_datos": "Base de datos",
    "autenticacion": "Autenticación",
    "pagos": "Pagos",
    "reportes": "Reportes",
    "infraestructura": "Infraestructura",
    "desconocido": "Desconocido",
}

STATUSES: list[str] = ["nuevo", "en_revision", "asignado", "cerrado"]

STATUS_LABELS: dict[str, str] = {
    "nuevo": "Nuevo",
    "en_revision": "En revisión",
    "asignado": "Asignado",
    "cerrado": "Cerrado",
}

SEVERITY_COLORS: dict[str, str] = {
    "P0": "#dc2626",
    "P1": "#ea580c",
    "P2": "#2563eb",
    "P3": "#6b7280",
}
