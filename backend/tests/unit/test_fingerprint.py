from app.engine.fingerprint import fingerprint, mask_secret


def test_fingerprint_is_stable(monkeypatch) -> None:
    monkeypatch.setenv("FINGERPRINT_KEY", "FAKE_FINGERPRINT_KEY_FOR_TESTS_MINIMUM_32_CHARS")
    from app.core.config import get_settings

    get_settings.cache_clear()
    value = "synthetic-secret-value"
    assert fingerprint(value) == fingerprint(value)
    assert mask_secret(value) != value
