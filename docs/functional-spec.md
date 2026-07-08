# Functional Specification: Zoom Transcript Scraper

**Based on Charter:** July 2026 | **Requirements:** July 2026 | **Functional Design Date:** July 2026

## Solution Overview

### Business Problem Statement
Zoom prevents meeting participants who are not the host from exporting a cloud recording's transcript file, even though the transcript is fully rendered, readable text in the recording page's "Audio Transcript" side panel once the passcode is entered. Manually transcribing this by copy-paste is slow and discards timing/speaker structure.

### Proposed Solution Approach
A local, single-file Python CLI script automates a headless Chromium browser (via Playwright) to load the recording page, submit the passcode, and either (a) intercept the backend network response(s) that feed the transcript panel and player metadata for a high-fidelity reconstruction, or (b) as a fallback, scroll and scrape the rendered "Audio Transcript" DOM panel entry-by-entry. Either path produces a standards-compliant WebVTT file named using Zoom's own export naming convention, based on the recording's true UTC start time.

### Solution Success Criteria
- Produces a valid, correctly ordered `.vtt` file matching the on-screen transcript for a recording the user is authorized to view.
- Uses network-captured structured data whenever available; falls back to DOM scraping otherwise.
- File name always uses the true UTC meeting start time, never the untrustworthy local-time label shown on the page.
- Produces clear, distinguishable errors for wrong password, transcript-panel timeout, and no-transcript-available cases.

## Functional Architecture

### Core Business Functions

1. **CLI Argument Handling**: Parses and validates `--url`, `--password`, and optional `--output-dir`.
   - **Business Purpose**: Entry point for the user to specify which recording to process and where output goes.
   - **Functional Scope**: Argument parsing/validation only; no network or browser activity.
   - **Security Requirements**: Passcode is accepted as a CLI argument and never written to disk or logs.
   - **Integration Points**: Feeds validated inputs to the Browser Automation function.

2. **Browser Automation & Passcode Submission**: Launches headless Chromium, navigates to the recording URL, submits the passcode, and waits for the player and transcript panel to render.
   - **Business Purpose**: Gains access to the password-protected recording page as a real browser session would.
   - **Functional Scope**: Page navigation, form submission, explicit waits for key page elements; does not handle SSO/account login.
   - **Security Requirements**: Passcode is submitted directly into Zoom's own password form; no credentials are cached or persisted by the script.
   - **Integration Points**: Hands off to Network Interception (running concurrently during load) and DOM Scraping Fallback.

3. **Network Interception (Preferred Path)**: Listens to network responses during page load looking for structured transcript/metadata payloads.
   - **Business Purpose**: Captures the highest-fidelity source of transcript and timing data — the same data Zoom's own UI is built from.
   - **Functional Scope**: Passive response inspection only; does not make additional API calls beyond what the page itself triggers.
   - **Security Requirements**: Only reads responses already being made by the authenticated page session; does not attempt to access unauthorized endpoints.
   - **Integration Points**: Feeds captured cue data and/or true UTC start time directly to WebVTT Construction and File Naming.

4. **DOM Scraping Fallback**: When no qualifying network payload is found, scrolls the "Audio Transcript" panel and extracts speaker, timestamp, and text per visible entry.
   - **Business Purpose**: Ensures the tool still produces a usable transcript when high-fidelity network data isn't available for a given recording.
   - **Functional Scope**: DOM traversal and scrolling of the transcript panel only; also reads the page's total video-duration display (e.g., "00:29:03") for use in end-time synthesis.
   - **Security Requirements**: Read-only DOM inspection of the already-authenticated page; no data leaves the local machine.
   - **Integration Points**: Feeds scraped entries to WebVTT Construction.

5. **WebVTT Construction**: Builds a standards-compliant `.vtt` file from either real captured cues or synthesized DOM-derived cue ranges.
   - **Business Purpose**: Produces the actual deliverable — a portable, standard transcript file.
   - **Functional Scope**: Cue formatting (timestamps, speaker prefix, text), file header, cue sequencing. For DOM-sourced data, synthesizes each entry's end time from the next entry's start time (or total video duration for the final entry).
   - **Security Requirements**: N/A (pure local text processing).
   - **Integration Points**: Consumes output of either Network Interception or DOM Scraping Fallback; feeds File Naming.

