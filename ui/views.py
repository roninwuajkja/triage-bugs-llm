"""Las cuatro vistas del Taller de triage."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st

from triage import inbox
from triage.chat import ask_followup
from triage.evaluation import evaluate, load_cases, load_saved_reports, save_report
from triage.providers import PROVIDERS
from triage.storage import get_ticket, list_tickets, save_ticket, update_status
from triage.taxonomy import (
    CATEGORY_LABELS,
    COMPONENT_LABELS,
    SEVERITY_LABELS,
    STATUSES,
    STATUS_LABELS,
)
from triage.triage import TriageError, run_triage, run_triage_with_fallback

from .components import (
    comparison_table,
    confusion_table,
    empty_panel,
    eval_results_table,
    ficha_html,
    metric_strip,
    page_head,
    queue_meta_line,
    section_label,
    ticket_choice_label,
)
from .state import fallback_context, flash, go_to_desk, new_ticket, open_ticket
from .theme import (
    esc,
    fmt_int,
    fmt_ms,
    fmt_pct,
    fmt_usd,
    notice,
)

ROOT = Path(__file__).resolve().parent.parent
SEED_PATH = ROOT / "data" / "seed_tickets.jsonl"

SAMPLE_REPORT = (
    "Hola, desde ayer no puedo entrar al sistema. Pongo mi clave y la pantalla "
    "queda en blanco. Me pasa en Chrome y Edge, siempre. Mi correo es "
    "maria.gonzalez@example.com y mi RUT es 12.345.678-9. Necesito revisar las "
    "facturas de mi empresa. Por favor ayuden, es urgente."
)

SAMPLE_REPORTS: dict[str, dict[str, str]] = {
    "login": {
        "tag": "Acceso",
        "title": "No puedo entrar al sistema",
        "body": "Pantalla en blanco después de la clave. Chrome y Edge.",
        "text": SAMPLE_REPORT,
    },
    "pago": {
        "tag": "Pagos",
        "title": "El cobro aparece duplicado",
        "body": "Dos cargos iguales en la tarjeta de la empresa.",
        "text": (
            "Buenas tardes. Revisé el estado de cuenta de mi tarjeta y el cobro "
            "de la suscripción mensual aparece dos veces: pagué el 3 y otra vez "
            "el 3. El monto es de $29.900. Necesito que revisen el cargo "
            "duplicado y me devuelvan el segundo. Mi teléfono es +56 9 8765 "
            "4321 y la cuenta está a nombre de la empresa. Gracias."
        ),
    },
    "informe": {
        "tag": "Reportes",
        "title": "El informe tarda y queda en blanco",
        "body": "La exportación a CSV supera el minuto con 12.000 filas.",
        "text": (
            "Hola, al exportar el informe mensual a CSV la descarga tarda entre "
            "40 y 60 segundos y a veces queda en blanco. Me pasa en Chrome, con "
            "unos 12.000 registros. Antes tardaba menos de 5 segundos. Necesito "
            "el archivo para la reunión de mañana. No sé si es un problema del "
            "servidor o del navegador."
        ),
    },
}
SAMPLE_ORDER = ["login", "pago", "informe"]

GUIDE_TEXT = """
## 1. Probar sin API key

1. Presiona **Configuración** al pie de la barra lateral.
2. Elige **Mock offline** y presiona **Guardar y cerrar**.
3. Abre el formulario local en `http://localhost:8505` y envía un reporte.
4. En la Mesa, abre el reporte y presiona **Continuar**.
5. La IA hace el triage y muestra la ficha. Guárdala y revísala en la Cola.

El mock es una línea base de reglas, no un LLM. Sirve para probar la app sin
internet y para comparar cuánto mejora un modelo real contra esa base.

La app detecta Gemini, Groq u OpenRouter si hay keys en `.env`; si no, arranca
en mock. **Probar conexión** hace una llamada mínima y muestra la latencia.

## 2. Configurar un proveedor

