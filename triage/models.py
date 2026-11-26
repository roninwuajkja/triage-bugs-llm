"""Esquema de salida del triage.

La validación con Pydantic es la barrera que evita que un JSON incompleto
o inventado llegue a la interfaz y a la base de datos.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal[
    "bug_funcional",
    "bug_visual",
    "rendimiento",
    "seguridad",
    "datos",
    "infraestructura",
    "otro",
]

Severity = Literal["P0", "P1", "P2", "P3"]

Component = Literal[
    "frontend",
    "backend",
    "base_de_datos",
    "autenticacion",
    "pagos",
    "reportes",
    "infraestructura",
    "desconocido",
]


class TriageResult(BaseModel):
    """Resultado estructurado que devuelve el LLM."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    title: str = Field(min_length=5, max_length=120)
    category: Category
    severity: Severity
    component: Component
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str = Field(min_length=10, max_length=400)
    missing_info: list[str] = Field(default_factory=list, max_length=6)
    repro_steps: list[str] = Field(default_factory=list, max_length=6)
    suggested_labels: list[str] = Field(default_factory=list, max_length=8)
    needs_human_review: bool
    rationale: str = Field(min_length=10, max_length=500)

    @field_validator("missing_info", "repro_steps", "suggested_labels")
    @classmethod
    def _clean_list(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            item = value.strip()
            if item and item not in cleaned:
                cleaned.append(item)
        return cleaned
