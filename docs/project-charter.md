# Project Charter: Zoom Transcript Scraper

**Date:** July 2026 | **Sponsor:** Jim Hull | **PM:** Jim Hull

## Executive Summary
A single-file Python CLI utility that reconstructs a standards-compliant WebVTT transcript file from a Zoom cloud recording's browser-rendered "Audio Transcript" panel, for meetings where the user was a participant (not host) and cannot use Zoom's native transcript export. Expected completion: within 1-2 weeks as a personal utility.

## Business Case
**Problem:** Jim frequently receives password-protected Zoom cloud recording share links for meetings he attended as a participant, not host. Zoom blocks non-hosts from exporting the transcript file, even though the full transcript renders live in the page's "Audio Transcript" panel once the passcode is entered. Manually copying this text loses timestamps and speaker structure and is slow.

**Solution:** A Playwright-driven CLI script that loads the recording URL, authenticates with the passcode, captures transcript data (preferably from the page's own network/API responses, falling back to DOM scraping), and writes a properly formatted `.vtt` file named using Zoom's own export convention.

**Expected Benefits:**
- Eliminates manual transcript copy-paste (saves 15-30 min per recording)
- Preserves accurate speaker attribution and cue timing
- Produces a standard `.vtt` file usable in any video/note-taking tool
- No new security exposure: only accesses recordings the user is already authorized to view

## Project Objectives & Success Criteria
1. Reconstruct an accurate WebVTT transcript from a password-protected Zoom recording share URL → *Success: Generated `.vtt` file opens correctly in standard players and matches the on-screen transcript content and ordering*
2. Prefer high-fidelity network-captured transcript/timing data over DOM scraping → *Success: Script attempts network interception first and falls back to DOM scraping only when no structured payload is found*
3. Name output files using Zoom's real UTC-based export convention → *Success: Filename matches `GMT{YYYYMMDD}-{HHMMSS}_Recording.transcript.vtt` using the true UTC meeting start time from captured metadata, never the human-readable local-time label*
4. Fail clearly and helpfully on common error conditions → *Success: Distinct, actionable error messages for wrong password, transcript-panel timeout, and no-transcript-available cases*

## Scope & Boundaries

### What's Included
- CLI script (`zoom_transcript_scraper.py`) accepting `--url`, `--password`, optional `--output-dir`
- Playwright/headless Chromium automation: passcode submission, page load wait, transcript panel render wait
- Network response interception to capture structured transcript/metadata JSON when available
- DOM-scraping fallback (scroll-to-render panel, extract speaker/timestamp/text per entry)
- WebVTT reconstruction logic (real cues, or synthesized cue ranges from DOM timestamps)
- Zoom-convention output filename derived from true UTC meeting start time
- Single recording processed per run

### What's NOT Included
- Batch or CSV-driven processing of multiple recordings in one run
- Any Zoom account login or SSO authentication flow (passcode-only)
- GUI or packaged/distributed application (PyPI, executables, etc.)
- Scheduling or automation of recurring runs
- Use on any recording the user is not already an authorized participant of

### Key Assumptions & Constraints
- **Assumptions:** Target recordings always use passcode-only sharing (no SSO gate); the "Audio Transcript" panel is present and renders in-browser for recordings the user can access; Zoom's page structure/API remains reasonably stable during v1 development.
- **Constraints:** Personal-use utility, single developer/user, no budget beyond local dev time; depends on Playwright + Chromium binary being installed locally.

## Timeline & Resources

### High-Level Schedule
- **Start:** July 2026 | **Key Milestone:** Working end-to-end script against a real recording | **Complete:** July 2026

### Resource Requirements
- **Team:** Jim Hull (developer, tester, user — all roles)
- **Budget:** $0 (open-source tooling only; no infrastructure or hosting cost)
- **Skills Needed:** Python scripting, Playwright browser automation, WebVTT format familiarity

## Stakeholders & Communication

### Key Stakeholders
- **Sponsor:** Jim Hull — *Final approval and prioritization*
- **Business Owner:** Jim Hull — *Requirements and acceptance*
- **Users:** Jim Hull — *Sole end user; feedback and adoption*

### Communication Plan
- **Status Updates:** Informal, as-needed (solo project, no external audience)
- **Key Decisions:** Made directly by Jim Hull as sole stakeholder; no approval chain

## Risks & Next Steps

### Top Risks
1. Zoom changes its page structure or network API shape, breaking scraping/interception logic → *Mitigation: keep DOM-scraping fallback path independent of network-capture path; fail with clear errors rather than silently producing bad output*
2. Recording has no transcript available (transcription disabled or not yet processed) → *Mitigation: explicit detection and a clear "no transcript available" error message rather than a hang or malformed output*
3. Confidential meeting content handled locally → *Mitigation: output stays on local machine only; no upload or transmission; normal file-handling care by the user*

### Immediate Next Steps
1. Complete requirements, functional spec, and implementation planning documentation
2. Prototype network-response interception against a real password-protected recording
3. Implement WebVTT reconstruction and Zoom-convention file naming

---
**Approval:** ☑ Sponsor ☑ Business Owner
