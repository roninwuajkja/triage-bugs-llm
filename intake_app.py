"""Formulario público para enviar reportes a la bandeja del equipo."""

from __future__ import annotations

import streamlit as st

from triage import inbox
from ui.secrets import load_secrets_into_env
from ui.theme import esc, inject_css, inject_intake_css, notice

st.set_page_config(
    page_title="Reportar un bug · Triage",
    page_icon="◐",
    layout="centered",
    initial_sidebar_state="collapsed",
)

load_secrets_into_env()
inject_css()
inject_intake_css()

AREAS = [
    "Acceso y sesión",
    "Pagos y cobros",
    "Reportes y exportaciones",
    "Rendimiento",
    "Datos",
    "Otro",
]

FORM_KEYS = (
    "intake_reporter",
    "intake_area",
    "intake_urgency",
    "intake_description",
    "intake_steps",
    "intake_expected",
    "intake_environment",
    "intake_website",
)


def _reset_intake() -> None:
    for key in FORM_KEYS:
        st.session_state.pop(key, None)
    st.session_state.pop("_intake_success", None)


st.markdown(
    """
    <div class="intake-brand">
      <span class="side-mark" aria-hidden="true"></span>
      <span class="side-brand-text">Triage<small>Mesa de bugs</small></span>
    </div>
    <p class="intake-kicker">Formulario de envío</p>
    <h1 class="intake-title">Cuéntanos qué pasó.</h1>
    <p class="intake-deck">Tu reporte llega directo a la bandeja del equipo.
    No necesitas cuenta ni instalar nada. La app redacta correos, RUT,
    teléfonos, IPs y secretos antes de guardarlo.</p>
    """,
    unsafe_allow_html=True,
)

success = st.session_state.get("_intake_success")
if success:
    with st.container(key="intake-success-wrap"):
        st.markdown(
            '<div class="intake-success">'
            '<span class="intake-success-kicker">Reporte recibido</span>'
            "<h2>Ya está en la bandeja del equipo.</h2>"
            "<p>El equipo lo verá en la mesa de triage. La descripción quedó "
            "redactada y no se guardó el texto original.</p>"
            f'<span class="intake-folio">Folio {esc(success.get("folio", ""))}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        st.button(
            "Enviar otro reporte",
            on_click=_reset_intake,
            key="intake_reset",
            width="stretch",
        )
    st.markdown(
        '<p class="intake-foot">La decisión final siempre es humana. '
        "No cierres tickets desde este formulario.</p>",
        unsafe_allow_html=True,
    )
    st.stop()

if not inbox.is_remote_enabled():
    st.markdown(
        notice(
            "info",
            "Modo local",
            "Este formulario no está conectado a la bandeja compartida. "
            "El reporte se guardará en la base de este equipo.",
        ),
        unsafe_allow_html=True,
    )

with st.form("intake_form", clear_on_submit=False):
    st.markdown(
        '<p class="intake-form-note">Los campos marcados con * son '
        "obligatorios. No incluyas contraseñas ni datos de tarjetas.</p>",
        unsafe_allow_html=True,
    )

    reporter = st.text_input(
        "Tu nombre o equipo (opcional)",
        key="intake_reporter",
        max_chars=80,
        placeholder="Ej: Soporte, Equipo de pagos",
    )

    left, right = st.columns(2, gap="medium")
    with left:
        area = st.selectbox(
            "Área afectada *",
            options=AREAS,
            key="intake_area",
        )
    with right:
        urgency = st.selectbox(
            "Urgencia percibida *",
            options=inbox.URGENCIES,
            index=1,
            key="intake_urgency",
        )

    description = st.text_area(
        "¿Qué pasó? *",
        key="intake_description",
        height=170,
        max_chars=4000,
        placeholder="Describe el problema, desde cuándo ocurre y a quién afecta.",
    )
    steps = st.text_area(
        "Pasos para reproducirlo (opcional)",
        key="intake_steps",
        height=100,
        max_chars=2000,
        placeholder="Ej: 1. Abrir Chrome, 2. Ingresar la clave, 3. Ver el error.",
    )
    expected = st.text_area(
        "Resultado esperado (opcional)",
        key="intake_expected",
        height=80,
        max_chars=1000,
        placeholder="Qué debería haber pasado en su lugar.",
    )
    environment = st.text_input(
        "Ambiente o navegador (opcional)",
        key="intake_environment",
        max_chars=200,
        placeholder="Ej: Chrome en Windows, versión 131.",
    )

    with st.container(key="intake-honeypot"):
        website = st.text_input(
            "Sitio web",
            key="intake_website",
            label_visibility="collapsed",
        )

    submitted = st.form_submit_button(
        "Enviar reporte",
        type="primary",
        width="stretch",
    )

if submitted:
    if website.strip():
        st.markdown(
            notice(
                "error",
                "No se pudo enviar",
                "Revisa el formulario e inténtalo otra vez.",
            ),
            unsafe_allow_html=True,
        )
    elif len(" ".join(description.split())) < 20:
        st.markdown(
            notice(
                "info",
                "Falta el detalle",
                "Cuéntanos un poco más. La descripción necesita al menos 20 caracteres.",
            ),
            unsafe_allow_html=True,
        )
    else:
        try:
            report = inbox.submit_report(
                reporter=reporter,
                area=area,
                urgency=urgency,
                description=description,
                steps=steps,
                expected=expected,
                environment=environment,
            )
        except inbox.InboxError as exc:
            st.markdown(
                notice("error", "No se pudo enviar", esc(str(exc))),
                unsafe_allow_html=True,
            )
        else:
            st.session_state["_intake_success"] = {"folio": report.folio}
            st.rerun()

st.markdown(
    '<p class="intake-foot">Triage de bugs · INACAP. El equipo revisa cada '
    "reporte antes de asignarlo. La app no cierra tickets automáticamente.</p>",
    unsafe_allow_html=True,
)