6. **Zoom-Convention File Naming**: Names the output file `GMT{YYYYMMDD}-{HHMMSS}_Recording.transcript.vtt` using the true UTC meeting start time.
   - **Business Purpose**: Produces a filename consistent with Zoom's own transcript export convention, so files are recognizable alongside genuine Zoom exports.
   - **Functional Scope**: Formats a UTC timestamp obtained from captured network/API metadata into the exact naming pattern; writes to `--output-dir` (default: current directory).
   - **Security Requirements**: N/A.
   - **Integration Points**: Depends on Network Interception having captured a true UTC start time. (See Business Rules for behavior when unavailable.)

7. **Error Handling & User Messaging**: Detects and reports wrong password, transcript-panel timeout, and no-transcript-available conditions distinctly.
   - **Business Purpose**: Lets the user quickly understand and act on failures instead of facing a generic crash or hang.
   - **Functional Scope**: Wraps browser automation and scraping steps with condition-specific detection and messaging; sets non-zero exit codes on failure.
   - **Security Requirements**: Error messages must not leak the passcode or other sensitive values.
   - **Integration Points**: Wraps all other functions.

### Function Relationships
CLI Argument Handling → Browser Automation & Passcode Submission → (Network Interception running concurrently) → [if network data found: WebVTT Construction directly] → [else: DOM Scraping Fallback → WebVTT Construction] → Zoom-Convention File Naming → output file written. Error Handling wraps every stage and can short-circuit the flow at any point.

## Detailed Functional Specifications

### Recording Access

#### Function: Passcode Submission and Page Readiness
**Business Objective**: Solve the core problem — reach the transcript content despite not being the host.
**User Story Reference**: Core user story 1.

**Functional Description**:
The script navigates to the provided URL, locates and fills Zoom's passcode field, submits it, and waits until both the video player and the "Audio Transcript" panel are present and rendered before proceeding.

**Business Process Flow**:
1. Navigate to `--url`.
2. Detect and fill the passcode form with `--password`; submit.
3. Wait for the video player element to appear.
4. Wait for the "Audio Transcript" panel to appear and begin rendering entries.
5. Proceed to data capture (network-first, DOM fallback).

**Business Rules**:
- If the passcode form rejects the value (wrong password), the script must stop and report this specific condition rather than continuing to wait for a panel that will never render.
- If the transcript panel does not appear within a reasonable wait window, the script must time out and report this specific condition rather than hanging indefinitely.

**Security Rules**:
- The passcode value must never be written to logs, error messages, or output files.

