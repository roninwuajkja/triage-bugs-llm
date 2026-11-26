from triage.pii import redact


def test_redact_email_rut_and_phone():
    text = "Contacto: maria@example.com, RUT 12.345.678-9, fono +56 9 1234 5678"
    result = redact(text)
    assert "maria@example.com" not in result.text
    assert "12.345.678-9" not in result.text
    assert "1234 5678" not in result.text
    assert result.counts["emails"] == 1
    assert result.counts["RUT"] == 1
    assert result.counts["teléfonos"] == 1


def test_no_false_positive_on_time_and_error_code():
    text = "El error 500 ocurrió a las 10:30 del 24-11-2026."
    assert redact(text).text == text


def test_redact_url_secret():
    text = "https://api.example.com/v1?token=abc123&x=1"
    result = redact(text)
    assert "abc123" not in result.text
    assert "token=[REDACTADO]" in result.text
    assert result.counts["URLs con credenciales"] == 1


def test_redact_ip():
    result = redact("Servidor 192.168.1.10")
    assert "192.168.1.10" not in result.text
    assert result.counts["IPs"] == 1


def test_redact_bearer_secret():
    result = redact("Bearer abcdefghijklmnopqrstuvwxyz123456")
    assert "abcdefghijklmnopqrstuvwxyz123456" not in result.text
    assert result.counts["secretos"] == 1
