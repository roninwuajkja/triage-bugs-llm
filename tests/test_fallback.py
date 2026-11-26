import pytest

from triage.models import TriageResult
from triage.triage import TriageError, TriageRun, run_triage_with_fallback


def _result() -> TriageResult:
    return TriageResult.model_validate(
        {
            "title": "Login roto",
            "category": "bug_funcional",
            "severity": "P1",
            "component": "autenticacion",
            "confidence": 0.8,
            "summary": "El login no funciona y la pantalla queda en blanco.",
            "missing_info": ["Pasos"],
            "repro_steps": ["Abrir login"],
            "suggested_labels": ["login"],
            "needs_human_review": True,
            "rationale": "Afecta el acceso y requiere revisión.",
        }
    )


def _run(provider: str, model: str) -> TriageRun:
    return TriageRun(
        result=_result(),
        provider=provider,
        model=model,
        raw_response="{}",
        redacted_text="texto",
        original_text="texto",
    )


def test_fallback_used(monkeypatch):
    def fake_run(text, provider, model, redact_pii=True, max_attempts=2):
        if provider == "gemini":
            raise TriageError("Gemini sin cuota")
        return _run(provider, model)

    monkeypatch.setattr("triage.triage.run_triage", fake_run)
    run = run_triage_with_fallback(
        "reporte",
        "gemini",
        "gemini-3.1-flash-lite",
        fallback_provider="groq",
        fallback_model="qwen/qwen3.8-27b",
    )
    assert run.fallback_used is True
    assert run.provider == "groq"
    assert run.model == "qwen/qwen3.8-27b"
    assert run.primary_provider == "gemini"
    assert run.primary_model == "gemini-3.1-flash-lite"
    assert "sin cuota" in (run.fallback_reason or "")


def test_no_fallback_raises(monkeypatch):
    def fake_run(text, provider, model, redact_pii=True, max_attempts=2):
        raise TriageError("Gemini caído")

    monkeypatch.setattr("triage.triage.run_triage", fake_run)
    with pytest.raises(TriageError):
        run_triage_with_fallback("reporte", "gemini", "gemini-3.1-flash-lite")


def test_both_fail_raises_combined(monkeypatch):
    def fake_run(text, provider, model, redact_pii=True, max_attempts=2):
        raise TriageError(f"{provider} caído")

    monkeypatch.setattr("triage.triage.run_triage", fake_run)
    with pytest.raises(TriageError) as exc_info:
        run_triage_with_fallback(
            "reporte",
            "gemini",
            "gemini-3.1-flash-lite",
            fallback_provider="groq",
            fallback_model="qwen/qwen3.8-27b",
        )
    message = str(exc_info.value)
    assert "Falló gemini" in message
    assert "groq" in message


def test_empty_text_raises():
    with pytest.raises(TriageError):
        run_triage_with_fallback(
            "   ",
            "gemini",
            "gemini-3.1-flash-lite",
            fallback_provider="groq",
        )
