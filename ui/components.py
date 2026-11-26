"""Piezas HTML del Taller de triage."""

from __future__ import annotations

from typing import Any, Iterable, Mapping

from triage.taxonomy import (
    CATEGORY_LABELS,
    COMPONENT_LABELS,
    SEVERITY_LABELS,
    STATUS_LABELS,
)

from .theme import (
    SEVERITY_WORDS,
    esc,
    fmt_date,
    fmt_int,
    fmt_ms,
    fmt_pct,
    fmt_usd,
    severity_stamp,
    status_tag,
    tag_chips,
)


def page_head(
    title: str,
    deck: str,
    meta: Iterable[tuple[str, str]] | None = None,
) -> str:
    meta_html = "".join(
        f"<span>{esc(label)} <b>{esc(value)}</b></span>"
        for label, value in (meta or [])
    )
    return (
        '<div class="page-head">'
        f'<h1><span class="mark">{esc(title)}</span></h1>'
        f'<p class="deck">{esc(deck)}</p>'
        f'<div class="page-meta">{meta_html}</div>'
        "</div>"
    )


def section_label(text: str) -> str:
    return f'<div class="section-label">{esc(text)}</div>'


def metric_strip(items: Iterable[tuple[str, str, str]]) -> str:
    cells = "".join(
        '<div class="board-cell">'
        f'<span class="board-label">{esc(label)}</span>'
        f'<span class="board-value">{esc(value)}</span>'
        f'<span class="board-note">{esc(note)}</span>'
        "</div>"
        for label, value, note in items
    )
    return f'<div class="board">{cells}</div>'


def empty_panel(
    title: str,
    body: str,
    rows: Iterable[tuple[str, str]],
    foot: str,
    top_left: str = "SIN DATOS",
    top_right: str = "Vacío",
) -> str:
    rows_html = "".join(
        f'<li><span class="k">{esc(key)}</span><span>{esc(value)}</span></li>'
        for key, value in rows
    )
    return (
        '<div class="sheet">'
        f'<div class="sheet-top"><span class="sheet-sticker">{esc(top_left)}</span>'
        f"<span>{esc(top_right)}</span></div>"
        f'<p class="sheet-title">{esc(title)}</p>'
        f'<p class="sheet-body">{esc(body)}</p>'
        f'<ul class="sheet-list">{rows_html}</ul>'
        f'<p class="sheet-foot">{esc(foot)}</p>'
        "</div>"
    )


def ficha_html(
    result: Any,
    *,
    ticket_id: int | None = None,
    status: str | None = None,
) -> str:
    data: Mapping[str, Any] = (
        result.model_dump() if hasattr(result, "model_dump") else dict(result)
    )

    category = CATEGORY_LABELS.get(
        str(data.get("category", "")), str(data.get("category", ""))
    )
    component = COMPONENT_LABELS.get(
        str(data.get("component", "")), str(data.get("component", ""))
    )
    severity = str(data.get("severity", "P3"))
    confidence = float(data.get("confidence", 0.0) or 0.0)
    missing = list(data.get("missing_info") or [])
    steps = list(data.get("repro_steps") or [])
    labels = [
        CATEGORY_LABELS.get(str(label))
        or COMPONENT_LABELS.get(str(label))
        or SEVERITY_LABELS.get(str(label))
        or SEVERITY_LABELS.get(str(label).upper())
        or str(label)
        for label in (data.get("suggested_labels") or [])
    ]
    needs_review = bool(data.get("needs_human_review"))

    folio = f"FICHA #{ticket_id:03d}" if ticket_id is not None else "BORRADOR"
    status_part = (
        f'<span class="sep">/</span>{status_tag(status)}' if status else ""
    )

    if missing:
        missing_html = (
            "<ol>"
            + "".join(f"<li>{esc(item)}</li>" for item in missing)
            + "</ol>"
        )
    else:
        missing_html = (
            '<p class="ticket-empty">No se detectó información crítica faltante.</p>'
        )

    if steps:
        steps_html = (
            "<ol>" + "".join(f"<li>{esc(item)}</li>" for item in steps) + "</ol>"
        )
    else:
        steps_html = (
            '<p class="ticket-empty">No se pudieron inferir pasos de reproducción.</p>'
        )

    if needs_review:
        review_class = "review-warn"
        review_title = "Revisión humana"
        review_text = (
            "El modelo marcó este ticket para revisión antes de asignar o cerrar."
        )
    else:
        review_class = "review-ok"
        review_title = "Sin bloqueo"
        review_text = (
            "El modelo no marcó revisión obligatoria. La revisión del equipo "
            "sigue siendo el paso final."
        )

    return (
        '<article class="ticket">'
        '<div class="ticket-top">'
        f'<span class="ticket-folio">{esc(folio)}</span>'
        f'<span class="sep">/</span><span>{esc(category)}</span>'
        f'<span class="sep">/</span><span>{esc(component)}</span>'
        f"{status_part}"
        f"{severity_stamp(severity)}"
        "</div>"
        f'<h2 class="ticket-title">{esc(data.get("title", ""))}</h2>'
        f'<p class="ticket-summary">{esc(data.get("summary", ""))}</p>'
        '<div class="ticket-grid">'
        '<div class="ticket-cell"><span class="cell-k">Categoría</span>'
        f'<span class="cell-v">{esc(category)}</span></div>'
        '<div class="ticket-cell"><span class="cell-k">Componente</span>'
        f'<span class="cell-v">{esc(component)}</span></div>'
        '<div class="ticket-cell"><span class="cell-k">Confianza</span>'
        f'<span class="cell-v mono">{confidence:.0%}</span>'
        f'<span class="meter"><span style="width:{max(0, min(100, confidence * 100)):.0f}%"></span></span></div>'
        '<div class="ticket-cell"><span class="cell-k">Revisión</span>'
        f'<span class="cell-v">{"Humana" if needs_review else "Normal"}</span></div>'
        "</div>"
        '<div class="ticket-cols">'
        f'<section><h3>Falta preguntar</h3>{missing_html}</section>'
        f'<section><h3>Pasos tentativos</h3>{steps_html}</section>'
        "</div>"
        f"{tag_chips(labels)}"
        f'<div class="review {review_class}">'
        f"<strong>{esc(review_title)}</strong> {esc(review_text)}"
        "</div>"
        "</article>"
    )


