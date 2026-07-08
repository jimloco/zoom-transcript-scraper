"""WebVTT cue construction and Zoom-convention output naming."""

from __future__ import annotations

from datetime import datetime, timezone

from zoom_transcript_scraper.models import CaptureResult, TranscriptCue


def synthesize_cue_end_times(
    cues: list[TranscriptCue], duration_seconds: float
) -> list[TranscriptCue]:
    """Fill in ``end_seconds`` for DOM-sourced cues.

    Each cue ends when the next one starts; the last cue ends at the
    recording's total duration.
    """
    synthesized = []
    for index, cue in enumerate(cues):
        if cue.end_seconds is not None:
            synthesized.append(cue)
            continue
        end = cues[index + 1].start_seconds if index + 1 < len(cues) else duration_seconds
        synthesized.append(
            TranscriptCue(
                speaker=cue.speaker,
                text=cue.text,
                start_seconds=cue.start_seconds,
                end_seconds=end,
            )
        )
    return synthesized


def _format_timestamp(seconds: float) -> str:
    """Format seconds as a WebVTT timestamp: HH:MM:SS.mmm."""
    if seconds < 0:
        raise ValueError(f"timestamp cannot be negative: {seconds}")
    total_ms = round(seconds * 1000)
    hours, remainder_ms = divmod(total_ms, 3_600_000)
    minutes, remainder_ms = divmod(remainder_ms, 60_000)
    secs, millis = divmod(remainder_ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def build_vtt(cues: list[TranscriptCue]) -> str:
    """Render cues as a standards-compliant WebVTT document."""
    lines = ["WEBVTT", ""]
    for cue in cues:
        if cue.end_seconds is None:
            raise ValueError(f"cue missing end_seconds: {cue!r}")
        start = _format_timestamp(cue.start_seconds)
        end = _format_timestamp(cue.end_seconds)
        lines.append(f"{start} --> {end}")
        lines.append(f"{cue.speaker}: {cue.text}" if cue.speaker else cue.text)
        lines.append("")
    return "\n".join(lines)


def build_output_filename(meeting_start_utc: datetime) -> str:
    """Zoom's own export naming convention: GMT{YYYYMMDD}-{HHMMSS}_Recording.transcript.vtt."""
    utc_time = meeting_start_utc.astimezone(timezone.utc)
    stamp = utc_time.strftime("%Y%m%d-%H%M%S")
    return f"GMT{stamp}_Recording.transcript.vtt"


def render_capture_result(result: CaptureResult) -> tuple[str, str]:
    """Return (filename, vtt_content) for a completed capture."""
    cues = synthesize_cue_end_times(result.cues, result.duration_seconds)
    return build_output_filename(result.meeting_start_utc), build_vtt(cues)