**Data Requirements**:
- **Input Data**: Recording URL, passcode.
- **Output Data**: A ready browser page state (player + transcript panel rendered).
- **Data Validation**: URL and password must be non-empty CLI arguments; no further format validation is imposed (Zoom's own form validates the passcode).
- **Data Security**: Passcode held only in local process memory for the duration of the run.

**Integration Requirements**:
- **Internal Integrations**: Feeds both the Network Interception and DOM Scraping Fallback functions.
- **External Integrations**: Zoom's recording share page (via Playwright/Chromium).
- **Security Integrations**: None beyond passcode submission; no OAuth/SSO handled.

**Acceptance Criteria**:
- Correct passcode leads to player + transcript panel visible in the automated browser session.
- Incorrect passcode produces the "wrong password" error condition, not a generic timeout.

### Transcript Data Capture

#### Function: Network Response Interception
**Business Objective**: High-fidelity, structured capture of transcript content and true meeting timing.
**User Story Reference**: Core user story 2.

**Functional Description**:
While the page loads (and while waiting for the transcript panel), the script attaches a Playwright response listener and inspects response bodies for JSON payloads that contain either (a) transcript cue data (speaker, start/end time, text) or (b) the recording's true UTC meeting start timestamp.

**Business Process Flow**:
1. Register response listener before/at navigation start.
2. For each response, attempt to parse JSON body.
3. If the payload matches a recognizable transcript-cue or meeting-metadata shape, retain it.
4. Once page readiness is reached, evaluate whether qualifying data was captured.

**Business Rules**:
- Network-captured cue data, when present, always takes precedence over DOM scraping for transcript content.
- A captured true UTC start time is required for correct file naming; if network data yields cues but not a UTC start time (or vice versa), the two concerns (content vs. naming) are handled independently — see File Naming business rules.

**Security Rules**:
- Only inspects responses the authenticated page session itself triggers; does not initiate any additional requests.

**Data Requirements**:
- **Input Data**: Raw network response bodies observed during page load.
- **Output Data**: Structured cue list (speaker, start, end, text) and/or true UTC start timestamp, when found.
- **Data Validation**: Payload must be valid JSON and contain recognizable transcript/metadata fields to be used; unrecognized payloads are ignored.
- **Data Security**: Processed only in memory; not persisted separately from the final VTT output.

**Integration Requirements**:
- **Internal Integrations**: Feeds WebVTT Construction and Zoom-Convention File Naming directly when successful.
- **External Integrations**: Zoom's backend API responses as observed by the browser.
- **Security Integrations**: None additional.

**Acceptance Criteria**:
- When a qualifying payload is present, the script uses it and does not invoke DOM scraping for transcript content.
- When no qualifying payload appears, the script proceeds to the DOM Scraping Fallback without error.

#### Function: DOM Scraping Fallback
**Business Objective**: Guarantee a usable transcript even without a capturable network payload.
**User Story Reference**: Core user stories 3, 4.

**Functional Description**:
Scrolls the "Audio Transcript" panel element programmatically to force any lazy-loaded/virtualized entries to render, then reads each visible entry's speaker name, mm:ss timestamp, and text from the DOM in order.

**Business Process Flow**:
1. Locate the "Audio Transcript" panel container element.
2. Scroll through the panel (e.g., incrementally to the bottom) until no new entries appear.
3. For each entry in order, extract speaker name, displayed mm:ss timestamp, and text.
4. Read the page's total video-duration display (e.g., "00:29:03") for use in synthesizing the final cue's end time.

**Business Rules**:
- Entries must be captured in on-screen chronological order to keep cue sequencing correct.
- Each entry's cue end time is synthesized as the next entry's start time; the final entry's end time is the total video duration.
- If the panel indicates no transcript content is available (e.g., empty panel with no entries and no transcript-unavailable messaging edge case), this is treated as the "no transcript available" error condition, not a silent empty output.

**Security Rules**:
- Read-only DOM access; no modification of page state beyond scrolling.

**Data Requirements**:
- **Input Data**: Rendered DOM of the "Audio Transcript" panel and the video-duration display.
- **Output Data**: Ordered list of (speaker, mm:ss start, text) entries plus total video duration.
- **Data Validation**: Timestamps must parse as valid mm:ss (or hh:mm:ss) values; entries failing to parse are skipped with a warning rather than aborting the whole run.
- **Data Security**: Processed only in memory.

**Integration Requirements**:
- **Internal Integrations**: Feeds WebVTT Construction.
- **External Integrations**: None beyond the already-loaded Zoom page.
- **Security Integrations**: None additional.

**Acceptance Criteria**:
- Produces an ordered entry list whose count matches the visible transcript panel entries after full scroll.
- Correctly reads total video duration for use as the last entry's end time.

### Output Generation

#### Function: WebVTT Construction and File Naming
**Business Objective**: Deliver the final, standards-compliant transcript artifact with a trustworthy filename.
**User Story Reference**: Core user stories 4, 5.

**Functional Description**:
Assembles a valid WebVTT file (header + sequential cues with speaker-prefixed text) from either the network-captured cues or the DOM-scraped/synthesized entries, and writes it to `--output-dir` using the `GMT{YYYYMMDD}-{HHMMSS}_Recording.transcript.vtt` naming pattern derived from the true UTC meeting start time.

**Business Process Flow**:
1. Determine cue source (network data preferred, DOM fallback otherwise).
2. Format cues into WebVTT cue blocks (`HH:MM:SS.mmm --> HH:MM:SS.mmm`, speaker-prefixed text).
3. Determine the true UTC meeting start time from captured network/API metadata.
4. Format the output filename per Zoom's convention using that UTC timestamp.
5. Write the `.vtt` file to `--output-dir` (default: current directory).

**Business Rules**:
- The output filename's date/time component must come from captured UTC metadata, never from the human-readable local-time label shown on the page (which has no visible timezone and cannot be trusted).
- If no true UTC start time can be captured from network data at all, the script must fail clearly and explain that the naming requirement could not be met, rather than guessing or falling back to local time.

**Security Rules**:
- N/A (local file write only).

**Data Requirements**:
- **Input Data**: Cue list (from either source) and true UTC start timestamp.
- **Output Data**: A `.vtt` file on local disk.
- **Data Validation**: Cue timestamps must be monotonically increasing; malformed cues are corrected or skipped with a warning.
- **Data Security**: Output file may contain confidential meeting content; stays local, never transmitted.

**Integration Requirements**:
- **Internal Integrations**: Consumes output of Network Interception and/or DOM Scraping Fallback.
- **External Integrations**: Local filesystem only.
- **Security Integrations**: None.

**Acceptance Criteria**:
- Resulting file is valid WebVTT (parses correctly in standard players/tools).
- Filename exactly matches `GMT{YYYYMMDD}-{HHMMSS}_Recording.transcript.vtt` using true UTC start time.

### Error Handling

#### Function: Distinct Error Conditions
**Business Objective**: Give the user actionable feedback instead of a generic failure.
**User Story Reference**: Core user story 6.

**Functional Description**:
The script distinguishes and reports three specific failure conditions with clear, actionable messages: wrong password, transcript-panel timeout, and no-transcript-available.

**Business Process Flow**:
1. Wrong password → detected immediately after passcode submission if the page shows a rejection/error state → report and exit.
2. Transcript-panel timeout → detected if the panel does not appear/render within the wait window after successful passcode entry → report and exit.
3. No transcript available → detected if the page/panel explicitly indicates no transcript exists for this recording, or DOM scraping yields zero entries with no qualifying network data → report and exit.

**Business Rules**:
- Each condition must produce a distinguishable message/exit behavior so the conditions are not confused with each other or with unrelated crashes.

**Security Rules**:
- Error messages must never include the passcode value.

**Data Requirements**:
- **Input Data**: Page state signals (form error text, element presence/absence, timeout events).
- **Output Data**: Human-readable error message to stderr/console; non-zero process exit code.
- **Data Validation**: N/A.
- **Data Security**: N/A.

**Integration Requirements**:
- **Internal Integrations**: Wraps all other functions.
- **External Integrations**: None.
- **Security Integrations**: None.

**Acceptance Criteria**:
- Each of the three conditions, when reproduced, yields a message clearly identifying which condition occurred.

## User Workflow Specifications

### Primary User Workflows

#### Workflow: Generate Transcript from Recording URL (Happy Path)
**Business Context**: Jim has just received a Zoom recording share link and passcode for a meeting he attended.
**User Roles**: Sole user (Jim Hull).

**Workflow Steps**:
1. **Run script**: User runs `python zoom_transcript_scraper.py --url <url> --password <passcode>` (optionally `--output-dir`).
   - **User Action**: Provide URL, passcode, optional output directory.
   - **System Response**: Script begins browser automation.
   - **Business Rules**: URL and password are required.
   - **Security Controls**: Passcode not persisted anywhere.
   - **Data Required**: Recording URL, passcode.
2. **Passcode submission and page load**: Script submits passcode and waits for player + transcript panel.
   - **User Action**: None (automated).
   - **System Response**: Player and transcript panel render.
   - **Business Rules**: Wrong password or timeout short-circuits to error handling.
3. **Data capture**: Script attempts network interception first; falls back to DOM scraping if needed.
   - **User Action**: None (automated).
   - **System Response**: Cue data assembled from whichever source succeeded.
4. **File generation**: Script writes the `.vtt` file with Zoom-convention naming to the output directory.
   - **User Action**: None (automated).
   - **System Response**: Script prints the output file path and exits successfully.

**Exception Scenarios**:
- **Wrong password**: Script reports the specific error and exits non-zero before attempting to wait for the transcript panel.
- **Transcript panel timeout**: Script reports the specific error and exits non-zero after the wait window elapses.
- **No transcript available**: Script reports the specific error and exits non-zero once confirmed via page signals or empty scrape with no network data.

## Data Architecture Specifications

### Core Business Entities

1. **TranscriptCue**: A single spoken segment.
   - **Business Definition**: One turn of speech in the meeting, attributed to a speaker, with a time range and text.
   - **Key Attributes**: `speaker` (string), `start_time` (timestamp), `end_time` (timestamp), `text` (string).
   - **Business Rules**: `start_time` < `end_time`; cues are ordered by `start_time` ascending.
   - **Security Requirements**: May contain confidential business discussion; stays local only.
   - **Relationships**: Ordered collection of cues forms the full transcript.

2. **RecordingMetadata**: Information about the recording itself.
   - **Business Definition**: The true UTC start time and (if available) total duration of the meeting recording.
   - **Key Attributes**: `utc_start_time` (datetime, UTC), `total_duration` (duration, e.g., from "00:29:03" display).
   - **Business Rules**: `utc_start_time` must originate from captured network/API data, never from the page's human-readable local-time label.
   - **Security Requirements**: None beyond normal local handling.
   - **Relationships**: Used to derive the output filename and (for DOM fallback) the last cue's end time.

### Data Validation Rules
- **TranscriptCue.start_time / end_time**: Must be valid, monotonically ordered timestamps within the recording's total duration.
- **RecordingMetadata.utc_start_time**: Must be a genuine UTC timestamp sourced from network/API data; a missing value blocks file naming and triggers a clear error rather than a fallback guess.

### Data Integration Requirements
- **Data Sources**: Zoom recording share page — network responses (preferred) and rendered DOM (fallback).
- **Data Destinations**: Local `.vtt` file in `--output-dir`.
- **Data Transformation**: Raw JSON or DOM text transformed into `TranscriptCue` entries, then serialized into WebVTT cue block format.

## Business Rules Catalog

### Core Business Rules
1. **Data Source Precedence**:
   - **Network-first**: Structured network-captured transcript/metadata always takes precedence over DOM-scraped data when available.
   - **Enforcement**: Network interception result is checked before invoking DOM scraping.

### Validation Rules
- **Cue ordering**: Cues must be emitted in ascending start-time order in the final `.vtt` file.
- **Filename correctness**: Output filename must always derive from true UTC start time; scripts must fail rather than substitute an untrustworthy local-time guess.

### Security Rules
- **Passcode handling**: Passcode used only in-memory for form submission; never logged, echoed in errors, or written to disk.
- **Local-only output**: Transcript output never leaves the local machine (no network upload).

## Traceability Matrix

### Charter Objective Mapping
| Charter Objective | Functional Capabilities | User Workflows |
|------------------|------------------------|----------------|
| Reconstruct accurate WebVTT transcript | WebVTT Construction, DOM Scraping Fallback, Network Interception | Generate Transcript from Recording URL |
| Prefer network data over DOM scraping | Network Response Interception, Data Source Precedence rule | Generate Transcript from Recording URL |
| Zoom-convention UTC-based file naming | Zoom-Convention File Naming | Generate Transcript from Recording URL |
| Clear, actionable error messages | Distinct Error Conditions | Generate Transcript from Recording URL (exception scenarios) |

### Requirements Coverage
| User Story | Functional Specification | Acceptance Criteria |
|------------|-------------------------|-------------------|
| Core Story 1 (end-to-end transcript) | Passcode Submission and Page Readiness, WebVTT Construction | Correct `.vtt` produced from valid URL/passcode |
| Core Story 2 (network data preferred) | Network Response Interception | Network data used when present; DOM skipped |
| Core Story 3 (DOM fallback) | DOM Scraping Fallback | Correct entries scraped when no network data |
| Core Story 4 (synthesized end times) | WebVTT Construction and File Naming | End times correctly synthesized from next entry/total duration |
| Core Story 5 (Zoom-convention naming) | Zoom-Convention File Naming | Filename matches convention using UTC time |
| Core Story 6 (clear errors) | Distinct Error Conditions | Each error condition distinguishable |

## Implementation Readiness Checklist

### Functional Completeness
- [x] All charter objectives have corresponding functional specifications
- [x] All user stories are addressed in functional design
- [x] Business processes are completely specified
- [x] Integration requirements are defined (Playwright/Chromium, local filesystem only — no external service integrations)

### Specification Quality
- [x] Business rules are clearly defined and enforceable
- [x] User workflows are complete and realistic
- [x] Data requirements support all functional needs
- [x] Security requirements are integrated into functional design
- [x] Authentication and authorization patterns are specified (passcode-only, no SSO)
- [x] Data protection and privacy requirements are detailed (local-only output)
- [x] Acceptance criteria are specific and testable

### Solution Design Completeness (if included)
- Not included — this is a local, single-user CLI utility with no external-facing APIs, no SLA/NFR commitments, no oncall rotation, and no irreversible infrastructure decisions. Per the functional-spec workflow's own litmus test, the Solution Design section is omitted.

## Next Steps
1. Proceed to implementation specification to select concrete technology versions, script structure, and development tasks
2. Prototype network-response interception against a real recording to confirm actual payload shapes before finalizing parsing logic
3. Confirm WebVTT formatting details (timestamp precision, speaker-label format) during implementation

---
**Specification Approval:** ☑ Product Owner ☑ Business Stakeholder
