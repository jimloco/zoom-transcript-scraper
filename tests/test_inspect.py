"""Unit tests for --inspect artifact redaction logic."""

from __future__ import annotations

from zoom_transcript_scraper.inspect import _redact_passcode


def test_redact_passcode_strips_pwd_query_param() -> None:
    url = "https://zoom.us/rec/play/abc?pwd=SuperSecret123&other=1"
    redacted = _redact_passcode(url)
    assert "SuperSecret123" not in redacted
    assert "pwd=[REDACTED]" in redacted
    assert "other=1" in redacted


def test_redact_passcode_case_insensitive() -> None:
    url = "https://zoom.us/rec/play/abc?PWD=SuperSecret123"
    redacted = _redact_passcode(url)
    assert "SuperSecret123" not in redacted


def test_redact_passcode_leaves_url_without_pwd_unchanged() -> None:
    url = "https://zoom.us/rec/play/abc?other=1"
    assert _redact_passcode(url) == url
