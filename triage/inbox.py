"""Bandeja compartida de reportes entrantes.

En producción usa Supabase (REST y service key en el servidor). En local puede
usar una tabla SQLite dentro de la misma base del triage, activada con
TRIAGE_INBOX=local. El navegador nunca recibe la service key.
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Iterable, Mapping

import requests

from .pii import redact
from .storage import database_path

TABLE = "incoming_reports"
STATUSES = {"nuevo", "en_triage", "triado", "descartado"}
URGENCIES = ["Baja", "Media", "Alta", "Crítica"]


class InboxError(RuntimeError):
    """Error al leer o escribir la bandeja compartida."""


@dataclass(frozen=True)
class IncomingReport:
    id: str
    created_at: str
    reporter: str
    area: str
    urgency: str
    description: str
    steps: str
    expected: str
    environment: str
    status: str
    triaged_ticket_id: int | None = None
    source: str = "form"

    @property
    def folio(self) -> str:
        raw = str(self.id)
        if raw.isdigit():
            return f"#{int(raw):03d}"
        return f"#{raw[:8]}"

    @property
    def who(self) -> str:
        return self.reporter.strip() or "Anónimo"

    def as_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["folio"] = self.folio
        data["who"] = self.who
        return data

    @classmethod
    def from_mapping(cls, row: Mapping[str, object]) -> "IncomingReport":
        ticket = row.get("triaged_ticket_id")
        try:
            ticket_id = int(ticket) if ticket not in (None, "") else None
        except (TypeError, ValueError):
            ticket_id = None
        return cls(
            id=str(row.get("id", "")),
            created_at=str(row.get("created_at", "")),
            reporter=str(row.get("reporter") or ""),
            area=str(row.get("area") or "Sin área"),
            urgency=str(row.get("urgency") or "Media"),
            description=str(row.get("description") or ""),
            steps=str(row.get("steps") or ""),
            expected=str(row.get("expected") or ""),
            environment=str(row.get("environment") or ""),
            status=str(row.get("status") or "nuevo"),
            triaged_ticket_id=ticket_id,
            source=str(row.get("source") or "form"),
        )


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name, default) or "").strip()


def supabase_url() -> str:
    return _env("SUPABASE_URL").rstrip("/")


def supabase_key() -> str:
    return _env("SUPABASE_SERVICE_KEY") or _env("SUPABASE_KEY")


def is_remote_enabled() -> bool:
    return bool(supabase_url() and supabase_key())


def inbox_mode() -> str:
    if is_remote_enabled():
        return "supabase"
    if _env("TRIAGE_INBOX").lower() in {"local", "1", "true", "yes"}:
        return "local"
    return "off"


def is_enabled() -> bool:
    return inbox_mode() != "off"


def _supabase_headers(*, representation: bool = False) -> dict[str, str]:
    key = supabase_key()
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if representation:
        headers["Prefer"] = "return=representation"
    return headers


def _supabase_request(
    method: str,
    *,
    params: Mapping[str, str] | None = None,
    json: Mapping[str, object] | None = None,
    representation: bool = False,
) -> object:
    url = f"{supabase_url()}/rest/v1/{TABLE}"
    try:
        response = requests.request(
            method,
            url,
            headers=_supabase_headers(representation=representation),
            params=params,
            json=json,
            timeout=10,
        )
    except requests.RequestException as exc:
        raise InboxError(f"No se pudo conectar con Supabase: {exc}") from exc
    if response.status_code >= 400:
        detail = response.text.strip().replace("\n", " ")[:220]
        raise InboxError(
            f"Supabase respondió {response.status_code}. {detail}"
        )
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise InboxError("Supabase devolvió una respuesta ilegible.") from exc


def _local_connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def init_local_inbox() -> None:
    connection = _local_connect()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS incoming_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                reporter TEXT NOT NULL DEFAULT '',
                area TEXT NOT NULL DEFAULT '',
                urgency TEXT NOT NULL DEFAULT 'Media',
                description TEXT NOT NULL,
                steps TEXT NOT NULL DEFAULT '',
                expected TEXT NOT NULL DEFAULT '',
                environment TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'nuevo',
                triaged_ticket_id INTEGER,
                source TEXT NOT NULL DEFAULT 'form'
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def _clean(value: str | None, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def _redacted(value: str | None, limit: int) -> str:
    return redact(_clean(value, limit)).text


def submit_report(
    *,
    reporter: str = "",
    area: str = "Otro",
    urgency: str = "Media",
    description: str,
    steps: str = "",
    expected: str = "",
    environment: str = "",
    source: str = "form",
) -> IncomingReport:
    """Redacta y guarda un reporte. Nunca persiste el texto original."""

    description_clean = _clean(description, 4000)
    if len(description_clean) < 20:
        raise InboxError("La descripción debe tener al menos 20 caracteres.")

    urgency = urgency if urgency in URGENCIES else "Media"
    payload = {
        "reporter": _redacted(reporter, 80),
        "area": _clean(area, 60) or "Otro",
        "urgency": urgency,
        "description": _redacted(description_clean, 4000),
        "steps": _redacted(steps, 2000),
        "expected": _redacted(expected, 1000),
        "environment": _redacted(environment, 200),
        "status": "nuevo",
        "source": _clean(source, 30) or "form",
    }

    if is_remote_enabled():
        data = _supabase_request(
            "POST",
            json=payload,
            representation=True,
        )
        if not isinstance(data, list) or not data:
            raise InboxError("Supabase no devolvió el reporte creado.")
        return IncomingReport.from_mapping(data[0])

    init_local_inbox()
    connection = _local_connect()
    try:
        cursor = connection.execute(
            """
            INSERT INTO incoming_reports (
                created_at, reporter, area, urgency, description,
                steps, expected, environment, status, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                payload["reporter"],
                payload["area"],
                payload["urgency"],
                payload["description"],
                payload["steps"],
                payload["expected"],
                payload["environment"],
                "nuevo",
                payload["source"],
            ),
        )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM incoming_reports WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        raise InboxError("No se pudo leer el reporte guardado.")
    return IncomingReport.from_mapping(dict(row))


