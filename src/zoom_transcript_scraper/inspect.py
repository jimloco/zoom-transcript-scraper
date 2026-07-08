"""--inspect artifact dumping: DOM, network, console, screenshot, metadata."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.sync_api import ConsoleMessage, Page, Response

_PASSWORD_QUERY_PATTERN = re.compile(r"([?&]pwd=)[^&]+", re.IGNORECASE)


def _redact_passcode(url: str) -> str:
    """Strip any passcode value that may appear in a captured request URL."""
    return _PASSWORD_QUERY_PATTERN.sub(r"\1[REDACTED]", url)


class InspectionRecorder:
    """Attaches to a Playwright page and buffers diagnostic artifacts.

    Network response bodies are redacted for the passcode query parameter
    before being buffered, since --inspect artifacts carry the same
    confidentiality sensitivity as the transcript output itself.
    """

    def __init__(self) -> None:
        self.network_entries: list[dict[str, Any]] = []
        self.console_lines: list[str] = []

    def handle_response(self, response: Response) -> None:
        """Buffer a redacted (URL) copy of every response for later dumping."""
        try:
            body_text = response.body().decode("utf-8", errors="replace")
        except Exception:  # pylint: disable=broad-exception-caught
            body_text = ""
        self.network_entries.append(
            {
                "url": _redact_passcode(response.url),
                "status": response.status,
                "body": body_text,
            }
        )

    def handle_console(self, message: ConsoleMessage) -> None:
        """Buffer a browser console/JS message for later dumping."""
        self.console_lines.append(f"[{message.type}] {message.text}")

    def attach(self, page: Page) -> None:
        """Wire this recorder's handlers into the given page's event streams."""
        page.on("response", self.handle_response)
        page.on("console", self.handle_console)

    def dump(self, page: Page, output_dir: Path, metadata: dict[str, Any]) -> Path:
        """Write all buffered + point-in-time artifacts to a timestamped directory."""
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        inspect_dir = output_dir / f"inspect_{stamp}"
        network_dir = inspect_dir / "network"
        network_dir.mkdir(parents=True, exist_ok=True)

        (inspect_dir / "dom.html").write_text(page.content(), encoding="utf-8")
        (inspect_dir / "console.log").write_text(
            "\n".join(self.console_lines), encoding="utf-8"
        )
        (inspect_dir / "metadata.json").write_text(
            json.dumps(metadata, indent=2, default=str), encoding="utf-8"
        )
        page.screenshot(path=str(inspect_dir / "screenshot.png"), full_page=True)

        for index, entry in enumerate(self.network_entries):
            (network_dir / f"{index:03d}.json").write_text(
                json.dumps(entry, indent=2), encoding="utf-8"
            )

        return inspect_dir
