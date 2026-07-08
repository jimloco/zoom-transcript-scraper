"""Unit tests for CLI argument parsing."""

from __future__ import annotations

import pytest

from zoom_transcript_scraper.cli import _parse_args


def test_parse_args_requires_url_and_password() -> None:
    with pytest.raises(SystemExit):
        _parse_args([])


def test_parse_args_defaults() -> None:
    args = _parse_args(["--url", "https://zoom.us/rec/x", "--password", "secret"])
    assert args.url == "https://zoom.us/rec/x"
    assert args.password == "secret"
    assert args.output_dir == "."
    assert args.debug is False
    assert args.inspect is False


def test_parse_args_flags() -> None:
    args = _parse_args(
        [
            "--url",
            "https://zoom.us/rec/x",
            "--password",
            "secret",
            "--output-dir",
            "/tmp/out",
            "--debug",
            "--inspect",
        ]
    )
    assert args.output_dir == "/tmp/out"
    assert args.debug is True
    assert args.inspect is True
