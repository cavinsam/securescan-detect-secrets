from app.engine.native import scan_text


def test_native_engine_detects_synthetic_aws_key() -> None:
    text = "aws_key = AKIA1234567890ABCDEF"
    matches = scan_text(text)
    assert len(matches) == 1
    assert matches[0].line_start == 1
    assert matches[0].category == "api_key_secret"


def test_native_engine_does_not_detect_placeholder() -> None:
    text = "aws_key = AKIA_PLACEHOLDER_EXAMPLE"
    assert scan_text(text) == []
