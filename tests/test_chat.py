import pytest

from triage.chat import ask_followup, build_chat_system_prompt
from triage.models import TriageResult
from triage.providers import ProviderError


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


def test_build_chat_system_prompt_includes_ticket():
    prompt = build_chat_system_prompt(_result(), "Reporte con [EMAIL]")
    assert "Login roto" in prompt
    assert "[EMAIL]" in prompt
    assert "Ticket actual" in prompt


def test_ask_followup_mock():
    reply = ask_followup(
        "¿Por qué P1?",
        _result(),
        "texto",
        provider="mock",
        model="mock",
    )
    assert "Modo mock" in reply.content
    assert reply.provider == "mock"
    assert reply.fallback_used is False


def test_ask_followup_fallback(monkeypatch):
    def fake_call_chat(provider, model, messages, **kwargs):
        if provider == "gemini":
            raise ProviderError("Gemini caído")
        return "Respuesta de Groq", 10, 20

    monkeypatch.setattr("triage.chat.call_chat", fake_call_chat)
    reply = ask_followup(
        "¿Por qué P1?",
        _result(),
        "texto",
        provider="gemini",
        model="gemini-3.1-flash-lite",
        fallback_provider="groq",
        fallback_model="qwen/qwen3.8-27b",
    )
    assert reply.fallback_used is True
    assert reply.provider == "groq"
    assert reply.content == "Respuesta de Groq"
    assert reply.prompt_tokens == 10
    assert reply.completion_tokens == 20


def test_ask_followup_redacts_question(monkeypatch):
    captured = {}

    def fake_call_chat(provider, model, messages, **kwargs):
        captured["messages"] = messages
        return "ok", 0, 0

    monkeypatch.setattr("triage.chat.call_chat", fake_call_chat)
    ask_followup(
        "Mi correo es maria@example.com, ¿qué hago?",
        _result(),
        "texto",
        provider="mock",
        model="mock",
    )
    user_message = captured["messages"][-1]["content"]
    assert "maria@example.com" not in user_message
    assert "[EMAIL]" in user_message


def test_ask_followup_empty_raises():
    with pytest.raises(ValueError):
        ask_followup("   ", _result(), "texto")
