"""Playwright automation: passcode auth, transcript capture, DOM fallback.

Zoom's recording-viewer page structure and network API are undocumented and
not guaranteed stable. The selectors and payload-detection heuristics below
are best-effort starting points, verified/corrected by running with
``--debug`` (headed browser) and ``--inspect`` (raw DOM/network/screenshot
dumps) against a real recording.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from datetime import datetime, timezone

from playwright.sync_api import Page, Route, TimeoutError as PlaywrightTimeoutError

from zoom_transcript_scraper.errors import (
    NoTranscriptError,
    TranscriptTimeoutError,
    WrongPasswordError,
)
from zoom_transcript_scraper.models import CaptureResult, TranscriptCue

PASSWORD_INPUT_SELECTOR = "input#passcode, input[type='password']"
PASSWORD_SUBMIT_SELECTOR = "button#passcode_btn"
WRONG_PASSWORD_TEXT_SELECTOR = "text=/incorrect passcode/i"
TRANSCRIPT_TAB_SELECTOR = "text=/Audio Transcript/i"
TRANSCRIPT_PANEL_SELECTOR = "[class*='transcript-list'], [class*='transcript-content']"
TRANSCRIPT_ENTRY_SELECTOR = "[class*='transcript-list-item']"
NO_TRANSCRIPT_TEXT_SELECTOR = "text=/no transcript/i"
VIDEO_DURATION_SELECTOR = "video"
PLAY_INFO_URL_PATTERN = "**/nws/recording/1.0/play/info/**"
"""Zoom's own API for recording metadata (title, true UTC start time via
``fileStartTime`` in epoch milliseconds, video URLs). Discovered via --inspect
against a real recording — response.body() on the ordinary "response" event
unreliably throws "No resource with given identifier found" for this
short-lived JSON response, so it must be captured via page.route() instead,
which reads the body as part of fulfilling the request."""

DEFAULT_NAV_TIMEOUT_MS = 30_000
DEFAULT_TRANSCRIPT_TIMEOUT_MS = 20_000
DEBUG_TIMEOUT_MULTIPLIER = 10
"""Multiplier applied to all wait timeouts under --debug, since a human may
be interacting with the visible browser mid-run."""


def _effective_timeout(base_ms: int, debug: bool) -> int:
    return base_ms * DEBUG_TIMEOUT_MULTIPLIER if debug else base_ms


class NetworkCapture:
    """Captures Zoom's play/info API response for true UTC start time.

    Zoom does not deliver transcript text over the network in any form this
    tool has observed — the "Audio Transcript" panel is rendered client-side
    from data already embedded in the Vue app's state, with no separate
    fetch of transcript content. So this class's job is narrower than
    originally planned: it captures recording *metadata* (title, true UTC
    start time) via play/info, while transcript cues always come from
    ``_scrape_dom_cues``. The DOM-scrape path is the normal path, not a
    fallback of last resort.
    """

    def __init__(self) -> None:
        self.play_info: dict | None = None

    def handle_route(self, route: Route) -> None:
        """Fulfill the request normally, capturing play/info's body along the way."""
        response = route.fetch()
        if self.play_info is None:
            try:
                payload = json.loads(response.body())
            except (ValueError, UnicodeDecodeError):
                payload = None
            if isinstance(payload, dict) and "result" in payload:
                self.play_info = payload["result"]
        route.fulfill(response=response)

    def attach(self, page: Page) -> None:
        """Wire this capture's route handler into the page."""
        page.route(PLAY_INFO_URL_PATTERN, self.handle_route)

    def meeting_start_utc(self) -> datetime | None:
        """Extract the true UTC meeting start time from a captured play/info payload."""
        if not self.play_info:
            return None
        file_start_time_ms = self.play_info.get("fileStartTime")
        if file_start_time_ms is None:
            return None
        return datetime.fromtimestamp(file_start_time_ms / 1000, tz=timezone.utc)


MAX_PASSCODE_SUBMIT_ATTEMPTS = 3
"""The passcode form's Vue-managed button can silently no-op on the first
click right after fill(), so submission is retried a few times before
concluding the passcode itself was rejected."""


def _submit_passcode(page: Page, password: str, timeout_ms: int) -> None:
    try:
        page.wait_for_selector(PASSWORD_INPUT_SELECTOR, timeout=timeout_ms)
    except PlaywrightTimeoutError:
        return  # No passcode gate present; recording may be unprotected.
    page.fill(PASSWORD_INPUT_SELECTOR, password)

    for _ in range(MAX_PASSCODE_SUBMIT_ATTEMPTS):
        page.click(PASSWORD_SUBMIT_SELECTOR)
        try:
            page.wait_for_selector(WRONG_PASSWORD_TEXT_SELECTOR, timeout=2_000)
        except PlaywrightTimeoutError:
            pass  # No error message (yet) — check whether the form actually left.
        else:
            raise WrongPasswordError("Zoom rejected the provided recording passcode.")
        if page.locator(PASSWORD_INPUT_SELECTOR).count() == 0:
            return  # Passcode field is gone; submission succeeded.
    raise WrongPasswordError(
        "Zoom rejected the provided recording passcode "
        f"after {MAX_PASSCODE_SUBMIT_ATTEMPTS} submit attempts."
    )


