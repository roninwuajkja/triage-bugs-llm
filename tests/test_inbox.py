from __future__ import annotations

from triage import inbox


def _use_local(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("TRIAGE_DB", str(tmp_path / "inbox.db"))
    monkeypatch.setenv("TRIAGE_INBOX", "local")
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)


def test_local_inbox_redacts_and_roundtrips(tmp_path, monkeypatch):
    _use_local(tmp_path, monkeypatch)

    report = inbox.submit_report(
        reporter="Soporte",
        area="Acceso y sesión",
        urgency="Alta",
        description=(
            "Desde ayer no puedo entrar. Mi correo es maria@example.com "
            "y mi RUT es 12.345.678-9."
        ),
        steps="Abrir Chrome e ingresar la clave.",
        environment="Chrome en Windows",
    )

    assert report.status == "nuevo"
    assert "[EMAIL]" in report.description
    assert "[RUT]" in report.description
    assert "maria@example.com" not in report.description
    assert inbox.count_new() == 1

    listed = inbox.list_incoming()
    assert [item.id for item in listed] == [report.id]
    assert listed[0].who == "Soporte"

    text = inbox.compose_report(listed[0])
    assert text.startswith("Desde ayer no puedo entrar.")
    assert "Pasos para reproducir:" in text
    assert "Acceso y sesión" not in text


def test_local_inbox_status_and_ticket_link(tmp_path, monkeypatch):
    _use_local(tmp_path, monkeypatch)

    report = inbox.submit_report(
        description="La exportación tarda más de un minuto y queda en blanco.",
        area="Reportes y exportaciones",
        urgency="Media",
    )
    assert inbox.count_pending() == 1

    inbox.mark_status(report.id, "triado", triaged_ticket_id=42)
    updated = inbox.get_report(report.id)

    assert updated is not None
    assert updated.status == "triado"
    assert updated.triaged_ticket_id == 42
    assert inbox.count_new() == 0
    assert inbox.count_pending() == 0
    assert inbox.list_incoming() == []


def test_local_inbox_delete_report(tmp_path, monkeypatch):
    _use_local(tmp_path, monkeypatch)

    report = inbox.submit_report(
        description="Este reporte era una prueba y debe desaparecer de la bandeja.",
    )
    assert inbox.count_pending() == 1

    inbox.delete_report(report.id)

    assert inbox.get_report(report.id) is None
    assert inbox.count_pending() == 0
    assert inbox.list_incoming() == []


def test_local_inbox_rejects_short_description(tmp_path, monkeypatch):
    _use_local(tmp_path, monkeypatch)

    try:
        inbox.submit_report(description="Muy corto")
    except inbox.InboxError as exc:
        assert "20 caracteres" in str(exc)
    else:
        raise AssertionError("El reporte corto debería fallar.")
