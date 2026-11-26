"""Acceso simple para la mesa de triage.

No reemplaza un sistema de identidad. Es una barrera para que la demo pública
no exponga los reportes entrantes a cualquier visitante.
"""

from __future__ import annotations

import hmac
import os

import streamlit as st

from .theme import notice


def admin_password() -> str:
    return os.getenv("APP_PASSWORD", "").strip()


def admin_required() -> bool:
    return bool(admin_password())


def is_authenticated() -> bool:
    return bool(st.session_state.get("_admin_ok"))


def require_admin() -> bool:
    """Devuelve True si se puede entrar. Si no, dibuja el acceso y devuelve False."""

    if not admin_required() or is_authenticated():
        return True

    st.markdown(
        """
        <div class="auth-shell">
          <div class="auth-brand">
            <span class="side-mark" aria-hidden="true"></span>
            <span class="side-brand-text">Triage<small>Mesa de bugs</small></span>
          </div>
          <p class="auth-eyebrow">Acceso del equipo</p>
          <h1 class="auth-title">Esta mesa recibe reportes reales.</h1>
          <p class="auth-deck">Ingresa la contraseña del equipo para abrir la
          bandeja, triar y revisar las fichas.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("admin_login", clear_on_submit=False):
        password = st.text_input(
            "Contraseña",
            type="password",
            placeholder="Contraseña del equipo",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button(
            "Entrar",
            type="primary",
            width="stretch",
        )

    if submitted:
        if hmac.compare_digest(password, admin_password()):
            st.session_state["_admin_ok"] = True
            st.rerun()
        st.markdown(
            notice(
                "error",
                "Acceso denegado",
                "La contraseña no coincide. Vuelve a intentarlo.",
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        '<p class="auth-foot">Los reportes se guardan redactados. '
        "La decisión final siempre es humana.</p>",
        unsafe_allow_html=True,
    )
    return False


def logout() -> None:
    st.session_state["_admin_ok"] = False
    for key in (
        "active_incoming",
        "active_incoming_id",
        "last_run",
        "chat_history",
        "chat_meta",
        "report_text",
    ):
        st.session_state.pop(key, None)
