"""Puente entre Streamlit Secrets y las variables de entorno.

El dominio de triage no importa Streamlit. Las apps copian aquí solo las claves
que necesitan y el resto del código sigue leyendo `os.getenv`.
"""

from __future__ import annotations

import os

import streamlit as st

KEYS = (
    "SUPABASE_URL",
    "SUPABASE_SERVICE_KEY",
    "SUPABASE_KEY",
    "INTAKE_URL",
    "TRIAGE_INBOX",
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "OPENROUTER_API_KEY",
    "OLLAMA_BASE_URL",
    "OLLAMA_API_KEY",
    "LLM_PROVIDER",
    "LLM_MODEL",
    "LLM_FALLBACK",
    "LLM_FALLBACK_MODEL",
    "PRICE_INPUT_PER_1M",
    "PRICE_OUTPUT_PER_1M",
)


def load_secrets_into_env() -> None:
    for key in KEYS:
        if os.getenv(key, "").strip():
            continue
        try:
            value = st.secrets[key]
        except Exception:
            continue
        if isinstance(value, str) and value.strip():
            os.environ[key] = value.strip()
