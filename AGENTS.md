# AI Agent Implementation Guide: Zoom Transcript Scraper

> **CRITICAL:** This document is MANDATORY reading for ALL AI agents (primary and sub-agents) working on this project. No exceptions.

**Applicability Note:** This project is a solo-developer, single-file Python CLI utility with no multi-agent coordination needs, no AI/LLM integration, and no multi-repository architecture. Per workflow 060's own applicability criteria, a project this small would ordinarily skip formal AGENTS.md generation. This document is produced anyway (at explicit stakeholder request) but is intentionally scaled down: it keeps the mandatory Python security/quality standards (the parts of the template that protect against real defects) and omits multi-agent/enterprise coordination machinery that doesn't apply to a one-person, one-script project.

## Project Overview

**Project Name:** Zoom Transcript Scraper
**Type:** Standalone Python CLI script (single file)
**Architecture:** Single repository, single script, no services, no database
**Classification:** Personal internal tool (not customer-facing, not enterprise-distributed)

## MANDATORY: Documentation Review Requirements

### Before ANY Implementation Work

**ALL AI agents MUST:**

1. **Read Complete Project Documentation**
   - `docs/project-charter.md` — Business objectives and scope
   - `docs/requirements.md` — MVP features and user stories
   - `docs/functional-spec.md` — Solution design, functional behavior, and security requirements
   - **`docs/implementation-spec.md` — AUTHORITATIVE SOURCE for all implementation details:**
     - Technology stack (Python 3.11 + Playwright)
     - File structure (single script `zoom_transcript_scraper.py` + `requirements.txt`)
     - Task checklist and workstream sequencing
     - Security considerations specific to this project

2. **Understand Project Context**
   - **Sole User/Stakeholder**: Jim Hull is sponsor, business owner, developer, and user — there is no separate approval chain to satisfy beyond what's already documented
   - **No PII/regulated data**: transcripts may contain confidential business discussion but no regulated data category (PCI, HIPAA, etc.) applies; output stays local
   - **No internal platform dependency**: this tool has no dependency on any internal auth or data service — it only depends on the public `playwright` PyPI package and Zoom's own public recording share page

3. **Follow Documentation-Driven Development**
   - Review Playwright's official Python documentation before using any Playwright API (page navigation, response listeners, locators, waiting strategies) — do not assume behavior from memory or from JavaScript-Playwright examples
   - Verify exact method signatures and async/sync API usage from official docs before writing code
   - Flag any discrepancy between what implementation-spec.md assumes about Zoom's page structure and what is actually observed when the script is run

4. **Confirm Understanding Before Proceeding**
   - Confirm the MVP scope from requirements.md (single recording per run; passcode-only; no batch, no SSO, no GUI)
   - Confirm the implementation approach from implementation-spec.md before writing code
   - Validate against the Python security/quality standards in this document

### At Each Major Implementation Step

**MANDATORY CHECKPOINT PROCESS:**

1. **Reference Documentation**: Re-read the relevant section of implementation-spec.md before starting each workstream task
2. **Validate Approach**: Ensure the approach matches the documented network-first, DOM-fallback design
3. **Security Review**: Confirm the passcode is never logged, printed, or persisted
4. **Progress Update**: Check off completed tasks against implementation-spec.md's Task Checklist

## Security Requirements (CRITICAL)

### Data Classification and Handling

**Confidential — Meeting Transcript Content:**
- Transcript text may contain confidential business discussion
- **Requirements**: Output `.vtt` files stay on local disk only; the script must never transmit transcript content anywhere over the network

**Sensitive — Recording Passcode:**
- The `--password` CLI argument is a secret credential for the specific recording
- **Requirements**: Never written to logs, error messages, stdout/stderr, or any file; held only in local process memory for the duration of the browser session

### Security Implementation Requirements

**Authentication & Authorization:**
- Passcode-only submission into Zoom's own password form; no separate account/SSO login is implemented
- The script must only ever access the single URL/passcode pair explicitly provided by the user — never enumerate, guess, or brute-force passcodes or URLs
- No session/token persistence between runs

**Data Protection Standards:**
- No encryption-at-rest is required for output files beyond normal OS-level file permissions (no additional requirement given the local, single-user context)
- No data leaves the local machine at any point in the script's execution
- Network interception must be strictly read-only (inspecting responses the page itself triggers) — never used to make additional unauthorized requests

### Technology-Specific Security Requirements (Python)

The following are the mandatory Python development standards for this project, adapted from the AI-Native Framework's Python agent template. This is a **Non-IKS Python project** (single script using `pip` + `requirements.txt`, not a Poetry/tox-based IKS service), so IKS-specific standards are not applicable and are omitted.

