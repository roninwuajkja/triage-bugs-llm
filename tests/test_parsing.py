import pytest

from triage.parsing import parse_triage_result

VALID = """
{
  "title": "Login roto en Chrome",
  "category": "bug_funcional",
  "severity": "P1",
  "component": "autenticacion",
  "confidence": 0.86,
  "summary": "El login no completa el acceso y la pantalla queda en blanco.",
  "missing_info": ["Pasos para reproducir"],
  "repro_steps": ["Abrir login", "Ingresar credenciales"],
  "suggested_labels": ["login", "P1"],
  "needs_human_review": true,
  "rationale": "El acceso está bloqueado y no hay workaround claro."
}
"""


def test_parse_valid_json():
    result = parse_triage_result(VALID)
    assert result.category == "bug_funcional"
    assert result.severity == "P1"
    assert result.component == "autenticacion"
    assert result.confidence == 0.86
    assert result.needs_human_review is True


def test_parse_markdown_fence():
    result = parse_triage_result(f"```json\n{VALID}\n```")
    assert result.title == "Login roto en Chrome"


def test_normalize_aliases():
    raw = """
    {
      "title": "Error de login",
      "category": "Funcional",
      "severity": "alta",
      "component": "Auth",
      "confidence": "80%",
      "summary": "El login falla para todos los usuarios.",
      "needs_human_review": "sí",
      "rationale": "Afecta el acceso y requiere revisión."
    }
    """
    result = parse_triage_result(raw)
    assert result.category == "bug_funcional"
    assert result.severity == "P1"
    assert result.component == "autenticacion"
    assert result.confidence == 0.8
    assert result.needs_human_review is True


def test_invalid_json_raises():
    with pytest.raises(ValueError):
        parse_triage_result("esto no es json")
