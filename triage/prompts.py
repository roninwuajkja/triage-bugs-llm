"""Carga el prompt versionado desde prompts/triage_v1.md."""

from __future__ import annotations

from pathlib import Path

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "triage_v1.md"

if not PROMPT_PATH.exists():
    raise FileNotFoundError(
        f"No se encontró el prompt en {PROMPT_PATH}. "
        "El archivo prompts/triage_v1.md es parte del proyecto."
    )

SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")
