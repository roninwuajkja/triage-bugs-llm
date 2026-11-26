"""Persistencia local en SQLite.

Por defecto guarda solo el texto redactado. El texto original queda
opcional y apagado, para no acumular datos personales sin necesidad.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import TriageResult
from .taxonomy import STATUSES

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "triage.db"


def database_path() -> Path:
    raw = os.getenv("TRIAGE_DB", "").strip()
    return Path(raw) if raw else DEFAULT_DB_PATH


def _db_path() -> Path:
    return database_path()


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    connection = _connect()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                title TEXT NOT NULL,
                raw_text TEXT,
                redacted_text TEXT NOT NULL,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                prompt_tokens INTEGER NOT NULL,
                completion_tokens INTEGER NOT NULL,
                cost_usd REAL NOT NULL,
                result_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'nuevo'
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    ticket = dict(row)
    result_json = ticket.pop("result_json", "{}")
    try:
        ticket["result"] = json.loads(result_json)
    except json.JSONDecodeError:
        ticket["result"] = {}
    return ticket


def save_ticket(
    *,
    result: TriageResult,
    redacted_text: str,
    provider: str,
    model: str,
    latency_ms: float,
    prompt_tokens: int,
    completion_tokens: int,
    cost_usd: float,
    raw_text: str | None = None,
    status: str = "nuevo",
) -> int:
    if status not in STATUSES:
        raise ValueError(f"Estado inválido: {status}")

    connection = _connect()
    try:
        cursor = connection.execute(
            """
            INSERT INTO tickets (
                created_at, title, raw_text, redacted_text, provider, model,
                latency_ms, prompt_tokens, completion_tokens, cost_usd,
                result_json, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                result.title,
                raw_text,
                redacted_text,
                provider,
                model,
                latency_ms,
                prompt_tokens,
                completion_tokens,
                cost_usd,
                result.model_dump_json(),
                status,
            ),
        )
        connection.commit()
        return int(cursor.lastrowid)
    finally:
        connection.close()


def clear_tickets() -> int:
    """Borra todas las fichas guardadas. No toca la bandeja de entrada."""

    connection = _connect()
    try:
        count = int(
            connection.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        )
        connection.execute("DELETE FROM tickets")
        connection.commit()
        return count
    finally:
        connection.close()


def list_tickets(limit: int = 200) -> list[dict[str, Any]]:
    connection = _connect()
    try:
        rows = connection.execute(
            "SELECT * FROM tickets ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    finally:
        connection.close()
    return [_row_to_dict(row) for row in rows]


def get_ticket(ticket_id: int) -> dict[str, Any] | None:
    connection = _connect()
    try:
        row = connection.execute(
            "SELECT * FROM tickets WHERE id = ?",
            (ticket_id,),
        ).fetchone()
    finally:
        connection.close()
    return _row_to_dict(row) if row else None


def update_status(ticket_id: int, status: str) -> bool:
    if status not in STATUSES:
        raise ValueError(f"Estado inválido: {status}")
    connection = _connect()
    try:
        cursor = connection.execute(
            "UPDATE tickets SET status = ? WHERE id = ?",
            (status, ticket_id),
        )
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()