def ticket_choice_label(ticket: Mapping[str, Any]) -> str:
    result = ticket.get("result") or {}
    severity = str(result.get("severity", "P3"))
    word = SEVERITY_WORDS.get(severity, "Baja")
    status = STATUS_LABELS.get(
        str(ticket.get("status", "nuevo")), str(ticket.get("status", "nuevo"))
    )
    title = str(result.get("title") or ticket.get("title") or "Sin título")
    return f"#{int(ticket.get('id', 0)):03d}  ·  {severity} {word}  ·  {status}  ·  {title}"


def queue_meta_line(ticket: Mapping[str, Any]) -> str:
    return (
        '<div class="page-meta">'
        f"<span>Guardada <b>{esc(fmt_date(str(ticket.get('created_at', ''))))}</b></span>"
        f"<span>Estado <b>{esc(STATUS_LABELS.get(str(ticket.get('status', 'nuevo')), 'Nuevo'))}</b></span>"
        "</div>"
    )


def _expected_label(value: str) -> str:
    if value in CATEGORY_LABELS:
        return CATEGORY_LABELS[value]
    if value in COMPONENT_LABELS:
        return COMPONENT_LABELS[value]
    return value


def eval_results_table(report: Mapping[str, Any]) -> str:
    rows = []
    for item in report.get("results", []):
        hits = sum(
            bool(item.get(key))
            for key in ("category_ok", "severity_ok", "component_ok")
        )
        hits_text = f"{hits} de 3"
        if hits == 3:
            hits_text = "<strong>3 de 3</strong>"
        elif hits == 0:
            hits_text = '<span class="muted">0 de 3</span>'

        error = str(item.get("error") or "")
        error_cell = (
            f'<span class="muted" title="{esc(error)}">{esc(error[:90])}</span>'
            if error
            else '<span class="muted">Sin error</span>'
        )
        expected = " · ".join(
            [
                _expected_label(str(item.get("expected_category", ""))),
                str(item.get("expected_severity", "")),
                COMPONENT_LABELS.get(
                    str(item.get("expected_component", "")),
                    str(item.get("expected_component", "")),
                ),
            ]
        )
        predicted = " · ".join(
            [
                _expected_label(str(item.get("predicted_category", ""))),
                str(item.get("predicted_severity", "")),
                COMPONENT_LABELS.get(
                    str(item.get("predicted_component", "")),
                    str(item.get("predicted_component", "")),
                ),
            ]
        )
        confidence = (
            f"{float(item.get('confidence', 0.0) or 0.0):.0%}"
            if item.get("schema_valid")
            else "Sin dato"
        )
        rows.append(
            "<tr>"
            f'<td class="mono">{esc(item.get("id", ""))}</td>'
            f'<td class="hide-sm">{esc(expected)}</td>'
            f"<td>{esc(predicted)}</td>"
            f'<td class="mono">{hits_text}</td>'
            f'<td class="mono hide-sm">{esc(confidence)}</td>'
            f'<td class="hide-sm">{error_cell}</td>'
            "</tr>"
        )

    return (
        '<div class="data-wrap">'
        '<table class="data-table">'
        "<caption>Comparación caso por caso contra la etiqueta manual.</caption>"
        "<thead><tr>"
        '<th scope="col">Caso</th>'
        '<th scope="col" class="hide-sm">Esperado</th>'
        '<th scope="col">Predicho</th>'
        '<th scope="col" class="mono">Aciertos</th>'
        '<th scope="col" class="mono hide-sm">Conf.</th>'
        '<th scope="col" class="hide-sm">Error</th>'
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table></div>"
    )


