from __future__ import annotations

from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from triage.providers import (
    PROVIDERS,
    ProviderConfig,
    clear_client_cache,
    default_model_name,
    default_provider_name,
    fallback_model_name,
    fallback_provider_name,
    provider_key_present,
    provider_requires_key,
    set_runtime_api_key,
    test_connection,
)
from triage.storage import init_db
from ui.auth import require_admin
from ui.chrome import render_sidebar
from ui.secrets import load_secrets_into_env
from ui.state import init_state, pop_flash
from ui.theme import esc, inject_css, notice
from ui.views import render_calibration, render_desk, render_guide, render_queue

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Triage de bugs",
    page_icon="◐",
    layout="wide",
    initial_sidebar_state="auto",
)


@st.cache_resource
def _load_env_once() -> bool:
    """Carga .env una vez por proceso.

    override=True permite que las keys del archivo ganen sobre variables
    vacías que hayan quedado de una ejecución anterior.
    """

    load_dotenv(override=True)
    return True


_load_env_once()
load_secrets_into_env()
init_db()
inject_css()

if not require_admin():
    st.stop()

init_state()


def _sync_dialog_model() -> None:
    st.session_state["dlg_model"] = PROVIDERS[st.session_state["dlg_provider"]].default_model
    st.session_state["connection_status"] = None


def _clear_connection_status() -> None:
    st.session_state["connection_status"] = None


def _reload_env() -> None:
    _load_env_once.clear()
    clear_client_cache()
    st.session_state["provider"] = default_provider_name()
    st.session_state["model"] = default_model_name(st.session_state["provider"])
    st.session_state["connection_status"] = None
    st.session_state["eval_report"] = None


def _reload_env_dialog() -> None:
    _reload_env()
    st.session_state["dlg_provider"] = st.session_state["provider"]
    st.session_state["dlg_model"] = st.session_state["model"]


def _render_key_input(config: ProviderConfig) -> None:
    if not provider_requires_key(config):
        st.caption("Este proveedor no requiere API key.")
        return

    if provider_key_present(config):
        st.markdown(
            notice(
                "ok",
                "API key detectada",
                f"Variable <b>{esc(config.api_key_env)}</b>.",
            ),
            unsafe_allow_html=True,
        )
        with st.expander("Cambiar API key"):
            key = st.text_input(
                "Nueva key",
                type="password",
                key=f"key_change_{config.name}",
            )
            if key:
                set_runtime_api_key(config.name, key)
                st.session_state["connection_status"] = None
                st.caption("Key actualizada en memoria.")
    else:
        key = st.text_input(
            "API key (solo esta sesión)",
            type="password",
            key=f"key_input_{config.name}",
            help=f"También puedes definir {config.api_key_env} en el archivo .env",
        )
        if key:
            set_runtime_api_key(config.name, key)
            st.session_state["connection_status"] = None
            st.caption("Key cargada en memoria. No se guarda en disco.")


@st.dialog("Configuración")
def _config_dialog() -> None:
    st.caption(
        "Proveedor, modelo, credenciales y privacidad. Estos datos no se "
        "muestran en el taller. Los cambios se aplican al guardar."
    )

    durable_provider = st.session_state.get("provider", "mock")
    if durable_provider not in PROVIDERS:
        durable_provider = "mock"

    dialog_defaults = {
        "dlg_provider": durable_provider,
        "dlg_model": st.session_state.get("model", ""),
        "dlg_fallback": bool(st.session_state.get("fallback_enabled", True)),
        "dlg_redact": bool(st.session_state.get("redact_pii", True)),
        "dlg_store_raw": bool(st.session_state.get("store_raw", False)),
    }
    if st.session_state.get("_config_open"):
        st.session_state.update(dialog_defaults)
        st.session_state["_config_open"] = False
    for key, value in dialog_defaults.items():
        st.session_state.setdefault(key, value)

    st.selectbox(
        "Proveedor",
        options=list(PROVIDERS.keys()),
        format_func=lambda name: PROVIDERS[name].label,
        key="dlg_provider",
        on_change=_sync_dialog_model,
    )
    st.text_input(
        "Modelo",
        key="dlg_model",
        on_change=_clear_connection_status,
        help="El ID exacto lo entrega cada proveedor. Verifica el vigente en su consola.",
    )

    selected_provider = st.session_state.get("dlg_provider", durable_provider)
    config = PROVIDERS[selected_provider]
    _render_key_input(config)

    if st.button("Probar conexión", key="test_connection", width="stretch"):
        with st.spinner("Probando conexión..."):
            ok, message, latency = test_connection(
                selected_provider,
                st.session_state.get("dlg_model", ""),
            )
        st.session_state["connection_status"] = (ok, message, latency)

    connection_status = st.session_state.get("connection_status")
    if connection_status:
        ok, message, latency = connection_status
        if ok:
            st.markdown(
                notice(
                    "ok",
                    "Conexión",
                    f"{esc(message)} ({latency:.0f} ms)",
                ),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                notice("error", "Sin conexión", esc(message)),
                unsafe_allow_html=True,
            )

    st.checkbox(
        "Fallback automático",
        key="dlg_fallback",
        help="Si el proveedor principal falla, intenta el otro proveedor disponible.",
        disabled=selected_provider == "mock",
    )
    fallback_name = (
        fallback_provider_name(selected_provider)
        if st.session_state.get("dlg_fallback") and selected_provider != "mock"
        else None
    )
    if fallback_name:
        st.caption(
            f"Respaldo: {PROVIDERS[fallback_name].label} · "
            f"`{fallback_model_name(fallback_name)}`"
        )
    elif selected_provider != "mock":
        st.caption("Respaldo: sin proveedor alternativo con key.")

    st.divider()
    st.checkbox(
        "Redactar PII antes de enviar",
        key="dlg_redact",
        help="Emails, RUT, teléfonos, IPs, secretos y URLs con credenciales.",
    )
    st.checkbox(
        "Guardar texto original (no recomendado)",
        key="dlg_store_raw",
        help="Por defecto solo se guarda el texto redactado en SQLite.",
    )

    st.divider()
    st.button(
        "Recargar configuración (.env)",
        on_click=_reload_env_dialog,
        width="stretch",
        help="Vuelve a leer .env y detecta el proveedor disponible.",
    )
    if config.docs_url:
        st.markdown(f"[Documentación del proveedor]({config.docs_url})")

    if st.button(
        "Guardar y cerrar",
        type="primary",
        key="save_config",
        width="stretch",
    ):
        st.session_state["provider"] = st.session_state["dlg_provider"]
        st.session_state["model"] = st.session_state["dlg_model"]
        st.session_state["fallback_enabled"] = st.session_state["dlg_fallback"]
        st.session_state["redact_pii"] = st.session_state["dlg_redact"]
        st.session_state["store_raw"] = st.session_state["dlg_store_raw"]
        st.rerun()

    if st.button("Cerrar sin guardar", key="close_config", width="stretch"):
        st.rerun()


view, config_clicked = render_sidebar()

if config_clicked:
    st.session_state["_config_open"] = True
    _config_dialog()

flash_data = pop_flash()
if flash_data:
    kind, title, message = flash_data
    st.markdown(notice(kind, title, esc(message)), unsafe_allow_html=True)

if view == "Mesa":
    render_desk()
elif view == "Cola":
    render_queue()
elif view == "Calibración":
    render_calibration()
else:
    render_guide()
