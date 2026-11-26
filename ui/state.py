"""Estado compartido de la app.

Las vistas leen y escriben el mismo `session_state`; los cambios que afectan
la navegación se hacen en callbacks para no tocar un widget ya renderizado.
"""

from __future__ import annotations

import uuid
from typing import Any

import streamlit as st

from triage.models import TriageResult
from triage.providers import (
    default_model_name,
    default_provider_name,
    fallback_model_name,
    fallback_provider_name,
)
from triage.storage import get_ticket
from triage.triage import TriageRun


def init_state() -> None:
    if "provider" not in st.session_state:
        st.session_state["provider"] = default_provider_name()
    if "model" not in st.session_state:
        st.session_state["model"] = default_model_name(st.session_state["provider"])
    if "fallback_enabled" not in st.session_state:
        st.session_state["fallback_enabled"] = True
    if "redact_pii" not in st.session_state:
        st.session_state["redact_pii"] = True
    if "store_raw" not in st.session_state:
        st.session_state["store_raw"] = False
    if "last_run" not in st.session_state:
        st.session_state["last_run"] = None
    if "run_token" not in st.session_state:
        st.session_state["run_token"] = None
    if "saved_run_token" not in st.session_state:
        st.session_state["saved_run_token"] = None
    if "saved_ticket_id" not in st.session_state:
        st.session_state["saved_ticket_id"] = None
    if "eval_report" not in st.session_state:
        st.session_state["eval_report"] = None
    if "report_text" not in st.session_state:
        st.session_state["report_text"] = ""
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []
    if "chat_meta" not in st.session_state:
        st.session_state["chat_meta"] = []
    if "connection_status" not in st.session_state:
        st.session_state["connection_status"] = None
    if "open_ticket_error" not in st.session_state:
        st.session_state["open_ticket_error"] = None
    if "view" not in st.session_state:
        st.session_state["view"] = "Mesa"


def new_ticket() -> None:
    st.session_state["report_text"] = ""
    st.session_state["last_run"] = None
    st.session_state["chat_history"] = []
    st.session_state["chat_meta"] = []
    for key in (
        "active_incoming_id",
        "active_incoming",
        "run_token",
        "saved_run_token",
        "saved_ticket_id",
    ):
        st.session_state.pop(key, None)


def go_to_desk() -> None:
    st.session_state["view"] = "Mesa"


def start_new_ficha() -> None:
    """Limpia la mesa y vuelve a la entrada, desde cualquier vista."""

    new_ticket()
    st.session_state["view"] = "Mesa"


def open_ticket(ticket: dict[str, Any]) -> None:
    try:
        result = TriageResult.model_validate(ticket.get("result", {}))
    except Exception as exc:
        st.session_state["open_ticket_error"] = (
            f"No se pudo abrir la ficha: {exc}"
        )
        return

    st.session_state["last_run"] = TriageRun(
        result=result,
        provider=ticket.get("provider", ""),
        model=ticket.get("model", ""),
        raw_response="",
        redacted_text=ticket.get("redacted_text", ""),
        original_text=ticket.get("raw_text") or ticket.get("redacted_text", ""),
        latency_ms=float(ticket.get("latency_ms", 0.0) or 0.0),
        prompt_tokens=int(ticket.get("prompt_tokens", 0) or 0),
        completion_tokens=int(ticket.get("completion_tokens", 0) or 0),
        cost_usd=float(ticket.get("cost_usd", 0.0) or 0.0),
    )
    st.session_state["report_text"] = (
        ticket.get("raw_text") or ticket.get("redacted_text", "")
    )
    st.session_state["chat_history"] = []
    st.session_state["chat_meta"] = []
    st.session_state["open_ticket_error"] = None
    st.session_state.pop("active_incoming_id", None)
    st.session_state.pop("active_incoming", None)
    token = uuid.uuid4().hex
    st.session_state["run_token"] = token
    st.session_state["saved_run_token"] = token
    st.session_state["saved_ticket_id"] = int(ticket.get("id", 0)) or None
    st.session_state["view"] = "Mesa"


def open_ticket_by_id(ticket_id: int) -> None:
    ticket = get_ticket(ticket_id)
    if ticket:
        open_ticket(ticket)


def fallback_context() -> tuple[str | None, str | None]:
    provider = st.session_state.get("provider", "mock")
    if not st.session_state.get("fallback_enabled") or provider == "mock":
        return None, None
    name = fallback_provider_name(provider)
    if not name:
        return None, None
    return name, fallback_model_name(name)


def flash(message: str, kind: str = "ok", title: str = "Listo") -> None:
    st.session_state["_flash"] = (kind, title, message)


def pop_flash() -> tuple[str, str, str] | None:
    return st.session_state.pop("_flash", None)