def list_incoming(
    *,
    statuses: Iterable[str] | None = None,
    limit: int = 8,
) -> list[IncomingReport]:
    selected = tuple(statuses or ("nuevo", "en_triage"))
    selected = tuple(status for status in selected if status in STATUSES)
    if not selected:
        return []

    if is_remote_enabled():
        params = {
            "select": "*",
            "order": "created_at.desc",
            "limit": str(max(1, min(limit, 50))),
            "status": f"in.({','.join(selected)})",
        }
        data = _supabase_request("GET", params=params)
        if not isinstance(data, list):
            return []
        return [IncomingReport.from_mapping(row) for row in data]

    init_local_inbox()
    placeholders = ",".join("?" for _ in selected)
    connection = _local_connect()
    try:
        rows = connection.execute(
            f"""
            SELECT * FROM incoming_reports
            WHERE status IN ({placeholders})
            ORDER BY id DESC
            LIMIT ?
            """,
            (*selected, max(1, min(limit, 50))),
        ).fetchall()
    finally:
        connection.close()
    return [IncomingReport.from_mapping(dict(row)) for row in rows]


def get_report(report_id: str) -> IncomingReport | None:
    if is_remote_enabled():
        data = _supabase_request(
            "GET",
            params={"select": "*", "id": f"eq.{report_id}", "limit": "1"},
        )
        if isinstance(data, list) and data:
            return IncomingReport.from_mapping(data[0])
        return None

    init_local_inbox()
    connection = _local_connect()
    try:
        row = connection.execute(
            "SELECT * FROM incoming_reports WHERE id = ?",
            (int(report_id),),
        ).fetchone()
    finally:
        connection.close()
    return IncomingReport.from_mapping(dict(row)) if row else None


def delete_report(report_id: str) -> None:
    """Elimina un reporte de la bandeja. No toca las fichas guardadas."""

    if is_remote_enabled():
        _supabase_request("DELETE", params={"id": f"eq.{report_id}"})
        return

    try:
        numeric_id = int(report_id)
    except (TypeError, ValueError) as exc:
        raise InboxError("El reporte no tiene un identificador válido.") from exc

    init_local_inbox()
    connection = _local_connect()
    try:
        connection.execute(
            "DELETE FROM incoming_reports WHERE id = ?",
            (numeric_id,),
        )
        connection.commit()
    finally:
        connection.close()


def mark_status(
    report_id: str,
    status: str,
    *,
    triaged_ticket_id: int | None = None,
) -> None:
    if status not in STATUSES:
        raise InboxError(f"Estado inválido: {status}")

    payload: dict[str, object] = {"status": status}
    if triaged_ticket_id is not None:
        payload["triaged_ticket_id"] = int(triaged_ticket_id)

    if is_remote_enabled():
        _supabase_request(
            "PATCH",
            params={"id": f"eq.{report_id}"},
            json=payload,
        )
        return

    init_local_inbox()
    connection = _local_connect()
    try:
        connection.execute(
            """
            UPDATE incoming_reports
            SET status = ?, triaged_ticket_id = COALESCE(?, triaged_ticket_id)
            WHERE id = ?
            """,
            (status, triaged_ticket_id, int(report_id)),
        )
        connection.commit()
    finally:
        connection.close()


def count_new() -> int:
    return _count_statuses(("nuevo",))


def count_pending() -> int:
    return _count_statuses(("nuevo", "en_triage"))


def _count_statuses(statuses: tuple[str, ...]) -> int:
    if not is_enabled():
        return 0
    if is_remote_enabled():
        data = _supabase_request(
            "GET",
            params={
                "select": "id",
                "status": f"in.({','.join(statuses)})",
                "limit": "200",
            },
        )
        return len(data) if isinstance(data, list) else 0

    init_local_inbox()
    placeholders = ",".join("?" for _ in statuses)
    connection = _local_connect()
    try:
        row = connection.execute(
            f"SELECT COUNT(*) AS n FROM incoming_reports WHERE status IN ({placeholders})",
            statuses,
        ).fetchone()
    finally:
        connection.close()
    return int(row["n"]) if row else 0


def compose_report(report: IncomingReport) -> str:
    """Texto que se carga en la mesa para triage."""

    lines = [report.description]
    if report.steps:
        lines.extend(["", "Pasos para reproducir:", report.steps])
    if report.expected:
        lines.extend(["", "Resultado esperado:", report.expected])
    if report.environment:
        lines.extend(["", "Ambiente:", report.environment])
    return "\n".join(lines).strip()
