from app.providers.mock import MockProvider


def test_mock_provider_validation_modes() -> None:
    provider = MockProvider()
    assert provider.validate("synthetic-fingerprint", "active").status == "active"
    assert provider.validate("synthetic-fingerprint", "inactive").status == "inactive"
    assert provider.validate("synthetic-fingerprint", "unknown").status == "unknown"


def test_mock_verification_is_independent_from_rotation() -> None:
    provider = MockProvider()
    rotation = provider.rotate("synthetic-fingerprint")
    verification = provider.verify_revoked("synthetic-fingerprint")
    assert rotation.reason_code == "revoked"
    assert verification.status == "inactive"