def comparison_table(saved: list[Mapping[str, Any]]) -> str:
    rows = []
    for item in saved:
        rows.append(
            "<tr>"
            f'<td class="mono muted">{esc(str(item.get("created_at", ""))[:16].replace("T", " "))}</td>'
            f"<td>{esc(item.get('provider', ''))}</td>"
            f'<td class="mono">{esc(item.get("model", ""))}</td>'
            f'<td class="num">{esc(fmt_int(item.get("n_cases", 0)))}</td>'
            f'<td class="num">{esc(fmt_pct(item.get("category_accuracy", 0)))}</td>'
            f'<td class="num">{esc(fmt_pct(item.get("severity_accuracy", 0)))}</td>'
            f'<td class="num">{esc(fmt_pct(item.get("exact_match", 0)))}</td>'
            f'<td class="num">{esc(fmt_ms(item.get("avg_latency_ms", 0)))}</td>'
            f'<td class="num">{esc(fmt_ms(item.get("p95_latency_ms", 0)))}</td>'
            f'<td class="num">{esc(fmt_usd(item.get("total_cost_usd", 0)))}</td>'
            f'<td class="num">{esc(fmt_pct(item.get("schema_valid_rate", 0)))}</td>'
            f'<td class="num">{esc(fmt_int(item.get("errors", 0)))}</td>'
            "</tr>"
        )

    return (
        '<div class="data-wrap">'
        '<table class="data-table">'
        "<caption>Corridas guardadas. Una corrida, un proveedor, un modelo.</caption>"
        "<thead><tr>"
        '<th scope="col">Fecha</th>'
        '<th scope="col">Proveedor</th>'
        '<th scope="col">Modelo</th>'
        '<th scope="col" class="mono">Casos</th>'
        '<th scope="col" class="mono">Cat.</th>'
        '<th scope="col" class="mono">Sev.</th>'
        '<th scope="col" class="mono">Exacto</th>'
        '<th scope="col" class="mono">Latencia</th>'
        '<th scope="col" class="mono">P95</th>'
        '<th scope="col" class="mono">Costo USD</th>'
        '<th scope="col" class="mono">Schema</th>'
        '<th scope="col" class="mono">Errores</th>'
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table></div>"
    )


def confusion_table(matrix: Mapping[str, Mapping[str, int]]) -> str:
    labels = sorted(matrix.keys())
    if not labels:
        return '<p class="ticket-empty">Sin datos para esta matriz.</p>'

    header = "".join(
        f'<th scope="col" class="mono">{esc(_expected_label(label))}</th>'
        for label in labels
    )
    rows = []
    for expected in labels:
        cells = []
        for predicted in labels:
            count = int(matrix.get(expected, {}).get(predicted, 0))
            cell_class = "num zero" if count == 0 else "num"
            cells.append(f'<td class="{cell_class}">{count}</td>')
        rows.append(
            f'<tr><th scope="row">{esc(_expected_label(expected))}</th>'
            f"{''.join(cells)}</tr>"
        )

    return (
        '<div class="data-wrap">'
        '<table class="data-table">'
        "<caption>Filas: etiqueta manual. Columnas: predicción del modelo.</caption>"
        f'<thead><tr><th scope="col">Esperado</th>{header}</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody>"
        "</table></div>"
    )