- **Gemini:** crea una key en [Google AI Studio](https://aistudio.google.com/apikey)
  y define `GEMINI_API_KEY` en `.env`.
- **Groq:** crea una key en [Groq Console](https://console.groq.com/keys)
  y define `GROQ_API_KEY`.
- **OpenRouter:** crea una key en [OpenRouter](https://openrouter.ai/keys)
  y usa un modelo con sufijo `:free`.
- **Ollama:** instala Ollama, ejecuta `ollama pull llama3.2` y elige el
  proveedor local. No cuesta por token y no manda datos afuera.

Después de editar `.env`, abre **Configuración** y presiona **Recargar
configuración (.env)**. El campo **Modelo** es editable: verifica el ID vigente
en la consola del proveedor.

## 3. Fallback y conversación

- **Fallback automático** intenta el otro proveedor con key si el principal
  falla por cuota, timeout o red.
- Después del triage, la conversación mantiene la ficha como contexto.
- **Empezar otra ficha** limpia el reporte, el resultado y la conversación.
- En la Cola, **Abrir en la mesa** retoma una ficha guardada.

La evaluación no usa fallback. Cada corrida queda asociada a un solo modelo
para que la comparación tenga sentido.

## 4. Evaluar y comparar

1. Elige un proveedor y un modelo en **Configuración**.
2. Ve a **Calibración** y corre 10 casos para probar.
3. Corre los 30 casos con cada modelo.
4. La tabla de comparación queda con accuracy, latencia y costo.

Desde la terminal:

```powershell
.\\.venv\\Scripts\\python.exe -m eval.run_eval --provider mock --model mock
.\\.venv\\Scripts\\python.exe -m eval.run_eval --provider gemini --model <modelo> --limit 10
```

Si el free tier limita una corrida larga, usa `--limit 5` o `--limit 10` y
reporta el tamaño de la muestra. No presentes una muestra como si fueran los
30 casos.

## 5. Guion de demo

1. Muestra un reporte desordenado con email y RUT.
2. Muestra cómo la app tacha la PII antes de enviar.
3. Tria con mock y luego con un modelo real.
4. Haz una pregunta de seguimiento.
5. Abre el JSON validado y la ficha guardada.
6. Muestra la comparación de modelos.
7. Cierra con el antes y después: tiempo, completitud y accuracy.

## 6. Checklist de las tres etapas

- **Etapa 1:** privacidad, retención, transparencia, dependencia del proveedor,
  límites de uso, costo por 1.000 tickets y supervisión humana.
- **Etapa 2:** comparar al menos 3 modelos con el mismo set; documentar acceso,
  contexto, JSON mode, latencia, costo, límites y política de datos.
- **Etapa 3:** demo funcionando, código, prompts versionados, tests y métricas
  antes y después.

El prompt vive en `prompts/triage_v1.md`. Los tests cubren redacción de PII,
parseo, mock, proveedores, fallback, chat y evaluación.
"""


def _queue_sample(name: str) -> None:
    st.session_state["_pending_sample"] = name


def _user_reply(result) -> str:
    lines = [
        "Hola, gracias por el reporte.",
        "",
        (
            f"Lo clasificamos como {SEVERITY_LABELS[result.severity]} "
            f"en el componente {COMPONENT_LABELS[result.component]}."
        ),
    ]
    if result.missing_info:
        lines.extend(
            [
                "",
                "Para poder investigarlo, necesitamos que nos compartas:",
                *[f"- {item}" for item in result.missing_info],
            ]
        )
    else:
        lines.extend(
            [
                "",
                "Con la información entregada podemos iniciar la investigación.",
            ]
        )
    lines.extend(["", "Te mantendremos informado del avance."])
    return "\n".join(lines)


def _meta_tags(items: list[tuple[str, str]]) -> str:
    cells = "".join(
        f"<span>{esc(label)} <b>{esc(value)}</b></span>" for label, value in items
    )
    return f'<div class="page-meta">{cells}</div>'


def _run_meta(run) -> str:
    items = [
        ("Proveedor", f"{run.provider} / {run.model}"),
        ("Latencia", fmt_ms(run.latency_ms)),
        ("Tokens", f"{fmt_int(run.prompt_tokens)} + {fmt_int(run.completion_tokens)}"),
        ("Costo", f"USD {fmt_usd(run.cost_usd)}"),
        ("Intentos", str(run.attempts)),
    ]
    if run.redaction_counts:
        detail = ", ".join(
            f"{key} {value}" for key, value in run.redaction_counts.items()
        )
        items.append(("PII tachada", detail))
    return _meta_tags(items)


def _run_key(run) -> str:
    return str(id(run))


def _send_chat(question: str, run) -> None:
    history = st.session_state.get("chat_history", [])
    fallback_provider, fallback_model = fallback_context()
    with st.spinner("Redactando la respuesta..."):
        try:
            reply = ask_followup(
                question=question,
                result=run.result,
                redacted_text=run.redacted_text,
                history=history,
                provider=st.session_state["provider"],
                model=st.session_state["model"],
                fallback_provider=fallback_provider,
                fallback_model=fallback_model,
            )
        except Exception as exc:
            st.markdown(
                notice("error", "No se pudo responder", esc(str(exc))),
                unsafe_allow_html=True,
            )
            return

    st.session_state["chat_history"] = [
        *history,
        {"role": "user", "content": question},
        {"role": "assistant", "content": reply.content},
    ]
    meta = st.session_state.get("chat_meta", [])
    meta.append(
        {
            "provider": reply.provider,
            "model": reply.model,
            "latency_ms": reply.latency_ms,
            "cost_usd": reply.cost_usd,
            "fallback_used": reply.fallback_used,
            "fallback_reason": reply.fallback_reason,
        }
    )
    st.session_state["chat_meta"] = meta
    st.session_state["_clear_followup"] = True
    st.rerun()


def _render_chat(run) -> None:
    run_key = _run_key(run)
    question_key = f"followup_question_{run_key}"
    if st.session_state.pop("_clear_followup", False):
        st.session_state[question_key] = ""

    with st.container(key="chat-panel"):
        st.markdown(section_label("Conversación"), unsafe_allow_html=True)
        st.markdown(
            '<p class="chat-note">La ficha queda como contexto. '
            "La pregunta se redacta antes de enviarse.</p>",
            unsafe_allow_html=True,
        )

        history = st.session_state.get("chat_history", [])
        meta = st.session_state.get("chat_meta", [])

        if not history:
            st.markdown(
                '<p class="chat-hint">Pregunta por la severidad, pide otra '
                "versión de la respuesta o un comentario para Jira.</p>",
                unsafe_allow_html=True,
            )

        for index, message in enumerate(history):
            role = message.get("role", "assistant")
            with st.container(key=f"msg-{role}-{index}"):
                if role != "user":
                    meta_index = index // 2
                    extra = ""
                    if meta_index < len(meta) and meta[meta_index].get("fallback_used"):
                        extra = " · fallback"
                    st.markdown(
                        f'<div class="msg-meta"><b>Asistente</b>{extra}</div>',
                        unsafe_allow_html=True,
                    )
                st.markdown(message.get("content", ""))

        quick_prompts = [
            "¿Por qué esta severidad?",
            "Reescribe la respuesta para el usuario",
            "¿Qué información falta?",
            "Comentario para Jira",
        ]
        columns = st.columns(2)
        for index, prompt in enumerate(quick_prompts):
            if columns[index % 2].button(
                prompt,
                key=f"quick_{run_key}_{index}",
                width="stretch",
            ):
                _send_chat(prompt, run)

        input_col, send_col = st.columns(
            [10, 1],
            vertical_alignment="bottom",
            gap="small",
        )
        with input_col:
            question = st.text_input(
                "Pregunta de seguimiento",
                key=question_key,
                placeholder="Pregunta por la severidad, el usuario o Jira...",
                label_visibility="collapsed",
            )
        with send_col:
            send_clicked = st.button(
                "Enviar pregunta",
                key=f"send_followup_{run_key}",
            )
        if send_clicked:
            if question.strip():
                _send_chat(question.strip(), run)
            else:
                st.markdown(
                    notice(
                        "info",
                        "Falta la pregunta",
                        "Escribe una pregunta antes de enviar.",
                    ),
                    unsafe_allow_html=True,
                )


def _edit_report() -> None:
    run = st.session_state.get("last_run")
    if run is not None:
        st.session_state["report_text"] = run.original_text or run.redacted_text
    st.session_state["last_run"] = None
    st.session_state["chat_history"] = []
    st.session_state["chat_meta"] = []


def _intake_url() -> str:
    return (
        os.getenv("INTAKE_URL", "").strip()
        or "https://triage-reportar.streamlit.app"
    )


def _short_when(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        seconds = (datetime.now(timezone.utc) - parsed).total_seconds()
        if seconds < 60:
            return "ahora"
        if seconds < 3600:
            return f"hace {int(seconds // 60)} min"
        if seconds < 86400:
            return f"hace {int(seconds // 3600)} h"
        return parsed.strftime("%d-%m %H:%M")
    except (TypeError, ValueError):
        return (value or "")[:16]


def _excerpt(text: str, limit: int = 150) -> str:
    clean = " ".join(str(text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "..."


def _render_samples() -> None:
    st.markdown(
        '<div class="samples-head">'
        '<div class="section-label">Reportes de ejemplo</div>'
        '<span class="samples-hint">Cárgalos y edítalos antes de triar</span>'
        "</div>",
        unsafe_allow_html=True,
    )
    columns = st.columns(len(SAMPLE_ORDER), gap="medium")
    for index, key in enumerate(SAMPLE_ORDER):
        item = SAMPLE_REPORTS[key]
        with columns[index]:
            with st.container(key=f"sample-card-{key}"):
                st.markdown(
                    '<div class="sample-top">'
                    f'<span class="sample-num">0{index + 1}</span>'
                    f'<span class="sample-tag">{esc(item["tag"])}</span>'
                    "</div>"
                    f'<h3>{esc(item["title"])}</h3>'
                    f'<p>{esc(item["body"])}</p>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "Cargar reporte",
                    key=f"sample-btn-{key}",
                    on_click=_queue_sample,
                    args=(key,),
                    width="stretch",
                )


def _render_inbox() -> None:
    if not inbox.is_enabled():
        st.markdown(
            '<div class="samples-head">'
            '<div class="section-label">Bandeja de entrada</div>'
            '<span class="inbox-live"><i></i>sin conexión</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="inbox-empty">'
            '<span class="inbox-empty-kicker">Bandeja no conectada</span>'
            "<h3>No hay una bandeja compartida configurada.</h3>"
            "<p>Configura Supabase en Secrets o usa TRIAGE_INBOX=local para "
            "probar el flujo con el formulario local.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.link_button(
            "Abrir formulario de envío",
            _intake_url(),
            key="inbox-open-form-disabled",
            width="content",
        )
        return

    @st.fragment(run_every="5s", key="incoming-panel")
    def _panel() -> None:
        try:
            reports = inbox.list_incoming(limit=6)
        except inbox.InboxError as exc:
            st.markdown(
                '<div class="samples-head">'
                '<div class="section-label">Bandeja de entrada</div>'
                '<span class="inbox-live"><i></i>sin conexión</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                notice("error", "Bandeja sin conexión", esc(str(exc))),
                unsafe_allow_html=True,
            )
            return

        new_count = sum(1 for report in reports if report.status == "nuevo")
        in_triage = sum(1 for report in reports if report.status == "en_triage")
        parts = []
        if new_count:
            parts.append(f"{new_count} nuevo{'s' if new_count != 1 else ''}")
        if in_triage:
            parts.append(f"{in_triage} en triage")
        label = " · ".join(parts) if parts else "sin reportes nuevos"
        st.markdown(
            '<div class="samples-head">'
            '<div class="section-label">Bandeja de entrada</div>'
            f'<span class="inbox-live"><i></i>{esc(label)} · cada 5 s</span>'
            "</div>",
            unsafe_allow_html=True,
        )

        ids = {report.id for report in reports}
        seen = set(st.session_state.get("_inbox_seen_ids", []))
        if seen and ids - seen:
            st.toast("Llegó un reporte nuevo a la bandeja.")
        st.session_state["_inbox_seen_ids"] = list(ids)

        if not reports:
            st.markdown(
                '<div class="inbox-empty">'
                '<span class="inbox-empty-kicker">Bandeja vacía</span>'
                "<h3>No hay reportes esperando triage.</h3>"
                "<p>Comparte el formulario de envío con el equipo. "
                "Los reportes aparecen aquí sin recargar la página.</p>"
                "</div>",
                unsafe_allow_html=True,
            )
            st.link_button(
                "Abrir formulario de envío",
                _intake_url(),
                key="inbox-open-form-empty",
                width="content",
            )
            return

        columns = st.columns(3, gap="medium")
        for index, report in enumerate(reports):
            status = "en_triage" if report.status == "en_triage" else "nuevo"
            status_label = "En triage" if status == "en_triage" else "Nuevo"
            with columns[index % 3]:
                with st.container(key=f"incoming-card-{report.id}"):
                    st.markdown(
                        '<div class="incoming-top">'
                        f'<span class="incoming-status incoming-status-{status}">'
                        f"{esc(status_label)}</span>"
                        f'<span class="incoming-when">{esc(_short_when(report.created_at))}</span>'
                        "</div>"
                        f'<p class="incoming-excerpt">{esc(_excerpt(report.description))}</p>'
                        f'<p class="incoming-who">{esc(report.who)}</p>',
                        unsafe_allow_html=True,
                    )
                    with st.popover(
                        "⋮",
                        key=f"incoming-menu-{report.id}",
                        help="Opciones del reporte",
                    ):
                        st.markdown(
                            f'<p class="incoming-menu-title">Reporte '
                            f"{esc(report.folio)}</p>"
                            '<p class="incoming-menu-note">Si fue una prueba o ya '
                            "no corresponde, puedes quitarlo de la bandeja. "
                            "No se puede deshacer.</p>",
                            unsafe_allow_html=True,
                        )
                        if st.button(
                            "Eliminar reporte",
                            key=f"delete-incoming-{report.id}",
                            width="stretch",
                        ):
                            try:
                                inbox.delete_report(report.id)
                            except inbox.InboxError as exc:
                                flash(
                                    f"No se pudo eliminar el reporte: {exc}",
                                    kind="error",
                                    title="Error al eliminar",
                                )
                            else:
                                flash(
                                    f"Reporte {report.folio} eliminado de la bandeja.",
                                    kind="ok",
                                    title="Reporte eliminado",
                                )
                            st.rerun(scope="app")
                    if st.button(
                        "Reintentar" if status == "en_triage" else "Continuar",
                        key=f"open-incoming-{report.id}",
                        width="stretch",
                    ):
                        st.session_state["_pending_incoming_id"] = report.id
                        st.rerun(scope="app")

        st.link_button(
            "Abrir formulario de envío",
            _intake_url(),
            key="inbox-open-form",
            width="content",
        )

    _panel()


def _back_to_inbox() -> None:
    st.session_state.pop("active_incoming", None)
    st.session_state.pop("active_incoming_id", None)
    st.session_state["report_text"] = ""


def _render_incoming_context() -> None:
    active = st.session_state.get("active_incoming") or {}
    if not active:
        return
    st.markdown(
        '<div class="incoming-context">'
        '<span class="incoming-status incoming-status-en_triage">En triage</span>'
        f'<b>{esc(active.get("folio", ""))}</b>'
        f'<span>{esc(active.get("area", ""))}</span>'
        f'<span>urgencia {esc(str(active.get("urgency", "")).lower())}</span>'
        f'<span class="incoming-context-who">{esc(active.get("who", ""))}</span>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.button(
        "← Volver a la bandeja",
        key="back_inbox",
        on_click=_back_to_inbox,
        type="tertiary",
    )


def _render_input_slab() -> None:
    provider_name = st.session_state.get("provider", "mock")
    model = st.session_state.get("model", "")
    redact_pii = bool(st.session_state.get("redact_pii", True))
    fallback_provider, fallback_model = fallback_context()

    pending = st.session_state.pop("_pending_sample", None)
    sample = SAMPLE_REPORTS.get(str(pending))
    if sample:
        st.session_state["report_text"] = sample["text"]

    _render_incoming_context()

    with st.container(key="entrada-slab"):
        head_left, head_right = st.columns([4, 2], vertical_alignment="center")
        with head_left:
            st.markdown(
                '<p class="composer-eyebrow">Reporte recibido</p>',
                unsafe_allow_html=True,
            )
        with head_right:
            privacy = "PII se tacha" if redact_pii else "PII sin redactar"
            st.markdown(
                f'<p class="composer-state">{esc(privacy)}</p>',
                unsafe_allow_html=True,
            )

        st.text_area(
            "Reporte recibido",
            key="report_text",
            height=208,
            placeholder="Pega aquí el reporte, tal como llegó...",
            label_visibility="collapsed",
        )

        bar_left, bar_right = st.columns(
            [5, 2],
            vertical_alignment="center",
            gap="small",
        )
        with bar_left:
            st.markdown(
                '<p class="composer-note">Nada sale del equipo hasta que '
                "presiones Triar. El texto se redacta antes de la llamada al "
                "modelo.</p>",
                unsafe_allow_html=True,
            )
        with bar_right:
            triage_clicked = st.button(
                "Triar y abrir ficha",
                type="primary",
                width="stretch",
            )

        if triage_clicked:
            if not st.session_state.get("report_text", "").strip():
                hint = (
                    "Elige un reporte de la bandeja o pega el texto antes de triar."
                    if inbox.is_enabled()
                    else "Elige un ejemplo o pega el texto antes de triar."
                )
                st.markdown(
                    notice("info", "Falta el reporte", hint),
                    unsafe_allow_html=True,
                )
            else:
                with st.spinner("Leyendo el reporte..."):
                    try:
                        if fallback_provider:
                            run = run_triage_with_fallback(
                                st.session_state["report_text"],
                                provider=provider_name,
                                model=model,
                                fallback_provider=fallback_provider,
                                fallback_model=fallback_model,
                                redact_pii=redact_pii,
                            )
                        else:
                            run = run_triage(
                                st.session_state["report_text"],
                                provider=provider_name,
                                model=model,
                                redact_pii=redact_pii,
                            )
                        st.session_state["last_run"] = run
                        st.session_state["chat_history"] = []
                        st.session_state["chat_meta"] = []
                        st.rerun()
                    except TriageError as exc:
                        st.session_state["last_run"] = None
                        st.session_state["chat_history"] = []
                        st.session_state["chat_meta"] = []
                        st.markdown(
                            notice("error", "No se pudo triar", esc(str(exc))),
                            unsafe_allow_html=True,
                        )
                    except Exception as exc:
                        st.session_state["last_run"] = None
                        st.session_state["chat_history"] = []
                        st.session_state["chat_meta"] = []
                        st.markdown(
                            notice("error", "Error inesperado", esc(str(exc))),
                            unsafe_allow_html=True,
                        )


def _clear_active_incoming() -> None:
    st.session_state.pop("active_incoming_id", None)
    st.session_state.pop("active_incoming", None)


def _triage_text(text: str, redact_pii: bool):
    provider_name = st.session_state.get("provider", "mock")
    model = st.session_state.get("model", "")
    fallback_provider, fallback_model = fallback_context()
    if fallback_provider:
        return run_triage_with_fallback(
            text,
            provider=provider_name,
            model=model,
            fallback_provider=fallback_provider,
            fallback_model=fallback_model,
            redact_pii=redact_pii,
        )
    return run_triage(
        text,
        provider=provider_name,
        model=model,
        redact_pii=redact_pii,
    )


def render_desk() -> None:
    redact_pii = bool(st.session_state.get("redact_pii", True))
    store_raw_text = bool(st.session_state.get("store_raw", False))
    run = st.session_state.get("last_run")
    if run is not None and not st.session_state.get("run_token"):
        st.session_state["run_token"] = uuid.uuid4().hex

    open_error: str | None = None
    pending_id = st.session_state.pop("_pending_incoming_id", None)
    if pending_id and run is None:
        try:
            report = inbox.get_report(str(pending_id))
            if report is None:
                raise inbox.InboxError("El reporte ya no está en la bandeja.")
            if report.status != "en_triage":
                inbox.mark_status(report.id, "en_triage")
            st.session_state["active_incoming_id"] = report.id
            st.session_state["active_incoming"] = report.as_dict()
            text = inbox.compose_report(report)
            st.session_state["report_text"] = text
            with st.spinner("La IA está leyendo el reporte..."):
                run = _triage_text(text, redact_pii)
            st.session_state["last_run"] = run
            st.session_state["run_token"] = uuid.uuid4().hex
            st.session_state["saved_run_token"] = None
            st.session_state["saved_ticket_id"] = None
            st.session_state["chat_history"] = []
            st.session_state["chat_meta"] = []
        except (inbox.InboxError, TriageError, ValueError) as exc:
            open_error = str(exc)
            _clear_active_incoming()
        except Exception as exc:
            open_error = str(exc)
            _clear_active_incoming()

    if run is None:
        title = "¿Qué llegó hoy?"
        deck = (
            "Los reportes del equipo llegan a la bandeja. Abre uno y la IA "
            "hará el triage: categoría, severidad, componente, faltantes y "
            "pasos tentativos. La decisión final sigue siendo humana."
        )
        meta = [
            ("Entrada", "Bandeja compartida"),
            ("PII", "Se redacta" if redact_pii else "Sin redactar"),
            ("Triaje", "Automático con IA"),
            ("Decisión", "Humana"),
        ]
    else:
        title = "Ficha en curso"
        deck = (
            "La IA ya clasificó el reporte. Revisa la ficha, ajusta la "
            "respuesta sugerida y pregunta por ella sin salir de la mesa."
        )
        meta = [
            ("Estado", "Borrador"),
            ("PII", "Redactada"),
            ("Revisión", "Humana"),
        ]

    st.markdown(page_head(title, deck, meta), unsafe_allow_html=True)

    if open_error:
        st.markdown(
            notice(
                "error",
                "No se pudo triar el reporte",
                f"{esc(open_error)} El reporte sigue en la bandeja para reintentar.",
            ),
            unsafe_allow_html=True,
        )

    if st.session_state.get("open_ticket_error"):
        st.markdown(
            notice(
                "error",
                "No se pudo abrir la ficha",
                esc(st.session_state["open_ticket_error"]),
            ),
            unsafe_allow_html=True,
        )

    if run is None:
        _render_inbox()
        return

    st.markdown(section_label("Ficha"), unsafe_allow_html=True)

    left, right = st.columns([8, 4], gap="medium")
    with left:
        if run.fallback_used:
            reason = str(run.fallback_reason or "error del proveedor principal")
            if len(reason) > 280:
                reason = reason[:280] + "..."
            st.markdown(
                notice(
                    "warn",
                    "Respondió el fallback",
                    (
                        f"<b>{esc(run.provider)}/{esc(run.model)}</b> respondió por "
                        f"{esc(run.primary_provider)}/{esc(run.primary_model)}. "
                        f"Motivo: {esc(reason)}"
                    ),
                ),
                unsafe_allow_html=True,
            )

        st.markdown(ficha_html(run.result), unsafe_allow_html=True)

        with st.container(key="ficha-detalles"):
            with st.expander("Detalles de la ejecución"):
                st.markdown(_run_meta(run), unsafe_allow_html=True)

            with st.expander("Reporte redactado"):
                st.code(run.redacted_text, language="text")

            with st.expander("Razonamiento del modelo"):
                st.write(run.result.rationale)

            with st.expander("JSON validado"):
                st.json(run.result.model_dump())

    with right:
        st.markdown(section_label("Respuesta sugerida"), unsafe_allow_html=True)
        with st.container(key="respuesta-sugerida"):
            st.markdown(_user_reply(run.result))

        with st.container(key="ficha-acciones"):
            saved_ticket_id = st.session_state.get("saved_ticket_id")
            already_saved = bool(saved_ticket_id) and (
                st.session_state.get("saved_run_token")
                == st.session_state.get("run_token")
            )
            if already_saved:
                st.markdown(
                    f'<p class="saved-note">Ficha #{int(saved_ticket_id):03d} '
                    "ya está en la cola.</p>",
                    unsafe_allow_html=True,
                )
            else:
                if st.button(
                    "Guardar en la cola",
                    type="primary",
                    key="save_ficha",
                    width="stretch",
                ):
                    ticket_id = save_ticket(
                        result=run.result,
                        redacted_text=run.redacted_text,
                        provider=run.provider,
                        model=run.model,
                        latency_ms=run.latency_ms,
                        prompt_tokens=run.prompt_tokens,
                        completion_tokens=run.completion_tokens,
                        cost_usd=run.cost_usd,
                        raw_text=run.original_text if store_raw_text else None,
                    )
                    st.session_state["saved_run_token"] = st.session_state.get(
                        "run_token"
                    )
                    st.session_state["saved_ticket_id"] = ticket_id
                    active_id = st.session_state.get("active_incoming_id")
                    if active_id:
                        try:
                            inbox.mark_status(
                                str(active_id),
                                "triado",
                                triaged_ticket_id=ticket_id,
                            )
                        except inbox.InboxError as exc:
                            st.markdown(
                                notice(
                                    "warn",
                                    "Ficha guardada, bandeja sin actualizar",
                                    esc(str(exc)),
                                ),
                                unsafe_allow_html=True,
                            )
                        st.session_state.pop("active_incoming_id", None)
                        st.session_state.pop("active_incoming", None)
                    st.rerun()

            st.button(
                "Empezar otra ficha",
                on_click=new_ticket,
                key="new_ficha",
                width="stretch",
                help="Limpia el reporte, la ficha y la conversación.",
            )

    _render_chat(run)


def _severity_balance(tickets: list[dict[str, Any]]) -> str:
    counts = {severity: 0 for severity in ("P0", "P1", "P2", "P3")}
    for ticket in tickets:
        severity = str((ticket.get("result") or {}).get("severity", ""))
        if severity in counts:
            counts[severity] += 1
    return " · ".join(f"{severity} {counts[severity]}" for severity in counts)


def render_queue() -> None:
    tickets = list_tickets()
    status_counts = {status: 0 for status in STATUSES}
    for ticket in tickets:
        status = str(ticket.get("status", "nuevo"))
        if status in status_counts:
            status_counts[status] += 1
    closed = status_counts.get("cerrado", 0)
    opened = len(tickets) - closed

    st.markdown(
        page_head(
            "Cola de tickets",
            "Las fichas guardadas, con su severidad y su estado. La decisión "
            "de asignar o cerrar sigue siendo del equipo.",
            [
                ("Fichas", fmt_int(len(tickets))),
                ("Abiertas", fmt_int(opened)),
                ("Cerradas", fmt_int(closed)),
                ("Balance", _severity_balance(tickets) if tickets else "Sin fichas"),
            ],
        ),
        unsafe_allow_html=True,
    )

    if st.session_state.get("open_ticket_error"):
        st.markdown(
            notice(
                "error",
                "No se pudo abrir la ficha",
                esc(st.session_state["open_ticket_error"]),
            ),
            unsafe_allow_html=True,
        )

    if not tickets:
        with st.container(key="queue-empty"):
            st.markdown(
                empty_panel(
                    "Todavía no hay fichas guardadas.",
                    "La cola se llena cuando triás un reporte y lo guardas desde la Mesa.",
                    [
                        ("Qué verás", "Fichas con severidad, estado, componente y fecha."),
                        ("Cómo empieza", "Triar un reporte y presionar Guardar en la cola."),
                        ("Dónde vive", "En data/triage.db, en este equipo."),
                    ],
                    "La app no cierra ni asigna tickets por su cuenta.",
                    top_left="COLA VACÍA",
                    top_right="0 fichas",
                ),
                unsafe_allow_html=True,
            )
            st.button("Ir a la mesa", on_click=go_to_desk, width="content")
        return

    filter_left, filter_right = st.columns(2)
    severity_filter = filter_left.selectbox(
        "Filtrar por severidad",
        ["Todas", "P0", "P1", "P2", "P3"],
        key="filter_severity",
    )
    status_filter = filter_right.selectbox(
        "Filtrar por estado",
        ["Todos", *STATUSES],
        format_func=lambda value: "Todos" if value == "Todos" else STATUS_LABELS[value],
        key="filter_status",
    )

    filtered = []
    for ticket in tickets:
        result = ticket.get("result") or {}
        if severity_filter != "Todas" and result.get("severity") != severity_filter:
            continue
        if status_filter != "Todos" and ticket.get("status") != status_filter:
            continue
        filtered.append(ticket)

    if not filtered:
        st.markdown(
            notice(
                "info",
                "Ninguna ficha coincide",
                "Cambia el filtro de severidad o de estado para ver otras fichas.",
            ),
            unsafe_allow_html=True,
        )
        return

    options = [int(ticket["id"]) for ticket in filtered]
    if st.session_state.get("detail_ticket") not in options:
        st.session_state["detail_ticket"] = options[0]
    by_id = {int(ticket["id"]): ticket for ticket in tickets}

    left, right = st.columns([4, 8], gap="medium")

    with left:
        st.markdown(section_label("Fichas"), unsafe_allow_html=True)
        with st.container(key="queue-list"):
            selected = st.radio(
                "Elegir ficha",
                options=options,
                format_func=lambda ticket_id: ticket_choice_label(by_id[ticket_id]),
                key="detail_ticket",
                label_visibility="collapsed",
            )

    with right:
        st.markdown(section_label("Detalle"), unsafe_allow_html=True)
        ticket = get_ticket(selected)
        if not ticket:
            st.markdown(
                notice(
                    "error",
                    "Ficha no encontrada",
                    "La ficha ya no está en la base. Recarga la página o elige otra.",
                ),
                unsafe_allow_html=True,
            )
            return

        result = ticket.get("result") or {}
        status = str(ticket.get("status", "nuevo"))

        st.markdown(
            ficha_html(result, ticket_id=int(ticket["id"]), status=status),
            unsafe_allow_html=True,
        )
        st.markdown(queue_meta_line(ticket), unsafe_allow_html=True)

        with st.container(key="queue-detalles"):
            with st.expander("Reporte redactado"):
                st.code(str(ticket.get("redacted_text", "")), language="text")

            if ticket.get("raw_text"):
                with st.expander("Texto original (guardado con consentimiento)"):
                    st.markdown(
                        notice(
                            "warn",
                            "Datos personales",
                            "Este texto puede contener datos personales sin redactar.",
                        ),
                        unsafe_allow_html=True,
                    )
                    st.code(str(ticket["raw_text"]), language="text")

            with st.expander("Detalles de la ejecución"):
                st.markdown(
                    _meta_tags(
                        [
                            (
                                "Proveedor",
                                f"{ticket.get('provider', '')} / {ticket.get('model', '')}",
                            ),
                            ("Latencia", fmt_ms(float(ticket.get("latency_ms", 0) or 0))),
                            (
                                "Tokens",
                                f"{fmt_int(float(ticket.get('prompt_tokens', 0) or 0))} + "
                                f"{fmt_int(float(ticket.get('completion_tokens', 0) or 0))}",
                            ),
                            ("Costo", f"USD {fmt_usd(float(ticket.get('cost_usd', 0) or 0))}"),
                        ]
                    ),
                    unsafe_allow_html=True,
                )

            with st.expander("Resultado JSON"):
                st.json(result)

        with st.container(key="queue-acciones"):
            st.markdown(section_label("Estado y acciones"), unsafe_allow_html=True)
            status_flash = st.session_state.pop("_status_flash", None)
            if status_flash:
                st.markdown(
                    notice("ok", "Estado actualizado", esc(status_flash)),
                    unsafe_allow_html=True,
                )
            current_status = status if status in STATUSES else "nuevo"
            new_status = st.selectbox(
                "Estado de la ficha",
                options=STATUSES,
                index=STATUSES.index(current_status),
                format_func=lambda value: STATUS_LABELS[value],
                key=f"status_{ticket['id']}",
            )
            st.button(
                "Guardar estado",
                key=f"save_status_{ticket['id']}",
                width="stretch",
                on_click=lambda: _save_status(int(ticket["id"]), new_status),
            )

            st.button(
                "Abrir en la mesa",
                type="primary",
                on_click=open_ticket,
                args=(ticket,),
                key=f"open_{ticket['id']}",
                width="stretch",
                help="Carga esta ficha en la Mesa para revisarla o seguir conversando.",
            )


def _save_status(ticket_id: int, status: str) -> None:
    update_status(ticket_id, status)
    st.session_state["_status_flash"] = (
        f"Ficha #{ticket_id:03d}: {STATUS_LABELS[status]}."
    )


def _case_options(total: int) -> tuple[list[int], int]:
    presets = [size for size in (5, 10, 20, 30) if size < total]
    options = presets + [total]
    default = 10 if 10 in options else options[-1]
    return options, default


def _set_distribution(cases) -> str:
    counts: dict[str, int] = {}
    for case in cases:
        counts[case.expected_category] = counts.get(case.expected_category, 0) + 1

    rows = "".join(
        "<tr>"
        f"<td>{esc(CATEGORY_LABELS.get(category, category))}</td>"
        f'<td class="num">{count}</td>'
        "</tr>"
        for category, count in sorted(counts.items(), key=lambda item: -item[1])
    )
    return (
        '<div class="data-wrap">'
        '<table class="data-table">'
        "<caption>Casos por categoría en el set etiquetado.</caption>"
        "<thead><tr><th scope=\"col\">Categoría</th>"
        '<th scope="col" class="mono">Casos</th></tr></thead>'
        f"<tbody>{rows}</tbody>"
        "</table></div>"
    )


def render_calibration() -> None:
    if not SEED_PATH.exists():
        st.markdown(
            notice(
                "error",
                "Falta el set",
                f"No se encontró {esc(str(SEED_PATH))}.",
            ),
            unsafe_allow_html=True,
        )
        return

    cases = load_cases(SEED_PATH)
    saved = load_saved_reports()
    provider_name = st.session_state.get("provider", "mock")
    provider = PROVIDERS[provider_name]
    model = st.session_state.get("model", "")

    st.markdown(
        page_head(
            "Calibración del modelo",
            "Compara la predicción con las etiquetas manuales. Una corrida, "
            "un proveedor, un modelo. La app no mezcla modelos en la misma "
            "corrida.",
            [
                ("Set", f"{fmt_int(len(cases))} casos"),
                ("Corridas", fmt_int(len(saved))),
                ("Criterio", "Etiquetas manuales"),
            ],
        ),
        unsafe_allow_html=True,
    )

    with st.container(key="panel-corrida"):
        st.markdown(section_label("Corrida"), unsafe_allow_html=True)
        st.caption(
            f"Modelo en evaluación: {provider.label} · `{model}`. "
            "El fallback está desactivado aquí: se evalúa el modelo elegido, "
            "no el que responda de reserva."
        )
        options, default = _case_options(len(cases))
        left, right = st.columns([2, 1], vertical_alignment="bottom")
        limit = left.selectbox(
            "Casos a evaluar",
            options=options,
            index=options.index(default),
            format_func=lambda value: (
                f"{value} casos (todos)" if value == len(cases) else f"{value} casos"
            ),
            key="eval_limit",
            help="Para una prueba rápida usa 5 o 10 casos. Para la entrega, corre los 30.",
        )
        run_clicked = right.button(
            "Ejecutar corrida",
            type="primary",
            key="run_eval",
            width="stretch",
        )

    if run_clicked:
        progress = st.progress(0.0, text="Iniciando la corrida...")

        def update_progress(done: int, total: int, case_id: str) -> None:
            progress.progress(
                done / total,
                text=f"Evaluando {done}/{total} · {case_id}",
            )

        try:
            report = evaluate(
                provider=provider_name,
                model=model,
                cases=cases[:limit],
                progress=update_progress,
            )
            st.session_state["eval_report"] = report
            path = save_report(report)
            progress.empty()
            flash(f"Corrida guardada en {path.name}.", kind="ok", title="Corrida lista")
            st.rerun()
        except Exception as exc:
            progress.empty()
            st.markdown(
                notice("error", "No se pudo completar", esc(str(exc))),
                unsafe_allow_html=True,
            )

    report = st.session_state.get("eval_report")
    if report:
        metrics = report["metrics"]
        st.markdown(section_label("Resultados de la corrida"), unsafe_allow_html=True)
        st.markdown(
            _meta_tags(
                [
                    ("Proveedor", f"{report.get('provider', '')} / {report.get('model', '')}"),
                    ("Casos", fmt_int(report.get("n_cases", 0))),
                    ("Schema válido", fmt_pct(metrics.get("schema_valid_rate", 0))),
                    ("Errores", fmt_int(metrics.get("errors", 0))),
                ]
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            metric_strip(
                [
                    (
                        "Categoría",
                        fmt_pct(metrics.get("category_accuracy", 0)),
                        f"{fmt_int(report.get('n_cases', 0))} casos",
                    ),
                    (
                        "Severidad",
                        fmt_pct(metrics.get("severity_accuracy", 0)),
                        "etiqueta manual",
                    ),
                    (
                        "Exacto",
                        fmt_pct(metrics.get("exact_match", 0)),
                        "las tres dimensiones",
                    ),
                    (
                        "Latencia media",
                        fmt_ms(metrics.get("avg_latency_ms", 0)),
                        "por caso",
                    ),
                    ("P95", fmt_ms(metrics.get("p95_latency_ms", 0)), "cola"),
                    (
                        "Costo total USD",
                        fmt_usd(metrics.get("total_cost_usd", 0)),
                        f"USD {fmt_usd(metrics.get('avg_cost_usd', 0))} por caso",
                    ),
                ]
            ),
            unsafe_allow_html=True,
        )

        with st.expander(f"Resultados por caso ({fmt_int(report.get('n_cases', 0))})"):
            st.markdown(eval_results_table(report), unsafe_allow_html=True)

        with st.expander("Matriz de confusión: categoría"):
            st.markdown(
                confusion_table(metrics.get("category_confusion", {})),
                unsafe_allow_html=True,
            )

        with st.expander("Matriz de confusión: severidad"):
            st.markdown(
                confusion_table(metrics.get("severity_confusion", {})),
                unsafe_allow_html=True,
            )

    st.markdown(section_label("Composición del set"), unsafe_allow_html=True)
    with st.expander(f"{len(cases)} casos etiquetados"):
        st.markdown(_set_distribution(cases), unsafe_allow_html=True)

    st.markdown(section_label("Comparación de modelos"), unsafe_allow_html=True)

    if not saved:
        st.markdown(
            empty_panel(
                "Aún no hay corridas guardadas.",
                "Ejecuta la primera corrida con el botón de arriba. Los "
                "resultados quedan en eval/results/ como JSON y CSV.",
                [
                    ("Qué mide", "Accuracy de categoría, severidad y exact match."),
                    ("Qué registra", "Latencia media, P95, costo y errores."),
                    ("Cómo compara", "Una fila por proveedor, modelo y corrida."),
                ],
                "Corre al menos dos modelos con el mismo set para comparar.",
                top_left="SIN CORRIDAS",
                top_right="0 corridas",
            ),
            unsafe_allow_html=True,
        )
        return

    hide_errors = st.checkbox(
        "Ocultar corridas con errores",
        value=True,
        key="hide_failed_runs",
        help="Útil para no mezclar intentos sin API key con las corridas válidas.",
    )
    if hide_errors:
        saved = [item for item in saved if item["errors"] == 0]

    only_latest = st.checkbox(
        "Solo la última corrida por modelo",
        value=True,
        key="only_latest_runs",
        help="Muestra la corrida más reciente de cada proveedor y modelo.",
    )
    if only_latest:
        latest: dict[tuple[str, str], dict] = {}
        for item in saved:
            key = (item["provider"], item["model"])
            latest.setdefault(key, item)
        saved = list(latest.values())

    if not saved:
        st.markdown(
            notice(
                "info",
                "Sin corridas válidas",
                "Configura una API key y vuelve a ejecutar la evaluación, o "
                "desactiva los filtros para ver los intentos con errores.",
            ),
            unsafe_allow_html=True,
        )
        return

    st.markdown(comparison_table(saved), unsafe_allow_html=True)
    st.caption("Los reportes completos quedan en eval/results/ como JSON y CSV.")


def render_guide() -> None:
    st.markdown(
        page_head(
            "Cómo usar el taller",
            "Qué hace la app, cómo se configura y qué no promete. La decisión "
            "final siempre es humana.",
            [
                ("Prompt", "prompts/triage_v1.md"),
                ("Tests", "39"),
                ("Proveedores", "5"),
            ],
        ),
        unsafe_allow_html=True,
    )

    with st.container(key="guia-doc"):
        st.markdown(GUIDE_TEXT)
