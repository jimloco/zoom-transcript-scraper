# Implementation Specification: Zoom Transcript Scraper MVP

**Generation Date:** July 2026 | **Based on Charter:** July 2026 | **Requirements:** July 2026 | **Functional Spec:** July 2026

## Overview

This MVP is a small Python package (`zoom_transcript_scraper`) exposing a CLI entry point that uses Playwright to automate a headless Chromium browser against a password-protected Zoom cloud recording share page, captures transcript content (network data preferred, DOM scraping as fallback), and writes a standards-compliant WebVTT file named per Zoom's own export convention. There is no backend service, no database, and no persistent server component — the entire "architecture" is one CLI invocation per recording, run locally.

**Package over single file (stakeholder decision):** the project is structured as an installable Poetry package rather than one flat script, specifically to keep future extension (batch mode, alternate output formats, SSO auth) cheap — new capabilities become new modules rather than requiring a restructure. This doesn't change the v1 scope (still single-recording, passcode-only, no batch mode) — it only changes the code's internal shape.

**High-Level Implementation Planning (040) — Skipped:** This project is a single-repository, single-developer, single-technology-stack (Python + Playwright) utility with no multiple teams, no independent deployment units, no multiple external system integrations, and no need for component decomposition. Per workflow 040's own "Simple Application Indicators" / complexity assessment, it does not meet the 3+ "Enterprise" indicators needed to warrant component architecture documentation, so `docs/high-level-implementation.md` was not created and this document proceeds directly from the functional specification.

**Technology Choice:** Playwright (the standard, actively maintained Python browser-automation library) was chosen over alternatives (Selenium, raw CDP) for its built-in network-interception API, auto-waiting, and first-class Python support, which map directly to this project's core requirement (network-response capture during page load).

## Key Requirements

1. **MVP Features & User Stories**
   - CLI accepts `--url`, `--password`, optional `--output-dir` (requirements.md Core Stories 1-6)
   - Passcode-only Playwright authentication against the Zoom recording share page
   - Network-response interception for high-fidelity transcript/metadata capture (preferred path)
   - DOM-scraping fallback with panel-scroll forcing and cue end-time synthesis
   - WebVTT file construction and Zoom-convention output naming using true UTC start time
   - Distinct error handling for wrong password, transcript-panel timeout, no-transcript-available
   - `--debug` flag: launch Playwright with `headless=False` so the browser is visible for manual inspection of Zoom's page behavior (stakeholder addition — essential since Zoom's page structure/API is undocumented and reverse-engineered by observation)
   - `--inspect` flag: dump raw artifacts for debugging — full DOM HTML snapshot, captured network responses (raw JSON/bodies), console/JS logs, and a full-page screenshot, written to a timestamped subdirectory under `--output-dir` (stakeholder addition)

2. **Technical Architecture Requirements**
   - **Application type**: Standalone command-line script (no frontend, no backend service, no database)
   - **Technology stack**: Python 3.12, Playwright (Python bindings) with headless Chromium
   - **Performance/scalability**: N/A — single interactive run per invocation, processing one recording; no concurrency or scale requirements

## Dependency Management & Tooling

Originally decided by project stakeholder ahead of any framework guidance; the framework's `ai-native-development` repo has since gained a matching standard (`workflow/actions/python-project-setup-workflow.md`, added as a direct result of this project's setup experience) that this project now follows and helped establish:

