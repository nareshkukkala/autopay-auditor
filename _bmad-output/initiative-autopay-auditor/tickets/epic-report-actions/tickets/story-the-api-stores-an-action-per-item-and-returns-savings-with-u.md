---
id: 1
type: story
title: "The API stores an Action per item and returns savings, with user-driven flags"
parent: epic-report-actions
covers: [E04-REQ-08, E04-REQ-09, E04-REQ-11, E04-REQ-13, E04-REQ-17]
okrs: [OKR-8, OKR-10]
invariants: [INV-3, INV-8]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md, services/api/autopay/api/app.py, services/api/autopay/api/sessions.py, services/api/autopay/detect.py]
after: ['3.2']
refined: true
hitl: false
risk: medium
---

# The API stores an Action per item and returns savings, with user-driven flags

## Description

Each recurring item gets a stable id and the API stores a Keep, Cancel or Dispute Action per item in the Session and returns the yearly savings of marked items. The user can mark an item unused or give a cancellation date, and the API raises the matching flag from parsed debits.

## Requirements

- **E04-REQ-08 — Mark unused:** WHEN the user marks an item unused, the API shall raise `possibly_unused` for that item.
- **E04-REQ-09 — Cancellation date:** WHEN the user gives a cancellation date, the API shall raise `charged_after_cancel` naming each parsed debit after that date.
- **E04-REQ-11 (OKR-8, OKR-9, OKR-10, OKR-11) — Events:** WHEN a measured step happens, the service shall write one count-only log line holding no narration, amount, name or merchant.
- **E04-REQ-13 (OKR-8) — Savings:** WHEN items hold Cancel or Dispute, the API shall return the yearly rupee total of those items.
- **E04-REQ-17 — Item id:** The API shall give each recurring item the stable id of its normalised merchant and channel.

## Invariants & Boundaries

- Binding invariants: `INV-3` (code writes every number), `INV-8` (session deletion: Actions, unused marks and dates die with the Session)
- Must not change: item grouping, cost and the three code flags from the E03 stories; the existing `GET /sessions/{id}/recurring` fields stay; Claude is not called by anything new here.
- Out of this story: every screen (stories 2 to 4); the content file; the on-device reminder; saving anything beyond the Session.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-17 | Fetch recurring items for the same statements twice, and with a Claude reply naming a merchant differently | Each item's `id` is identical across calls and sessions | API test |
| E04-REQ-13 | Post Cancel on streaming (yearly 2988.00) and Dispute on music | Savings total equals the sum of the two yearly costs as a 2-dp string; Keep adds nothing; clearing an Action removes it | API test |
| E04-REQ-08 | Post `unused: true` on the gym item with no flag | Item now carries `possibly_unused`; posting `unused: false` removes it | API test |
| E04-REQ-09 | Post a cancellation date before the last streaming debit; then a date after the last debit | First: `charged_after_cancel` with `detail` naming each later debit date and amount from parsed debits; second: no flag | API test |
| E04-REQ-11 | Post an Action, a mark and a date, then read the log | One line per step with event name and counts only; no narration, amount, name or merchant | Log capture test |
| INV-8 | Delete the Session after posting Actions | Actions, marks and dates are gone; a new Session starts empty | API test |

Verify: Run the API tests; then post Cancel on the streaming item and read the savings total.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/epic-report-actions.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-3, AD-4, AD-11 and Consistency conventions: item id, Action enum, Errors, Logging)
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#data-the-screens-need-from-the-api

## Notes

- Assumption: endpoints are `POST /sessions/{id}/items/{item_id}/action`, `/unused` and `/cancelled`, and `GET /sessions/{id}/recurring` returns `savings` and each item's `action`; the builder may reshape them if the spine conventions still hold (Winston not run).
- Assumption: `charged_after_cancel` is raised only for parsed debits dated after the cancellation date; a date later than every debit raises nothing.
- Assumption: events are one JSON log line per step via the existing counts-and-timings logger (`POST /events` with a fixed event name list; unknown names are refused).
