"""Unit tests for WebVTT construction and Zoom-convention filename generation."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from zoom_transcript_scraper.models import CaptureResult, TranscriptCue
from zoom_transcript_scraper.vtt import (
    build_output_filename,
    build_vtt,
    render_capture_result,
    synthesize_cue_end_times,
)


def test_synthesize_cue_end_times_uses_next_cue_start() -> None:
    cues = [
        TranscriptCue(speaker="A", text="hi", start_seconds=0.0),
        TranscriptCue(speaker="B", text="hello", start_seconds=5.0),
    ]
    result = synthesize_cue_end_times(cues, duration_seconds=20.0)
    assert result[0].end_seconds == 5.0
    assert result[1].end_seconds == 20.0


def test_synthesize_cue_end_times_preserves_existing_end() -> None:
    cues = [TranscriptCue(speaker="A", text="hi", start_seconds=0.0, end_seconds=3.0)]
    result = synthesize_cue_end_times(cues, duration_seconds=20.0)
    assert result[0].end_seconds == 3.0


def test_build_vtt_formats_header_and_cues() -> None:
    cues = [
        TranscriptCue(
            speaker="Jane Doe",
            text="Welcome everyone, let's get started.",
            start_seconds=0.0,
            end_seconds=2.5,
        ),
    ]
    vtt = build_vtt(cues)
    assert vtt.startswith("WEBVTT\n\n")
    assert "00:00:00.000 --> 00:00:02.500" in vtt
    assert "Jane Doe: Welcome everyone, let's get started." in vtt


def test_build_vtt_raises_if_end_missing() -> None:
    cues = [TranscriptCue(speaker="A", text="hi", start_seconds=0.0)]
    with pytest.raises(ValueError):
        build_vtt(cues)


def test_build_vtt_omits_speaker_prefix_when_empty() -> None:
    cues = [TranscriptCue(speaker="", text="just text", start_seconds=0.0, end_seconds=1.0)]
    vtt = build_vtt(cues)
    assert "just text" in vtt
    assert ": just text" not in vtt


@pytest.mark.parametrize(
    ("dt", "expected"),
    [
        (
            datetime(2026, 6, 29, 18, 4, 0, tzinfo=timezone.utc),
            "GMT20260629-180400_Recording.transcript.vtt",
        ),
        (
            datetime(2026, 7, 7, 1, 32, 0, tzinfo=timezone.utc),
            "GMT20260707-013200_Recording.transcript.vtt",
        ),
    ],
)
def test_build_output_filename_matches_zoom_convention(dt: datetime, expected: str) -> None:
    assert build_output_filename(dt) == expected


def test_render_capture_result_end_to_end() -> None:
    result = CaptureResult(
        cues=[
            TranscriptCue(speaker="A", text="hi", start_seconds=0.0),
            TranscriptCue(speaker="B", text="hello", start_seconds=2.0),
        ],
        meeting_start_utc=datetime(2026, 6, 29, 18, 4, 0, tzinfo=timezone.utc),
        duration_seconds=10.0,
        source="dom",
    )
    filename, content = render_capture_result(result)
    assert filename == "GMT20260629-180400_Recording.transcript.vtt"
    assert "00:00:02.000 --> 00:00:10.000" in content
