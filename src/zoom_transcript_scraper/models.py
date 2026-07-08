"""Shared data structures for transcript capture and VTT construction."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class TranscriptCue:
    """A single transcript entry: a speaker's utterance over a time range.

    ``end_seconds`` is ``None`` for DOM-sourced cues until synthesized by
    ``vtt.synthesize_cue_end_times``, since the DOM only exposes each entry's
    start time.
    """

    speaker: str
    text: str
    start_seconds: float
    end_seconds: float | None = None


@dataclass(frozen=True)
class CaptureResult:
    """Everything captured from a Zoom recording share page in one run."""

    cues: list[TranscriptCue]
    meeting_start_utc: datetime
    duration_seconds: float
    source: str = field(default="network")
    """Either ``"network"`` (structured payload captured) or ``"dom"`` (scraped fallback)."""
