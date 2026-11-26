"""Barra lateral y navegación del triage."""

from __future__ import annotations

import re
from typing import Any, Mapping

import streamlit as st

from triage import inbox
from triage.storage import list_tickets

from .auth import admin_required, logout
from .state import open_ticket, start_new_ficha
from .theme import esc

VIEWS = ["Mesa", "Cola", "Calibración", "Guía"]


def _plain(text: object, limit: int = 44) -> str:
    value = re.sub(r"[*_`\[\]<>#|]+", " ", str(text or "")).strip()
    value = " ".join(value.split())
    if len(value) > limit:
        value = value[: limit - 1].rstrip() + "..."
    return value or "Sin título"


def _recent_label(ticket: Mapping[str, Any]) -> str:
    result = ticket.get("result") or {}
    severity = str(result.get("severity", "P3"))
    if severity not in {"P0", "P1", "P2", "P3"}:
        severity = "P3"
    title = _plain(result.get("title") or ticket.get("title"), 40)
    return f"#{int(ticket.get('id', 0)):03d} · {severity} · {title}"


def _brand() -> str:
    return (
        '<div class="side-brand">'
        '<span class="side-mark" aria-hidden="true"></span>'
        '<span class="side-brand-text">Triage'
        "<small>Mesa de bugs</small></span>"
        "</div>"
    )


def render_sidebar() -> tuple[str, bool]:
    """Dibuja la barra de 264 px y devuelve la vista y el clic de configuración."""

    tickets = list_tickets(limit=200)
    queue_count = len(tickets)
    new_reports = 0
    if inbox.is_enabled():
        try:
            new_reports = inbox.count_pending()
        except inbox.InboxError:
            new_reports = 0

    with st.sidebar:
        st.markdown(_brand(), unsafe_allow_html=True)

        st.button(
            "Nueva ficha",
            key="side_new",
            on_click=start_new_ficha,
            width="stretch",
        )

        st.markdown('<div class="side-label">Vistas</div>', unsafe_allow_html=True)

        def nav_label(name: str) -> str:
            if name == "Mesa" and new_reports:
                return f"Mesa   ·   {new_reports}"
            if name == "Cola" and queue_count:
                return f"Cola   ·   {queue_count}"
            return name

        view = st.radio(
            "Vista",
            options=VIEWS,
            key="view",
            format_func=nav_label,
            label_visibility="collapsed",
        )

        st.markdown('<div class="side-label">Recientes</div>', unsafe_allow_html=True)
        if tickets:
            for ticket in tickets[:4]:
                result = ticket.get("result") or {}
                severity = str(result.get("severity", "P3")).lower()
                if severity not in {"p0", "p1", "p2", "p3"}:
                    severity = "p3"
                st.button(
                    _recent_label(ticket),
                    key=f"side_ticket_{severity}_{int(ticket.get('id', 0))}",
                    on_click=open_ticket,
                    args=(ticket,),
                    width="stretch",
                )
        else:
            st.markdown(
                '<p class="side-empty">Las fichas guardadas aparecen aquí.</p>',
                unsafe_allow_html=True,
            )

        with st.container(key="side-bottom"):
            fichas = "1 ficha" if queue_count == 1 else f"{queue_count} fichas"
            st.markdown(
                '<div class="side-foot">'
                f"<b>{esc(fichas)}</b> · SQLite local<br>"
                "La decisión es humana."
                "</div>",
                unsafe_allow_html=True,
            )

            config_clicked = st.button(
                "Configuración",
                key="open_config",
                width="stretch",
            )

            if admin_required():
                st.button(
                    "Salir",
                    key="side_logout",
                    on_click=logout,
                    width="stretch",
                )

    return view, config_clicked
