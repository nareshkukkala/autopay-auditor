---
title: 'A parsed session yields a complete recurring list with channel and cost'
type: feature
ticket: '1'
created: '2026-12-09'
status: built
baseline_revision: 'fe783002d8ea0c054b7799c3249d76c72a8653f3'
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

**Traces:** E03-REQ-01..09; OKR-2, OKR-3, OKR-4, OKR-8; INV-3, INV-9

**Problem:** Parsed transactions are not yet grouped into recurring items, so the harness cannot score recall, precision or channel accuracy and the API returns no recurring list.

**Approach:** A pure-code `detect` module groups mandate debits by merchant, infers frequency and channel, and computes costs as Decimals. `GET /sessions/{id}/recurring` serves the items; the harness runs detect on each parsed file and gates OKR-2, OKR-3 and OKR-4 at Passable.

## Boundaries & Constraints

**Always:** INV-3 every amount and date comes from parsed transactions; Decimal 2-dp strings and ISO dates (AD-4); INV-9 no statement data leaves the process; the narration formats of all five golden banks resolve to the labelled merchant.

**Never:** flags (story 3.2); any Claude call or masking (story 3.3); category, explanation, confidence values (stay null until 3.3); cancel steps and user actions (E04); changing the Transaction model or the parsers.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E03-REQ-01/02 | Five-bank golden set | Parsed transactions | Every labelled item, same merchant, frequency and date set | No error expected |
| E03-REQ-03 | Varying amount | Utility debits 1126.07..3175.16 | One monthly item | No error expected |
| E03-REQ-04 | One-off to a mandate merchant | 15 July UPI payment, no mandate marker | Not in the item's dates | Left out silently |
| E03-REQ-05 | Standing instruction seen once | One `SI` debit | One yearly item | No error expected |
| E03-REQ-06 | Channels | UPI mandate, card SI, NACH narrations | `upi_autopay`, `card_si`, `nach_ecs` | Unmatched narration is not an item |
| E03-REQ-07 | Cost | 199 to 249 monthly item | yearly 2988.00, monthly 249.00, totals sum items | No error expected |
| E03-REQ-08 | Fetch items | GET recurring on a parsed session | Source-schema items, 2-dp strings | Unknown session: 404 `session_not_found` |
| E03-REQ-09 | Harness | `pytest eval/` | OKR-2, 3, 4 print as numbers; any below Passable fails | Dropped item fails the run |

</frozen-after-approval>

## Code Map

- `services/api/autopay/models.py` -- add `RecurringItem` (reuse `Money`)
- `services/api/autopay/api/app.py` -- add GET route beside `get_session` (line ~90); same `ApiError` envelope
- `services/api/autopay/ingest/banks/_table.py` -- per-bank narration layouts; mirror its regex-per-bank style, do not edit
- `eval/harness.py` -- `grade_folder`/`gate`/`table`/`PENDING`; add detection scoring beside the OKR-1 code
- `eval/test_golden.py`, `eval/test_harness.py`, `eval/conftest.py` -- per-folder gate tests, negative tests, summary table
- `eval/golden/*/labels.json` -- ground truth `recurring` (merchant, channel, frequency, dates)

## Tasks & Acceptance

**Execution:**
- [x] `services/api/autopay/models.py` -- `RecurringItem` per source schema, null placeholders for later stories
- [x] `services/api/autopay/detect.py` -- mandate narration patterns for 5 banks and 3 channels; group by merchant; infer frequency; cost; totals
- [x] `services/api/autopay/api/app.py` -- `GET /sessions/{id}/recurring`
- [x] `services/api/tests/test_detect.py` -- unit tests for each matrix row, plus API test
- [x] `eval/harness.py` -- score recall, precision, channel; extend `gate`, `table`, drop OKR-2..4 from `PENDING`
- [x] `eval/test_golden.py`, `eval/test_harness.py` -- per-folder tests, negative test (dropped item fails)

**Acceptance Criteria:**
- E03-REQ-09 (OKR-2): WHEN recall is below its Passable band, the harness shall fail the run.
- E03-REQ-09 (OKR-3, OKR-4): WHEN precision or channel accuracy is below Passable, the harness shall fail the run.
- E03-REQ-07 (OKR-8): WHEN items exist, the API shall return a total yearly cost equal to the sum of item yearly costs.

## Implementation Notes

Implemented directly (no coding subagent). Files: `autopay/detect.py` (new), `models.py`, `api/app.py`, `eval/harness.py`, `conftest.py`, tests. Shortcuts: a non-mandate payee needs 3 debits at a regular interval to form an `other` item; gaps within 20% count as regular.

## Plan Change Log

## Review Triage Log

Quick review, 7 findings: 0 high, 5 medium, 1 low, 0 false, 1 rejected.

| Verdict | Route | Finding and evidence |
|---|---|---|
| low | patch | `frequency()` used relative error, frozen note says nearest by distance; switched to absolute distance. |
| medium | patch | Harness hit rule ignored frequency; matrix requires it. Added the frequency check and a negative test. |
| medium | patch | Harness deduplicated items by merchant, understating detected count; `detected` now counts the detector's items. |
| medium | patch | `gate()` did not include detection; it takes optional detections now. Stale thresholds comment fixed. |
| medium | patch | Thin per-bank coverage; added a five-bank exact-match test (PDF and CSV) and an empty-session test. |
| low | patch | Import order in `app.py`. |
| low | reject | Unreadable files leave detection pending; the OKR-1 `require_parser` gate already fails the run for all five banks. |

## Design Notes

- Candidates are debits whose narration matches a mandate layout. Non-mandate debits never join an item, which satisfies E03-REQ-04 without date tolerance. Non-mandate repeaters form `other` items only with 3 or more debits at a regular interval.
- Frequency is the nearest of 7, 30, 91, 365 days to the median gap; one debit means yearly.
- Yearly cost is latest amount times 52, 12, 4 or 1; monthly is yearly divided by 12, rounded to 2 dp.
- Harness hit rule: merchant and full date set equal the label. Channel accuracy is matched channels over labelled items.

## Verification

**Commands:**
- `uv run --project services/api pytest eval/ services/api/tests -q` -- expected: all pass; OKR-2, 3, 4 print as numbers at or above Good
