---
title: 'The API stores an Action per item and returns savings, with user-driven flags'
type: feature
ticket: '1'
created: '2026-12-09'
status: built
baseline_revision: '90a2e39'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-08, E04-REQ-09, E04-REQ-11, E04-REQ-13, E04-REQ-17; OKR-8, OKR-10; INV-3, INV-8

**Problem:** The report screens have no API for the user's choices: items have no stable id, nothing stores Keep, Cancel or Dispute, no savings total exists, and user-marked unused and a cancellation date raise no flags.

**Approach:** Each item gets a stable id from its extracted merchant and channel. The Session stores the Action, unused mark and cancellation date per item. Posts return the full recurring payload with `savings_yearly`, a user-driven `possibly_unused`, and `charged_after_cancel` naming parsed debits after the date. Count-only event log lines are written, and a web events endpoint accepts a fixed allowlist.

## Boundaries & Constraints

**Always:** INV-3 every amount and date in a flag or total comes from parsed transactions; INV-8 user input lives only in the Session.

**Never:** any screen (stories 4.2 to 4.4); the content file; Claude calls for new work; changing item grouping, cost or the three code flags.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-17 | Id stability | Same statements twice, with or without Claude names | Identical ids | No error expected |
| E04-REQ-13 | Savings | Cancel one item, Dispute another, Keep a third | Sum of the first two yearly costs; clearing removes it | Unknown action 422; unknown item 404 `item_not_found` |
| E04-REQ-08 | Unused | `unused: true` on an unflagged item | `possibly_unused` added; false removes it; no duplicate flag | Unknown item 404 |
| E04-REQ-09 | Date | Date before last debit; date after last debit | Flag naming later debits; none | Bad date 422 |
| E04-REQ-11 | Events | Action, mark, date, web event | Count-only lines; no narration, merchant, per-debit amount or session id | Unknown event, field or free text 422, nothing logged |
| INV-8 | Delete | Delete the Session | Actions, marks and dates gone | No error expected |

</frozen-after-approval>

## Implementation Notes

Oneshot, about 120 lines across models, detect, sessions and app, plus `tests/test_actions.py`. The user overlay is applied on a copy so the enrichment cache stays free of user input. Posts return the whole payload so the web app re-renders from one source (AD-11). `action_value_marked` logs the savings aggregate, which conflicts with the wording "no amount" in E04-REQ-11; the aggregate is needed to measure OKR-8 and holds no per-debit amount. Raised with the user in the closing message.

## Plan Change Log

## Review Triage Log

Quick review, 10 findings: 0 high, 5 medium, 2 low patched, 3 deferred or rejected.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | `/events` logged any short alphanumeric value (a merchant name could pass). Every field now has a fixed value set; tests send a merchant-like word, a wrong-case bank and an out-of-range step. |
| medium | patch | `/events` raised 500 on an unhashable `event`. Name must be a string in the allowlist; tests send list, dict and int. |
| medium | patch | Item ids lower-cased the merchant while detect groups case-sensitively, so NETFLIX and Netflix shared an id. The id now hashes detect's exact grouping key; a test proves the two differ. |
| medium | patch | `CancelledBody` and `UnusedBody` accepted `0`, datetime strings, `"yes"` and `1`. Date is an ISO string parsed in the route and the flag is `StrictBool`; tests cover each. |
| medium | patch | A user-input post could trigger Claude enrichment and spend budget. Posts build from cache and fallbacks (`ask=False`); a counting client proves zero calls. |
| low | patch | `action_value_marked` fired on Keep, clears and repeats. It now fires only when the savings value changes. |
| low | patch | No test for ids with a renamed Claude item. Added. |
| medium | defer | The log carries no report key, so OKR-8 (median per report) and OKR-10 (share of reports) cannot be derived from lines alone. Needs a rule such as last value per report or a report-end line; recorded in deferred work. |
| low | reject | One-item savings equals that item's yearly cost. The aggregate is needed to measure OKR-8; noted on the epic. |
| low | reject | Mutations and `_known_item` run outside `enrich_lock`; the races are benign (single-key dict writes) and detect is pure. `/events` has no rate limit, which the MVP accepts; recorded in deferred work. |

## Verification

**Commands:**
- `uv run --project services/api pytest eval/ services/api/tests -q` -- expected: all pass
