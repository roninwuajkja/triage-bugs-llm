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
    "APP_PASSWORD",
    "INTAKE_URL",
    "TRIAGE_INBOX",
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
