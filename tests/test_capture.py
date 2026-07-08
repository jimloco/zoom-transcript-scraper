"""Unit tests for capture.py's pure-logic helpers (no real browser required)."""

from __future__ import annotations

import pytest

from zoom_transcript_scraper.capture import (
    DEBUG_TIMEOUT_MULTIPLIER,
    NetworkCapture,
    _effective_timeout,
    _parse_transcript_aria_label,
)
from zoom_transcript_scraper.errors import NoTranscriptError


def test_effective_timeout_unchanged_without_debug() -> None:
    assert _effective_timeout(1000, debug=False) == 1000


def test_effective_timeout_multiplied_with_debug() -> None:
    assert _effective_timeout(1000, debug=True) == 1000 * DEBUG_TIMEOUT_MULTIPLIER


def test_parse_transcript_aria_label_basic() -> None:
    cue = _parse_transcript_aria_label("Jane Doe, 0 minutes 0 seconds, Good morning everyone.")
    assert cue.speaker == "Jane Doe"
    assert cue.start_seconds == 0.0
    assert cue.text == "Good morning everyone."


def test_parse_transcript_aria_label_minutes_and_seconds() -> None:
    cue = _parse_transcript_aria_label("John Smith, 2 minutes 5 seconds, Hello there.")
    assert cue.start_seconds == 125.0


def test_parse_transcript_aria_label_text_containing_commas() -> None:
    label = (
        "Jane Doe, 0 minutes 20 seconds, "
        "Thanks, Alex, for including Sam and Taylor."
    )
    cue = _parse_transcript_aria_label(label)
    assert cue.speaker == "Jane Doe"
    assert cue.text == "Thanks, Alex, for including Sam and Taylor."


def test_parse_transcript_aria_label_team_room_speaker_name() -> None:
    cue = _parse_transcript_aria_label("HQ-01-A Conference Room 3, 0 minutes 2 seconds, Thank you.")
    assert cue.speaker == "HQ-01-A Conference Room 3"
    assert cue.text == "Thank you."


def test_parse_transcript_aria_label_raises_on_unparseable_label() -> None:
    with pytest.raises(NoTranscriptError):
        _parse_transcript_aria_label("this does not match the expected format")


def test_network_capture_meeting_start_utc_none_when_nothing_captured() -> None:
    capture = NetworkCapture()
    assert capture.meeting_start_utc() is None


def test_network_capture_meeting_start_utc_parses_file_start_time() -> None:
    capture = NetworkCapture()
    capture.play_info = {"fileStartTime": 1783456653000}
    start = capture.meeting_start_utc()
    assert start is not None
    assert start.isoformat() == "2026-07-07T20:37:33+00:00"


def test_network_capture_meeting_start_utc_none_when_field_missing() -> None:
    capture = NetworkCapture()
    capture.play_info = {"topic": "Some meeting"}
    assert capture.meeting_start_utc() is None
