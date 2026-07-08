"""Typed exceptions for distinct, user-facing failure conditions."""


class ZoomTranscriptScraperError(Exception):
    """Base class for all errors raised by this tool."""


class WrongPasswordError(ZoomTranscriptScraperError):
    """The recording passcode was rejected by Zoom."""


class TranscriptTimeoutError(ZoomTranscriptScraperError):
    """The transcript panel never finished rendering within the wait window."""


class NoTranscriptError(ZoomTranscriptScraperError):
    """The recording has no transcript available (disabled or not yet processed)."""
