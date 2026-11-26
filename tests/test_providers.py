import pytest

from triage import providers


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in (
        "LLM_PROVIDER",
        "LLM_MODEL",
        "LLM_FALLBACK",
        "LLM_FALLBACK_MODEL",
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "OPENROUTER_API_KEY",
        "OLLAMA_API_KEY",
        "OLLAMA_BASE_URL",
    ):
        monkeypatch.delenv(name, raising=False)


def test_default_provider_is_mock_without_keys():
    assert providers.default_provider_name() == "mock"


def test_default_provider_prefers_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini")
    assert providers.default_provider_name() == "gemini"


def test_default_provider_uses_groq_when_only_groq(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq")
    assert providers.default_provider_name() == "groq"


def test_configured_provider_wins_when_key_present(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq")
    assert providers.default_provider_name() == "groq"


def test_configured_provider_without_key_falls_back(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq")
    assert providers.default_provider_name() == "groq"


def test_default_model_uses_configured_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "gemini-custom")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    assert providers.default_model_name("gemini") == "gemini-custom"


def test_default_model_ignores_mock_placeholder(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "mock")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    assert (
        providers.default_model_name("gemini")
        == providers.PROVIDERS["gemini"].default_model
    )


def test_default_model_for_fallback_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "gemini-custom")
    assert (
        providers.default_model_name("groq")
        == providers.PROVIDERS["groq"].default_model
    )


def test_fallback_prefers_configured(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("LLM_FALLBACK", "groq")
    assert providers.fallback_provider_name("gemini") == "groq"


def test_fallback_skips_primary(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("LLM_FALLBACK", "gemini")
    assert providers.fallback_provider_name("gemini") == "groq"


def test_fallback_none_without_alternate_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    assert providers.fallback_provider_name("gemini") is None


def test_fallback_model_uses_configured(monkeypatch):
    monkeypatch.setenv("LLM_FALLBACK", "groq")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "llama-custom")
    assert providers.fallback_model_name("groq") == "llama-custom"


def test_fallback_model_uses_provider_default_for_other(monkeypatch):
    monkeypatch.setenv("LLM_FALLBACK", "groq")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "llama-custom")
    assert (
        providers.fallback_model_name("gemini")
        == providers.PROVIDERS["gemini"].default_model
    )


def test_provider_key_present_ignores_whitespace(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "   ")
    assert providers.provider_key_present(providers.PROVIDERS["gemini"]) is False


def test_test_connection_mock():
    ok, message, latency = providers.test_connection("mock", "mock")
    assert ok is True
    assert "Mock" in message
    assert latency == 0.0
