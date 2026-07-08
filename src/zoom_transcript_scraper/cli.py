"""CLI entry point: argument parsing and capture -> vtt -> file-write orchestration."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from zoom_transcript_scraper.capture import capture_transcript
from zoom_transcript_scraper.errors import ZoomTranscriptScraperError
from zoom_transcript_scraper.inspect import InspectionRecorder
from zoom_transcript_scraper.vtt import render_capture_result


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="zoom-transcript-scraper",
        description=(
            "Reconstruct a WebVTT transcript from a password-protected Zoom "
            "cloud recording's browser-rendered transcript panel."
        ),
    )
    parser.add_argument("--url", required=True, help="Zoom recording share URL")
    parser.add_argument("--password", required=True, help="Recording passcode")
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Directory to write the .vtt file (and --inspect artifacts) into",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Run with a visible (non-headless) browser for manual inspection",
    )
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="Dump DOM/network/console/screenshot diagnostics alongside the output",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    args = _parse_args(argv)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    recorder = InspectionRecorder() if args.inspect else None

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=not args.debug)
            try:
                page = browser.new_page()
                if recorder is not None:
                    recorder.attach(page)
                try:
                    result = capture_transcript(
                        page,
                        args.url,
                        args.password,
                        debug=args.debug,
                        on_progress=lambda message: print(message, file=sys.stderr),
                    )
                finally:
                    if recorder is not None:
                        safe_args = {
                            key: value for key, value in vars(args).items() if key != "password"
                        }
                        recorder.dump(page, output_dir, metadata={"args": safe_args})
            finally:
                browser.close()
    except ZoomTranscriptScraperError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    filename, vtt_content = render_capture_result(result)
    output_path = output_dir / filename
    output_path.write_text(vtt_content, encoding="utf-8")
    print(f"wrote {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