- **Dependency management: Poetry** — `pyproject.toml` declares the `playwright` dependency and dev-only tooling (`pytest`, `tox`, `pylint`); `poetry.lock` pins exact versions for reproducible installs. `poetry install` sets up the virtual environment.
- **Testing: tox** — `tox.ini` defines a test environment that runs the test suite (`pytest`) under the Poetry-managed environment, so `tox` is the single command to run CI-equivalent checks locally.
- **Linting quality bar: pylint 10/10** — `pylint` against the `zoom_transcript_scraper` package must score a perfect 10.00/10 before work is considered done; add a `.pylintrc` if any disables are genuinely warranted (document the reason inline), rather than silently lowering the bar.
- **One-time setup steps**: `poetry install`, then `poetry run playwright install chromium` (the Chromium browser binary is not a Python package and must be fetched separately).
- **Isolation verification (mandatory, not optional)**: after `poetry install`, confirm `poetry env info --path` points at a real isolated venv (not a shared system/Homebrew Python) and that `poetry run python -c "import sys; print(sys.prefix != sys.base_prefix)"` prints `True`. This project hit — and fixed — a real Poetry bug where the CLI was installed via plain `pip` into the same interpreter it then selected as a project's "virtualenv," silently skipping isolation. The fix (reinstall Poetry via `pipx`) and the verification check are now documented in the framework's `python-project-setup-workflow.md` for future projects.

## Debugging & Inspection Flags

Added because Zoom's recording-viewer page structure and network API are undocumented — these flags are the primary tool for reverse-engineering and diagnosing breakage, not just niceties.

- **`--debug`**: launches Playwright with `headless=False` (a real, visible browser window) instead of headless Chromium. All other behavior (passcode submission, capture logic) is unchanged — this is purely for watching the automation run and manually poking at the page (devtools, console) mid-run. Implies the script should also disable/extend any short timeouts while `--debug` is active, since a human may be interacting with the browser.
- **`--inspect`**: on capture, additionally dumps raw diagnostic artifacts to `<output-dir>/inspect_<UTC-timestamp>/`:
  - `dom.html` — full page HTML snapshot (`page.content()`) at the point the transcript panel is detected (or at failure/timeout, whichever comes first)
  - `network/` — one file per intercepted response relevant to the player/transcript (raw response body + URL + status), so payload shapes can be diffed across Zoom UI changes
  - `console.log` — captured browser console/JS messages (`page.on("console")`) for the session
  - `screenshot.png` — full-page screenshot at the same point as the DOM snapshot
  - `metadata.json` — whatever structured metadata the script did manage to extract (UTC start time, duration, etc.) even if the overall run ultimately fails, to aid diagnosis
  - `--inspect` works independently of `--debug` (headless or headed) and independently of success/failure — artifacts should still be written if the run errors out, since that's exactly when they're most useful.
- Both flags default to off/false and are irrelevant to the tool's normal (non-debugging) use.

3. **Security & Compliance Requirements**
   - **Authentication**: Passcode-only, submitted directly into Zoom's own password form; no credential storage
   - **Data protection**: Transcript output (potentially confidential meeting content) stays local; passcode never logged or persisted
   - **Compliance**: No regulatory framework applies; tool only accesses recordings the user is already authorized to view (no bypass/brute-force of authentication)

## Code Reuse Opportunities

### Existing Components (Fully Reusable)
This is a brand-new, greenfield single-script project with no pre-existing codebase to reuse from.

| Component | Location | Reuse Strategy |
|-----------|----------|----------------|
| N/A | N/A | No existing project code exists to reuse |

### Integration Points (Extend Existing)
| Component | Location | Integration Strategy |
|-----------|----------|---------------------|
| Playwright Python package | PyPI (`playwright`) | Use directly for browser automation, network interception, and DOM querying — this is the core third-party dependency, not custom-built |

### Code Reuse Benefits
- ✅ **Playwright's built-in network interception** — avoids writing custom HTTP/proxy interception logic
- ✅ **Playwright's auto-waiting** — avoids writing custom polling/retry logic for element visibility
- ✅ **Python standard library (`argparse`, `datetime`, `pathlib`)** — avoids adding dependencies for CLI parsing or file/path handling

### New Components Required
- ❌ **WebVTT construction logic** — no existing library reuse; Zoom's exact cue formatting and the network/DOM dual-path logic are project-specific enough that a small custom formatter is simpler and more maintainable than pulling in a general-purpose captions library for this single use case
- ❌ **Zoom-specific network payload/DOM selectors** — inherently custom, since they target Zoom's specific page structure and API shapes

## Security Considerations