#### Core Python Development Requirements
- **Code Compliance**: All code must be PEP8 compliant with Black code formatting
- **Type Safety**: Use type hints for all function parameters and return values
- **Documentation**: Include docstrings for all functions (module-level docstring for the single script file)
- **Environment Isolation**: Always use a virtual environment for development

#### Zero Trust Security Model Implementation
- **Never Trust Input**: Treat all scraped DOM text and network response payloads as untrusted input — validate shape/type before using it (e.g., confirm a timestamp field parses as a valid time before using it)
- **Least Privilege**: The script should request only the browser permissions/capabilities it needs (headless Chromium with no unnecessary extensions or permissions)
- **Allowlist Validation**: When parsing network response payloads, use explicit allowlists of expected fields/shapes rather than trying to reject a denylist of "bad" shapes
- **Secret Management**: Never store the passcode in code, config files, or environment defaults — it is supplied fresh via `--password` on each run
- **Exception Handling**: Catch and translate Playwright/parsing exceptions into the three defined user-facing error conditions (wrong password, transcript-panel timeout, no transcript available) without leaking internal stack traces or the passcode value
- **Output Sanitization**: When writing scraped transcript text into the `.vtt` file, ensure control characters or malformed sequences don't corrupt the VTT format
- **Security Logging**: Any diagnostic/debug output must never include the passcode value

#### Library and Service Discovery Requirements
Before adding any additional 3rd-party Python library beyond `playwright` (the one dependency this project needs), agents must:
1. Confirm the standard library cannot reasonably accomplish the task (e.g., prefer `argparse`, `pathlib`, `datetime`, `re` from the standard library over new dependencies for CLI parsing, path handling, or basic parsing)
2. Only introduce a new PyPI dependency if it provides clear, non-trivial value (e.g., Playwright itself, which is irreplaceable for browser automation with network interception)
3. Document the rationale for any new dependency added beyond `playwright` in `requirements.txt` comments or a commit message

