---
title: 'Deterministic flags: price increase, duplicate and possibly unused'
type: feature
ticket: '2'
created: '2026-12-09'
status: built
baseline_revision: 'e39e66f'
route: oneshot
route_source: auto
risk: medium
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

**Traces:** E03-REQ-10, E03-REQ-11, E03-REQ-12, E03-REQ-13; OKR-6; INV-3

**Problem:** Recurring items carry no flags, so the report cannot warn about price rises, double debits or revived mandates and the harness cannot score OKR-6.

**Approach:** Code raises `price_increase` (latest above the previous cycle by more than 5%), `duplicate` (two debits in one cycle) and `possibly_unused` (a debit after a gap of two or more cycles) from each item's own debits, naming amounts and dates from the parsed rows. The harness scores flag accuracy and gates it at Passable.

## Boundaries & Constraints

**Always:** INV-3 every amount and date in a flag detail comes from parsed transactions; flag types are exactly `price_increase`, `duplicate`, `possibly_unused`.

**Never:** `unrecognised` (story 3.3); user-marked unused and `charged_after_cancel` (E04); any Claude call; changing grouping, frequency or cost.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E03-REQ-10 | Price rise | Monthly 199, 199, 249 | `price_increase` naming 199.00 and 249.00 | No error expected |
| E03-REQ-10 | Exactly 5% | 200 then 210 | No flag | No error expected |
| E03-REQ-10 | Varying utility | Amounts differ every cycle | No flag | No error expected |
| E03-REQ-11 | Double debit | Debits on 12 and 14 August | `duplicate` naming both dates | No error expected |
| E03-REQ-12 | Revived mandate | Debits Feb then June | `possibly_unused` naming the gap | No error expected |
| E03-REQ-12 | One skipped cycle | Debits 30 days apart, one missing | No flag | No error expected |
| E03-REQ-13 | Harness | `pytest eval/` | OKR-6 prints as a number; below Passable fails | Missing flag fails the run |

</frozen-after-approval>

## Implementation Notes

Oneshot: about 60 lines in one module plus harness scoring; the plan is short because the story is one function and its scoring. Price rise needs the two cycles before the latest debit to match, so utilities with changing amounts raise no flag (the golden set labels none). The harness scores only the three code-raised flag types until story 3.3 adds `unrecognised`. Deviation from the frozen wording "latest above the previous cycle": a rise above 5% is flagged wherever it occurred in the item's history, because the golden label flags the November rise although December repeats 249. The matrix rows still hold. Duplicate is a gap under half a cycle; revived mandate is a gap of at least 2.5 cycle lengths (two missed cycles; one missed monthly cycle is 59-62 days).

## Plan Change Log

- Price increase is flagged wherever the rise occurred, not only on the latest cycle, to match the golden label (November rise, December repeats 249). Matrix rows unchanged. Raised with the user at presentation.

## Review Triage Log

Quick review, 7 findings: 0 high, 2 medium, 1 low, 4 rejected or deferred.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | `>= 2 * cycle` flags one skipped monthly cycle in 31-day months (61 and 62 days). Threshold now 2.5 cycles; tests cover 61 and 62 days. |
| low | patch | Flag test read only the PDFs; now both PDF and CSV. |
| medium | defer | Frequency is inferred from all gaps, so with only two or three debits around a long gap the cycle is misread and no flag is raised. Needs 3 or more regular debits before the gap. Recorded in deferred work. |
| low | reject | Price-rise confirmation rule leaves 1000, 1500, 1600 unflagged and 199, 199, 249, 199 flagged. Deliberate: a plan change must hold for a cycle so varying bills raise nothing. |
| low | reject | A double debit at a different amount is not compared for price; rare, and out of this story's three rules. |
| low | reject | Harness grades flag types, not detail text; INV-3 for details is covered by unit tests. |
| low | reject | An empty-label folder scoring 0 matches the existing OKR-2 and OKR-4 behaviour. |

## Verification

**Commands:**
- `uv run --project services/api pytest eval/ services/api/tests -q` -- expected: all pass; OKR-6 prints as a number at or above Good