### Security Requirements
| Area | Requirement | Implementation Notes |
|------|-------------|---------------------|
| **Authentication** | Recording passcode submitted via CLI arg | No account/SSO login; passcode used only in-memory for form submission |
| **Authorization** | Only accesses the single URL/passcode pair the user provides | No enumeration, guessing, or brute-forcing of passcodes/URLs |
| **Data Protection** | Transcript content may be confidential business discussion | Output written only to local disk (`--output-dir`, default cwd); nothing transmitted over the network beyond the normal Zoom page load itself |

### Security Validation
- ✅ **Input Validation** - `--url` and `--password` validated as non-empty required CLI arguments before browser launch
- ✅ **Access Controls** - N/A (no multi-user access control; single local user, single local file output)
- ✅ **Data Handling** - Passcode never written to logs, error messages, or disk; transcript output stays local
- ✅ **Security Testing** - Manual verification that error paths (wrong password, timeout) never echo the passcode value

### Security Risks
- ⚠️ **Confidential meeting content in output file** - Mitigation: output stays local by design (no upload path exists in this tool); normal file-handling hygiene is the user's responsibility, consistent with charter's compliance note
- ⚠️ **Passcode exposure via process listing/shell history** - Mitigation: documented as a known limitation of CLI-argument-based secrets; acceptable for this personal-use v1 tool since the user is the sole operator on their own machine (out of scope: prompting for password interactively or via env var, a possible Phase 2 hardening item)
- ⚠️ **`--inspect` artifact leakage** - The DOM snapshot, network response bodies, and screenshot captured by `--inspect` will likely contain confidential transcript/meeting content (same sensitivity as the primary output) and could incidentally capture the passcode if it appears in a request URL/body Zoom's client makes. Mitigation: `inspect.py` must redact/omit the passcode value from any captured network request data before writing it to disk; treat the entire `inspect_<timestamp>/` directory with the same "local-only, user's responsibility" handling as the `.vtt` output — it is a debugging aid, not something to share or commit

## Database Changes

None. This tool has no database or persistent state beyond the output `.vtt` file(s) it writes to disk.

## API Endpoints

None. This is a CLI script with no exposed API surface; the only "network endpoint" involved is Zoom's own recording page, which the script consumes as a client (via Playwright), not one it serves.

## Master Subspec Components — Not Applicable

Per workflow 050's guidance, the following subspec documents are created only when applicable to the project:
- `docs/data.md` — **Not created**: no backend/database involved
- `docs/authentication.md` — **Not created**: no session-based or account authentication; passcode submission is fully described above and in functional-spec.md, with no additional auth architecture to document
- `docs/client-endpoints.md` — **Not created**: no frontend consuming APIs
- `docs/server-endpoints.md` — **Not created**: no backend API development
- `docs/security.md` — **Not created**: security requirements are simple enough (passcode-only, local-only output, no compliance framework) to be fully covered inline above; no complex threat model or compliance program is needed

## Implementation Files

### Package Layout

```
zoom_transcript_scraper/
├── pyproject.toml
├── poetry.lock
├── tox.ini
├── .pylintrc                  # only if disables are genuinely warranted
├── src/
│   └── zoom_transcript_scraper/
│       ├── __init__.py
│       ├── cli.py              # argparse + orchestration, package entry point
│       ├── capture.py          # Playwright automation, network interception, DOM fallback
│       ├── vtt.py              # cue construction, Zoom-convention filename logic
│       ├── models.py           # typed data structures (TranscriptCue, CaptureResult, etc.)
│       ├── errors.py           # typed exceptions (WrongPasswordError, TranscriptTimeoutError, NoTranscriptError)
│       └── inspect.py          # --inspect artifact dumping (DOM, network, console, screenshot, metadata)
└── tests/
    ├── test_capture.py
    ├── test_vtt.py
    ├── test_cli.py
    └── test_inspect.py
```

`pyproject.toml` defines a console-script entry point (e.g. `zoom-transcript-scraper = "zoom_transcript_scraper.cli:main"`) so the tool can be run as `poetry run zoom-transcript-scraper --url ... --password ...` in addition to `python -m zoom_transcript_scraper`.

