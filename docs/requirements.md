# Project Requirements: Zoom Transcript Scraper

**Based on Project Charter:** July 2026 | **Requirements Date:** July 2026

## MVP Requirements

### Core User Stories

1. **As a meeting participant without host/export rights, I want to point the script at a Zoom recording share URL and passcode so that I get a WebVTT transcript file without manually copy-pasting from the browser panel**
   - Acceptance Criteria: Running `python zoom_transcript_scraper.py --url <url> --password <passcode>` produces a `.vtt` file in the current directory (or `--output-dir` if given) containing the full transcript with timing and speaker labels.
   - Business Justification: Directly addresses the charter's core problem — non-host transcript access.

2. **As a user, I want the script to prefer the recording's real backend transcript/timing data over scraped text so that the transcript is as accurate and complete as possible**
   - Acceptance Criteria: Script installs a Playwright network response listener before/while navigating; if a response contains structured cue data (speaker, start/end time, text) or the true UTC meeting start timestamp, that data is used to build the VTT file and/or the filename.
   - Business Justification: Charter objective 2 — high-fidelity path preferred over scraping.

3. **As a user, I want a reliable fallback when no structured transcript data is captured over the network so that I still get a usable transcript**
   - Acceptance Criteria: If no qualifying network payload is found by the time the page and transcript panel finish loading, the script scrolls the "Audio Transcript" panel to force lazy-loaded/virtualized entries to render, then extracts each visible entry's speaker name, mm:ss timestamp, and text from the DOM.
   - Business Justification: Ensures the tool works even if Zoom's page doesn't expose a convenient API payload for a given recording.

4. **As a user, I want cue end times synthesized sensibly when only DOM timestamps are available so that the VTT file is well-formed and useful**
   - Acceptance Criteria: For DOM-scraped entries, each cue's start = its shown mm:ss; end = the next entry's start time, or the total video duration (read from the page's duration display, e.g. "00:29:03") for the last entry.
   - Business Justification: Produces valid, playable WebVTT even without precise backend timing.

5. **As a user, I want the output file named the way Zoom itself would name an exported transcript so that it's recognizable and consistent with files I already have**
   - Acceptance Criteria: Output filename is `GMT{YYYYMMDD}-{HHMMSS}_Recording.transcript.vtt`, where the date/time comes from the true UTC meeting start time captured from network/API metadata — never parsed from the human-readable local-time label shown on the page (which lacks a visible timezone).
   - Business Justification: Charter objective 3 — trustworthy, Zoom-convention naming.

6. **As a user, I want clear error messages when something goes wrong so that I know whether to retry, get a new passcode, or give up on this recording**
   - Acceptance Criteria: Distinct, actionable messages are produced for: (a) wrong/rejected passcode, (b) timeout waiting for the transcript panel to appear, (c) recording has no transcript available. Exit codes/behavior make scripting around failures possible.
   - Business Justification: Charter objective 4 — clear failure modes.

### Essential Features
- **CLI argument parsing**: `--url` (required), `--password` (required), `--output-dir` (optional, defaults to current directory)
- **Headless browser automation**: Playwright + Chromium to load the recording page and submit the passcode
- **Network interception**: capture responses during page load to look for structured transcript/metadata JSON
- **DOM scraping fallback**: scroll and extract transcript entries directly from the rendered "Audio Transcript" panel
- **WebVTT construction**: assemble a valid `.vtt` file from either data source
- **Zoom-convention file naming**: derive filename from true UTC meeting start time

### Key User Workflows
1. **Happy path (network data available):** User runs script with URL/password → script loads page, submits passcode → intercepts a network response containing cue/timing data and true UTC start time → writes VTT directly from that data, named per Zoom convention → script prints output path and exits 0.
2. **Fallback path (DOM scraping):** Same as above, but no qualifying network payload appears → script waits for/scrolls the "Audio Transcript" panel to render all entries → scrapes speaker/timestamp/text per entry → reads total video duration from the page → synthesizes cue end times → writes VTT → script prints output path and exits 0.

### MVP Success Criteria
- Jim can run the script against a real recording he has access to and get a correctly ordered, correctly timed, correctly speaker-labeled `.vtt` file without any manual transcript editing.
- Filename always reflects true UTC start time, never a guessed/local-time value.
- All three defined error conditions produce distinct, human-readable messages (not raw stack traces or generic timeouts).

## Security Requirements
- **Authentication:** Passcode-only, entered as a CLI argument and submitted into Zoom's own password form; no separate Zoom account/SSO login is implemented or needed.
- **Authorization:** Script only ever accesses a single recording URL/passcode pair explicitly provided by the user at runtime — it does not enumerate, guess, or brute-force passcodes or URLs.
- **Data Protection:** Transcript output (which may contain confidential business discussion) is written only to local disk (current directory or user-specified `--output-dir`); nothing is uploaded or transmitted elsewhere. The passcode is used only in-memory for the browser session and is not logged or persisted.

## Future Enhancement Roadmap

### Phase 2 Enhancements
- **Batch mode**: accept a CSV or list of URL/passcode pairs and process multiple recordings in one run
- **Progress/verbose logging mode**: optional `--verbose` flag for troubleshooting scraping issues

### Phase 3+ Opportunities
- **Zoom SSO/account login support**: handle recordings gated behind organizational SSO rather than a simple passcode
- **Packaging/distribution**: publish as a pip-installable package for easier reuse across machines

### Enhancement Prioritization
1. Batch mode — highest value if transcript requests continue to recur frequently, low added complexity on top of the MVP's single-recording logic
2. SSO/account login support — only valuable if Jim starts receiving SSO-gated (rather than passcode-gated) recordings

## Requirements Traceability

### Charter Objective Mapping
- Reconstruct accurate WebVTT transcript → Core user stories 1, 3, 4
- Prefer network-captured data over DOM scraping → Core user story 2
- Zoom-convention UTC-based file naming → Core user story 5
- Clear, actionable error messages → Core user story 6

### Out of Scope (Confirmed)
- Batch/CSV processing of multiple recordings — deferred to Phase 2
- Zoom account/SSO login handling — deferred to Phase 3+, not needed for current passcode-only use case
- GUI, packaging/distribution, and scheduling/automation — explicitly out of scope per charter

## Open Questions and Decisions Needed
- None outstanding — scope, error handling, and naming convention were fully specified by the stakeholder at project kickoff.

## Next Steps
1. Proceed to functional specification to define exact page-interaction and data-capture behavior
2. Proceed to implementation specification to select concrete libraries/versions and file structure
3. Prototype network-response interception against a real recording to confirm the shape of Zoom's transcript/metadata payloads
