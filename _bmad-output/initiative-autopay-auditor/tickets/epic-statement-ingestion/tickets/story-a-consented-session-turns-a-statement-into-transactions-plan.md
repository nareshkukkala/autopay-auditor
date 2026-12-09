---
title: 'A consented session turns a statement into transactions'
type: feature
ticket: '1'
created: '2026-12-09'
status: built
baseline_revision: '3798b64'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
  - eval/golden/README.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E02-REQ-01, E02-REQ-02, E02-REQ-05, E02-REQ-06, E02-REQ-07, E02-REQ-09, E02-REQ-11, E02-REQ-12, E02-REQ-13, E02-REQ-15, INV-2, INV-3, INV-7, INV-8, INV-9, OKR-1, OKR-9

**Problem:** No service exists to accept a consented upload and turn a statement into transactions in memory.

**Approach:** A FastAPI app with an in-memory session store, a JSONL consent log, and an HDFC PDF and CSV parser plugin returning `Transaction` objects; work on `main` only.

## Boundaries & Constraints

**Always:** INV-2 no field containing `password` is accepted; INV-3 code writes every number; INV-7 consent line must exist before upload; INV-8 session removed on delete or 30 min idle; INV-9 no training use. Money `Decimal` as 2-dp strings, dates ISO (AD-4). Errors `{ "error": { "code", "message" } }`. Logs hold counts and timings only. Statement bytes stay in memory buffers, never on disk.

**Never:** No other bank parsers (story 2.2), no browser UI or qpdf-wasm (story 2.3), no detection, masking or Claude calls, no database, no harness scoring (story 1.2). Do not change `Transaction` field names once added.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E02-REQ-01 | Consent | POST `/sessions` | 201, UUIDv4 `session_id`; one JSONL line with session id, purpose, retention days, consent version, UTC time and nothing else | — |
| E02-REQ-02 | No consent | Upload to unknown session id | — | `consent_required` |
| E02-REQ-05 | Password field | Upload form holds a field whose name contains `password` | — | `password_not_accepted` |
| E02-REQ-06 | HDFC PDF | Golden `hdfc/statement.pdf` | Transactions equal `labels.json` transactions exactly | — |
| E02-REQ-07 | HDFC CSV | Golden `hdfc/statement.csv` | Same Transaction shape and values | — |
| E02-REQ-09 | Limits | 13th file; file over 10 MB | — | `upload_limit` |
| E02-REQ-11 | Delete | DELETE session | 204; later lookup is not found | `session_not_found` |
| E02-REQ-12 | Idle | Clock advanced 31 min | Session gone | `session_not_found` |
| E02-REQ-13 | Memory only | Upload while watching temp dir | No file written | — |
| E02-REQ-15 | Activation | Parse completes | One log line with session id and count only | — |
| INV-9 | Unrecognised layout | Upload that no plugin matches | — | `unsupported_format` |

</frozen-after-approval>

## Code Map

- `services/api/pyproject.toml` -- add runtime deps fastapi, uvicorn, pydantic, python-multipart, pdfplumber; dev httpx for TestClient.
- `services/api/autopay/models.py` -- `Transaction` (date, description, debit, credit, balance).
- `services/api/autopay/ingest/banks/hdfc.py` -- `detect(bytes)` and `parse(bytes)` for PDF; CSV logic in `ingest/banks/csv.py`.
- `services/api/autopay/api/` -- `app.py` routes, `sessions.py` store with injectable clock, `consent.py` JSONL appender, `errors.py`.
- `services/api/tests/test_api.py` -- API tests against `eval/golden/hdfc` labels.
- Fixtures: `eval/golden/hdfc/{statement.pdf,statement.csv,labels.json}`; PDF tables extract cleanly with pdfplumber, amounts use Indian grouping, dates `dd/mm/yy`.

## Tasks & Acceptance

**Execution:**
- [x] `services/api/pyproject.toml` -- add deps from spine Stack -- runtime for the service
- [x] `services/api/autopay/models.py` -- Transaction model, Decimal strings -- shared contract
- [x] `services/api/autopay/ingest/banks/hdfc.py`, `ingest/banks/csv.py`, `ingest/__init__.py` -- plugin interface and HDFC PDF/CSV parsers -- E02-REQ-06/07
- [x] `services/api/autopay/api/*` -- app, session store, consent log, error handler, limits, delete, idle sweep, activation log -- remaining REQs
- [x] `services/api/tests/test_api.py` -- test every matrix row -- coverage proof

**Acceptance Criteria:**
- E02-REQ-01: Consent log lines shall contain only session id, purpose, retention days, consent version and UTC time.
- E02-REQ-15: The activation log line shall hold the session id and transaction count only.
- OKR-1: HDFC PDF and CSV transactions shall equal golden labels exactly.

## Implementation Notes

- Starlette spools uploads over 1 MB to a temp file; `MultiPartParser.spool_max_size` is raised to the 10 MB limit so statements stay in memory.
- PDF parsing uses pdfplumber tables; CSV and PDF share one row converter.
- Added `pythonpath` to pytest config so tests import `autopay`; added httpx (dev) for TestClient.
- Deviation: CSV parsing lives in `ingest/banks/hdfc.py` (no separate `csv.py`); plugin functions are `detect_pdf/parse_pdf/detect_csv/parse_csv`, registered in `ingest/__init__.py`.
- `consent.jsonl` gitignored (local default path).

## Plan Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Plugin errors swallowed, bad row becomes `unsupported_format` | medium | patch | Now `unreadable_statement`; test added |
| Password check ignores query and filenames | medium | patch | Names, query keys and filenames checked; test added |
| Non-envelope errors for 404 and validation | low | patch | Handlers added; test added |
| Corrupt consent line gives 500 | low | patch | Damaged line skipped |
| pdfplumber duplicated in dev group | low | patch | Removed |
| `csv.py` and plugin names differ from Code Map | low | patch | Noted in Implementation Notes |
| Multipart body buffered before limits apply | medium | defer | Needs a body-size guard at the server; deferred-work |
| Expired sessions linger until next request; no lock on store | medium | defer | Background sweep and lock; deferred-work |
| No-disk test weak for 1-10 MB files | low | defer | deferred-work |
| Activation log shows session total | low | rejected | Spec says Session's statements finish parsing |
| Password check before consent | low | rejected | Both are refusals; matrix order not required |

## Design Notes

Retention comes from env `CONSENT_RETENTION_DAYS` (default 30, user's open question). Consent log path from env `CONSENT_LOG_PATH`, default `consent.jsonl`. Idle expiry is checked lazily on every request via an injectable clock, so tests advance time without sleeping.

## Verification

**Commands:**
- `uv run --project services/api pytest services/api/tests -q` -- expected: all pass
- `uv run --project services/api pytest eval/test_synthetic.py -q` -- expected: still 41 pass