### Files

| File | Purpose | Action |
|------|---------|--------|
| `src/zoom_transcript_scraper/cli.py` | Argument parsing (`--url`, `--password`, `--output-dir`) and orchestration of capture → vtt → file write | Add |
| `src/zoom_transcript_scraper/capture.py` | Playwright browser launch, passcode submission, panel-render wait, network-response interception, DOM-scraping fallback | Add |
| `src/zoom_transcript_scraper/vtt.py` | WebVTT cue construction (real or synthesized), Zoom-convention filename generation from UTC start time | Add |
| `src/zoom_transcript_scraper/models.py` | Dataclasses: `TranscriptCue`, `CaptureResult`, etc., shared across `capture.py` and `vtt.py` | Add |
| `src/zoom_transcript_scraper/errors.py` | Typed exceptions for the three distinct error conditions | Add |
| `src/zoom_transcript_scraper/inspect.py` | `--inspect` artifact dumping: DOM snapshot, network response bodies, console log, screenshot, metadata JSON | Add |
| `pyproject.toml` | Poetry project + dependency manifest (`playwright` runtime dep; `pytest`, `tox`, `pylint` dev deps); console-script entry point | Add |
| `poetry.lock` | Poetry-generated lockfile pinning exact resolved versions | Add (generated) |
| `tox.ini` | Test environment definition running `pytest` under the Poetry-managed venv | Add |
| `.pylintrc` | Pylint configuration (only if any rule disables are needed to reach a justified 10/10) | Add (if needed) |
| `tests/test_capture.py` | Unit tests for capture logic (network-path detection, DOM fallback, error conditions) | Add |
| `tests/test_vtt.py` | Unit tests for VTT construction and filename generation | Add |
| `tests/test_cli.py` | Unit tests for CLI argument parsing and orchestration | Add |
| `tests/test_inspect.py` | Unit tests for `--inspect` artifact dumping | Add |

## Migration Task Checklist
- Not applicable — no database or schema exists for this project.

## Task Checklist

### Workstream: Foundation
- [ ] Initialize Poetry project (`pyproject.toml`), Python 3.12, `src/` layout
- [ ] Scaffold `src/zoom_transcript_scraper/` package (`__init__.py`, `cli.py`, `capture.py`, `vtt.py`, `models.py`, `errors.py`, `inspect.py`)
- [ ] Add `playwright` as a runtime dependency; `pytest`, `tox`, `pylint` as dev dependencies
- [ ] Define console-script entry point (`zoom-transcript-scraper`) in `pyproject.toml`
- [ ] Generate `poetry.lock` via `poetry install`
- [ ] Add `tox.ini` wiring `pytest` into the Poetry-managed environment
- [ ] Document `poetry install` + `poetry run playwright install chromium` as required one-time setup steps

### Workstream: Core Package Logic
- [ ] `models.py`: define `TranscriptCue`, `CaptureResult` dataclasses
- [ ] `errors.py`: define `WrongPasswordError`, `TranscriptTimeoutError`, `NoTranscriptError`
- [ ] `capture.py`: Playwright browser launch (headless by default, `headless=False` when `--debug` is set) and navigation to the recording URL
- [ ] `capture.py`: passcode form detection and submission
- [ ] `capture.py`: wait for video player + "Audio Transcript" panel rendering
- [ ] `capture.py`: network response listener and structured-payload detection (cue data, true UTC start time)
- [ ] `capture.py`: DOM scraping fallback (panel scroll-forcing, per-entry speaker/timestamp/text extraction, total-duration read)
- [ ] `vtt.py`: cue end-time synthesis for DOM-sourced entries
- [ ] `vtt.py`: WebVTT file construction from either data source
- [ ] `vtt.py`: Zoom-convention filename generation from true UTC start time
- [ ] `cli.py`: argument parsing (`--url`, `--password`, `--output-dir`, `--debug`, `--inspect`) and orchestration (capture → vtt → file write to `--output-dir`, default cwd)
- [ ] `inspect.py`: DOM snapshot capture (`page.content()`) at panel-detection or failure point
- [ ] `inspect.py`: network response capture (URL, status, raw body) for player/transcript-relevant responses
- [ ] `inspect.py`: browser console/JS log capture (`page.on("console")`)
- [ ] `inspect.py`: full-page screenshot capture
- [ ] `inspect.py`: metadata JSON dump of whatever was successfully extracted, even on failure
- [ ] `inspect.py`: write all artifacts to `<output-dir>/inspect_<UTC-timestamp>/`, independent of `--debug` and independent of overall run success/failure