def _wait_for_transcript_panel(page: Page, timeout_ms: int) -> None:
    try:
        page.click(TRANSCRIPT_TAB_SELECTOR, timeout=timeout_ms)
    except PlaywrightTimeoutError:
        pass  # Panel may already be the active tab.
    try:
        page.wait_for_selector(TRANSCRIPT_PANEL_SELECTOR, timeout=timeout_ms)
    except PlaywrightTimeoutError as exc:
        if page.locator(NO_TRANSCRIPT_TEXT_SELECTOR).count() > 0:
            raise NoTranscriptError(
                "This recording has no transcript available."
            ) from exc
        raise TranscriptTimeoutError(
            "Timed out waiting for the transcript panel to render."
        ) from exc


def _scroll_transcript_panel(page: Page) -> None:
    panel = page.locator(TRANSCRIPT_PANEL_SELECTOR).first
    previous_count = -1
    for _ in range(50):
        current_count = page.locator(TRANSCRIPT_ENTRY_SELECTOR).count()
        if current_count == previous_count:
            break
        previous_count = current_count
        panel.evaluate("el => el.scrollTo(0, el.scrollHeight)")
        page.wait_for_timeout(200)


ARIA_LABEL_PATTERN = re.compile(
    r"^(?P<speaker>.*?), (?P<minutes>\d+) minutes? (?P<seconds>\d+) seconds?, (?P<text>.*)$",
    re.DOTALL,
)
"""Matches each transcript <li>'s aria-label, e.g.
"Jane Doe, 0 minutes 3 seconds, Yeah, so in the interest of time...".
Consecutive same-speaker entries omit the visible name/avatar block entirely,
so the aria-label (always present) is the only reliable source for speaker
name, timestamp, and text together.
"""


def _parse_transcript_aria_label(aria_label: str) -> TranscriptCue:
    match = ARIA_LABEL_PATTERN.match(aria_label)
    if not match:
        raise NoTranscriptError(
            f"Could not parse transcript entry aria-label: {aria_label!r}"
        )
    start_seconds = int(match["minutes"]) * 60 + int(match["seconds"])
    return TranscriptCue(
        speaker=match["speaker"],
        text=match["text"],
        start_seconds=float(start_seconds),
    )


def _scrape_dom_cues(page: Page) -> list[TranscriptCue]:
    entries = page.locator(TRANSCRIPT_ENTRY_SELECTOR)
    cues: list[TranscriptCue] = []
    for index in range(entries.count()):
        aria_label = entries.nth(index).get_attribute("aria-label") or ""
        cues.append(_parse_transcript_aria_label(aria_label))
    return cues


def _read_video_duration_seconds(page: Page) -> float:
    duration = page.eval_on_selector(VIDEO_DURATION_SELECTOR, "el => el.duration")
    if duration is None or math.isnan(duration):
        raise TranscriptTimeoutError("Could not determine recording duration.")
    return float(duration)


def _noop_progress(_message: str) -> None:
    return


def capture_transcript(
    page: Page,
    url: str,
    password: str,
    debug: bool = False,
    on_progress: Callable[[str], None] = _noop_progress,
) -> CaptureResult:
    """Drive the full capture flow against an already-launched Playwright page.

    ``on_progress`` is called with a short human-readable message at each
    major phase; the default is a no-op so capture.py stays decoupled from
    how (or whether) a caller surfaces progress to the user.
    """
    nav_timeout = _effective_timeout(DEFAULT_NAV_TIMEOUT_MS, debug)
    transcript_timeout = _effective_timeout(DEFAULT_TRANSCRIPT_TIMEOUT_MS, debug)

    network_capture = NetworkCapture()
    network_capture.attach(page)

    on_progress("Opening recording page...")
    page.goto(url, timeout=nav_timeout)

    on_progress("Submitting passcode...")
    _submit_passcode(page, password, timeout_ms=nav_timeout)

    on_progress("Waiting for transcript panel to load...")
    _wait_for_transcript_panel(page, timeout_ms=transcript_timeout)

    on_progress("Scrolling transcript panel to load all entries...")
    _scroll_transcript_panel(page)

    cues = _scrape_dom_cues(page)
    if not cues:
        raise NoTranscriptError("Transcript panel rendered but contained no entries.")
    on_progress(f"Captured {len(cues)} transcript entries.")

    duration_seconds = _read_video_duration_seconds(page)
    meeting_start_utc = network_capture.meeting_start_utc()
    if meeting_start_utc is None:
        # play/info wasn't captured (e.g. cached navigation); never fall back
        # to parsing the visible local-time label, which has no timezone.
        raise TranscriptTimeoutError(
            "Could not determine the recording's true UTC start time."
        )
    return CaptureResult(
        cues=cues,
        meeting_start_utc=meeting_start_utc,
        duration_seconds=duration_seconds,
        source="dom",
    )
