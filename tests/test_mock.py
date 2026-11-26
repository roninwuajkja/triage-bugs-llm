from triage.mock import mock_triage
from triage.models import TriageResult


def test_mock_login_is_functional_p1_auth():
    payload = mock_triage(
        "Hola, no puedo entrar. Pongo mi clave y la pantalla queda en blanco "
        "en Chrome, siempre. Es urgente."
    )
    result = TriageResult.model_validate(payload)
    assert result.category == "bug_funcional"
    assert result.severity == "P1"
    assert result.component == "autenticacion"


def test_mock_security_is_p0():
    payload = mock_triage(
        "Un usuario puede ver los datos de otra empresa en el listado de clientes."
    )
    result = TriageResult.model_validate(payload)
    assert result.category == "seguridad"
    assert result.severity == "P0"


def test_mock_visual_is_p3():
    payload = mock_triage(
        "El color del botón cambió y no se ve bien en modo oscuro."
    )
    result = TriageResult.model_validate(payload)
    assert result.category == "bug_visual"
    assert result.severity == "P3"


def test_mock_infra_backup():
    payload = mock_triage(
        "El backup diario falló tres días y no sabemos si hay respaldo."
    )
    result = TriageResult.model_validate(payload)
    assert result.category == "infraestructura"
    assert result.component == "infraestructura"