### Workstream: Error Handling
- [ ] Raise/catch `WrongPasswordError` distinctly in `cli.py`, mapped to a clear user-facing message
- [ ] Raise/catch `TranscriptTimeoutError` distinctly, mapped to a clear user-facing message
- [ ] Raise/catch `NoTranscriptError` distinctly, mapped to a clear user-facing message
- [ ] Ensure passcode value never appears in any log or error message across all modules

### Workstream: Testing & QA
- [ ] `tests/test_vtt.py`: WebVTT construction (real-cue path and synthesized-DOM path), filename generation from UTC timestamps
- [ ] `tests/test_capture.py`: network-path detection, DOM fallback, each of the three error conditions
- [ ] `tests/test_cli.py`: argument parsing and orchestration wiring
- [ ] `tox` passes (test suite green under the Poetry-managed environment)
- [ ] `pylint` scores 10.00/10 across the `zoom_transcript_scraper` package
- [ ] Manual end-to-end test against a real, authorized recording (network-data path)
- [ ] Manual end-to-end test forcing the DOM-scraping fallback path (if a recording without capturable network data can be found/simulated)
- [ ] Verify output `.vtt` file validates/parses correctly in a standard VTT-aware player or validator

## Agent Team Workstreams

Given this is a solo utility package (not a multi-team enterprise system), formal parallel agent-team decomposition is unnecessary overhead. The work is sequential by nature — the fallback DOM-scraping logic and error handling both depend on the core browser-automation flow being in place first. The package split (`capture.py`/`vtt.py`/`models.py`/`errors.py`) is a code-organization decision for future extensibility, not a signal to parallelize across agents/people.

### Workstream Overview
| Workstream | Domain | Can Start | Depends On | Produces |
|------------|--------|-----------|------------|---------|
| Foundation | Environment/dependencies/package scaffold | Immediately | — | Poetry project, package skeleton, `pyproject.toml`/`poetry.lock`, `tox.ini` |
| Core Package Logic | Browser automation, capture, VTT construction | After Foundation | Foundation | Working `zoom_transcript_scraper` happy-path via console script |
| Error Handling | Wrong password / timeout / no-transcript detection | After Core Package Logic's basic flow exists | Core Package Logic | Distinct, tested error paths |
| Testing & QA | Automated + manual end-to-end verification | After Core Package Logic + Error Handling | Both above | Verified working package against a real recording |

### Critical Path
Foundation → Core Package Logic (happy path with network-interception + DOM fallback) → Error Handling → Testing & QA

### Integration Checkpoints
- **Checkpoint 1**: Foundation complete — environment and dependency versions confirmed before writing automation code
- **Checkpoint 2**: Core happy-path script produces a valid `.vtt` against a real test recording before error-handling work begins
- **Checkpoint 3**: All three error conditions verified distinct before considering the MVP complete

---

> **Instructions for AI Assistant:**
> - This specification treats the entire MVP as the initial "feature" to be implemented.
> - No code has been written yet — this document is planning only, per project instructions; implementation is a separate follow-on step.
> - Package scope: `cli.py` / `capture.py` / `vtt.py` / `models.py` / `errors.py` is the target layout (stakeholder decision, made to keep future extension cheap) — do not collapse back to a single file, but also resist expanding beyond this layout (e.g. no plugin system, no database, no web frontend) — none are needed for v1.