#### Testing Requirements
- **Unit Testing**: Use `pytest` for any unit-testable logic (e.g., WebVTT cue formatting, filename generation from a UTC timestamp, cue end-time synthesis) — these are pure functions that don't require a live browser and should be tested in isolation
- **Integration Testing**: Manual end-to-end testing against a real, authorized Zoom recording is the primary integration test for this MVP (per implementation-spec.md's Testing & QA workstream); full browser-automation integration tests are not required for v1 given the single-user, single-script scope
- **Dependency Mocking**: Mock Playwright page/response objects when unit testing parsing logic, rather than requiring a live browser session

#### Code Quality Enforcement
- **Static Analysis**: Run `flake8` and `pylint` before committing
- **Security Analysis**: Run `bandit` for security-focused static analysis given this script handles a secret credential (the passcode) and untrusted scraped/network content
- **Security Warnings**: Never disable a `bandit`/lint security warning without explicit written justification in a code comment

### Python Version and Dependency Management (Non-IKS)

- **Python Version**: Use `python3.11` to execute and develop this script (exact version requirement)
- **Virtual Environment**: Create with `python3.11 -m venv venv`
- **Package Manager**: `pip` + `requirements.txt`
- **Version Pinning**: Pin `playwright` to an exact version in `requirements.txt`
- **Security Auditing**: Run `pip-audit` after any dependency change
- **Browser Binary**: `playwright install chromium` must be run once after `pip install -r requirements.txt` — document this in any setup instructions

```bash
# Setup
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# Before every commit
black .
flake8 .
pylint zoom_transcript_scraper.py
mypy zoom_transcript_scraper.py
bandit -r .
pip-audit
pytest
```

## Coding Style and Standards

### Code Quality Standards
- **Single-file scope**: Keep this a single-file script (`zoom_transcript_scraper.py`) per the explicit v1 scope decision — do not introduce a package/module structure, web framework, or database unless a future phase explicitly expands scope
- **Error Handling**: All three defined error conditions (wrong password, transcript-panel timeout, no transcript available) must raise/report distinctly, with clear, actionable messages, and never leak the passcode
- **Secure API Integration**: Playwright network response handling must only read data already flowing to the authenticated page session — never used to attempt access beyond what the user's own passcode-authenticated session provides

### Code Security Patterns

```python
# Secure input validation example (adapted from framework template)
def validate_utc_timestamp(value: str) -> str:
    """Validate a captured UTC timestamp string before using it in a filename."""
    if not value or not isinstance(value, str):
        raise ValueError("Invalid or missing UTC start time in captured metadata")
    # Parse strictly rather than trusting the shape of arbitrary captured JSON
    from datetime import datetime
    datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")  # raises if malformed
    return value
```

**Testing Requirements:**
- **Unit Tests**: `pytest` for pure functions (VTT formatting, filename generation, cue-time synthesis)
- **Integration Tests**: Manual end-to-end run against a real authorized recording (network-data path and, if feasible, DOM-fallback path)
- **Security Tests**: Manual verification that no log/error output ever contains the passcode

## Implementation Phase Guidelines

> **IMPLEMENTATION DETAILS**: All implementation phases, tasks, and specific deliverables are defined in `docs/implementation-spec.md`. This section defines HOW to execute those phases with proper governance.

### For ALL Implementation Phases

**Pre-Execution Checklist:**
- [ ] Read the relevant section of `implementation-spec.md` before starting
- [ ] Confirm understanding of the network-first, DOM-fallback design for this task
- [ ] Confirm no passcode handling regression is introduced

**During Execution:**
- [ ] Follow the security-first coding standards in this document
- [ ] Write `pytest` tests alongside pure-function logic (VTT formatting, filename generation) as it's written, not after
- [ ] Run `black`, `flake8`, `pylint`, `mypy`, and `bandit` continuously during development
- [ ] Document any deviation from `implementation-spec.md` and why

**Post-Execution Validation:**
- [ ] Relevant `implementation-spec.md` checklist items completed
- [ ] All lint/type/security checks passing
- [ ] Manual end-to-end test performed against a real authorized recording where applicable
- [ ] No passcode leakage in any logs, errors, or committed files

## Success Criteria and Completion Standards

**Code Quality Standards Met:**
- [ ] All `implementation-spec.md` tasks completed
- [ ] `black`, `flake8`, `pylint`, `mypy` pass with no errors
- [ ] `bandit` security scan passes (or warnings explicitly justified in comments)
- [ ] `pip-audit` passes with no unaddressed vulnerabilities
- [ ] Unit tests for pure logic (VTT formatting, filename generation, cue synthesis) pass
- [ ] No secrets (passcode) present anywhere in code, logs, or committed files

**Security Governance Standards Met:**
- [ ] Zero trust principles applied to all network/DOM-captured data (validated before use)
- [ ] Passcode never logged, printed, or persisted
- [ ] Each of the three error conditions produces a distinct, actionable, passcode-free message
- [ ] Output `.vtt` file never transmitted anywhere — local disk only

---

## CRITICAL REMINDERS FOR ALL AI AGENTS

### MANDATORY ACTIONS
- ✅ READ `docs/project-charter.md`, `docs/requirements.md`, `docs/functional-spec.md`, and `docs/implementation-spec.md` before any implementation work
- ✅ USE a virtual environment (`python3.11 -m venv venv`) for ALL development work
- ✅ INCLUDE type hints for all function parameters and return values
- ✅ WRITE docstrings for all functions
- ✅ USE `pytest` for unit-testable logic
- ✅ VALIDATE all network-captured and DOM-scraped data before use (never trust it blindly)
- ✅ USE explicit allowlists (expected field names/shapes) when parsing captured network payloads
- ✅ PIN the `playwright` dependency to an exact version in `requirements.txt`
- ✅ RUN `pip-audit` after every dependency change
- ✅ RUN `black`, `flake8`, `pylint`, `mypy`, and `bandit` before every commit
- ✅ KEEP this a single-file script per the explicit v1 scope decision

### FORBIDDEN ACTIONS
- ❌ NEVER log, print, or persist the recording passcode anywhere
- ❌ NEVER work outside a virtual environment
- ❌ NEVER commit code with linting, type-checking, or security-scan errors
- ❌ NEVER trust scraped DOM text or captured network payloads without validating shape/type first
- ❌ NEVER fall back to the page's human-readable local-time label for the output filename — it must come from captured UTC metadata, or the run must fail with a clear error
- ❌ NEVER transmit transcript content or the passcode over the network beyond the normal Zoom page interactions the script itself performs
- ❌ NEVER introduce a database, web framework, or multi-file package structure for this v1 scope without an explicit scope change
- ❌ NEVER attempt to access a Zoom recording the user has not been given an explicit URL and passcode for (no enumeration, guessing, or brute-forcing)
- ❌ NEVER disable a security lint warning (`bandit`, etc.) without an explicit justification comment

### SUCCESS INDICATORS
- Script produces a correct, standards-compliant `.vtt` file from a real authorized Zoom recording
- Zoom-convention filename correctly reflects the true UTC meeting start time
- All three error conditions (wrong password, transcript-panel timeout, no transcript available) are distinctly reported
- No passcode ever appears in logs, errors, or committed files
- All lint/type/security checks pass cleanly

---

**This document is the authoritative governance guide for all AI agents working on this project. Adherence to these guidelines is mandatory for successful project completion.**

**Version: 1.0 | Created: July 2026 | Status: ACTIVE**
