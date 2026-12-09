---
type: epic
title: "Report and guided actions"
parent: initiative-autopay-auditor
covers: [E04, CAP-4]
okrs: [OKR-7, OKR-8, OKR-9, OKR-10, OKR-11]
invariants: [INV-3, INV-8, INV-10, INV-12]
sources:
  - _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - input/PRD AutoPay Auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/ux-epic-report-actions.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md
after: []
refined: true
risk: medium
---

# Report and guided actions

## Description

A user reads the report and marks each item Keep, Cancel or Dispute, gets channel-specific cancellation steps and a dispute draft with dates, amounts and references. See the [PRD Epic map](../../prd-autopay-auditor.md#epic-map).

## Outcome

Users act on what the audit finds: reports with a Cancel or Dispute reach OKR-10 Good (60%).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-8 | Median yearly ₹ marked Cancel or Dispute | none | ₹1,000 | ₹2,500 | ₹4,200 | Analytics, weekly | set at inception |
| OKR-9 | Visitors who reach the report | none | 15% | 25% | 40% | Analytics, weekly | set at inception |
| OKR-10 | Reports with one or more Cancel or Dispute | none | 40% | 60% | 75% | Analytics, weekly | set at inception |
| OKR-11 | Confirmed cancellations (7-day prompt) | none | 30% | 50% | 70% | Analytics, weekly | set at inception |

## Invariants

- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-8 — Session deletion:** IF the user has not opted in to save, THEN the Python service shall delete uploaded files and transactions at session end.
- **INV-10 — Ask, don't guess:** IF merchant confidence is low, THEN the report shall show an "Is this yours?" prompt.
- **INV-12 — Dispute is not legal advice:** The report shall show that the bank decides each dispute, with a link to the bank's grievance process.

## Requirements

- **E04-REQ-01 — Report:** WHEN a Session holds recurring items, the web app shall show a report with each item's merchant, raw narration, channel, frequency, yearly cost and flags.
- **E04-REQ-02 (OKR-10) — Action:** WHEN the user chooses Keep, Cancel or Dispute for an item, the web app shall post that Action to the API.
- **E04-REQ-03 — Cancel steps:** WHEN the user chooses Cancel, the web app shall show numbered steps for the item's channel, each with a feedback button.
- **E04-REQ-04 — Dispute draft:** WHEN the user chooses Dispute, the web app shall show an editable bank message holding the item's narration, dates and amounts.
- **E04-REQ-05 — Is this yours:** IF an item's `is_this_yours` is true, THEN the web app shall show an Is this yours prompt with Yes, No and Not sure.
- **E04-REQ-06 — Anything missing:** The web app shall show an Anything missing prompt on every report, including an empty one.
- **E04-REQ-07 (OKR-11) — Seven-day follow-up:** WHEN seven days have passed since the user marked Cancel, the web app shall ask on the next visit whether the cancellation worked.
- **E04-REQ-08 — Mark unused:** WHEN the user marks an item unused, the API shall raise `possibly_unused` for that item.
- **E04-REQ-09 — Cancellation date:** WHEN the user gives a cancellation date, the API shall raise `charged_after_cancel` naming each parsed debit after that date.
- **E04-REQ-10 — Totals from the API:** The web app shall render totals and savings exactly as the API returns them, summing no amounts.
- **E04-REQ-11 (OKR-8, OKR-9, OKR-10, OKR-11) — Events:** WHEN a measured step happens, the service shall write one count-only log line holding no narration, amount, name or merchant.
- **E04-REQ-12 — Session ended:** IF an API call returns `session_not_found` or `consent_required`, THEN the web app shall show the Session ended screen.
- **E04-REQ-13 (OKR-8) — Savings:** WHEN items hold Cancel or Dispute, the API shall return the yearly rupee total of those items.
- **E04-REQ-14 — Bank decides:** The Dispute draft shall show above the message that the bank decides, with a link to the bank's grievance page.
- **E04-REQ-15 — Content file:** The web app shall read cancellation steps, dispute wording and grievance links from one editable content file.
- **E04-REQ-16 — Reminder on device:** The web app shall keep only item key, merchant name, channel and dates on the device for follow-up and never amounts or narrations.
- **E04-REQ-17 — Item id:** The API shall give each recurring item the stable id of its normalised merchant and channel.
- **E04-REQ-18 — Reload warning:** The report shall tell the user that Keep, Cancel and Dispute choices are lost when the page reloads.
- **E04-REQ-19 (OKR-7) — Explanation:** WHEN the user opens an item, the web app shall show the API's plain-language explanation beside the raw narration.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | The API stores an Action per item and returns savings, with the user-marked unused and charged-after-cancel flags and count-only event lines | E04-REQ-08, 09, 11, 13, 17 | INV-3, INV-8 | OKR-8, OKR-10 |
| **S2** | A user reads the report and marks Keep, Cancel or Dispute, answers Is this yours, and sees what may be missing | E04-REQ-01, 02, 05, 06, 10, 11, 12, 18, 19 | INV-3, INV-8, INV-10 | OKR-7, OKR-8, OKR-9, OKR-10 |
| **S3** | A user gets cancellation steps and a dispute draft with the bank-decides note | E04-REQ-03, 04, 09, 11, 14, 15 | INV-3, INV-12 | OKR-10 |
| **S4** | A user is asked seven days later whether the cancellation worked, from records kept on the device | E04-REQ-07, 11, 16 | INV-3, INV-8 | OKR-11 |

## Done when

- A user completes the audit-and-cancel and dispute-a-duplicate journeys on a demo statement in a phone browser.
- The web app renders totals only from API responses (spine AD-11).
- Analytics record OKR-8..OKR-11 events.

## Boundaries

- Non-goal: cancelling mandates for the user; Postgres saved reports.
- Touch point: bank grievance pages — outbound link; owner: this epic.

## References

- parent — _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md, section Capabilities
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map (E04 saved notes)
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, section Invariants and decisions (AD-3, AD-11)

## Notes

- Decision: 2026-12-09 — UX comes first: Sally (`bmad-agent-ux-designer`, `ux-epic`) designs the report and Actions screens in a fresh chat before E04 is sliced. Declined: plain layout like the upload page.
- Decision: 2026-12-09 — Sally's `ux-epic` settled the screens, states and copy; Sofia adopted her `E04-REQ-01..12` and added 13 to 18 for rules her spine states in prose.
- Decision: 2026-12-09 — The 7-day follow-through (OKR-11) is an on-device reminder: the browser keeps the cancelled item names and dates in local storage and asks on the next visit after 7 days whether each cancellation worked. The service stores nothing for it.
- Decision: 2026-12-09 — Sofia drafts the first cancellation steps (per channel, in an editable content file) and the dispute template with the bank-decides note; the user reviews them for accuracy before launch.
- Decision: 2026-12-09 — The user-driven flags move here from E03: user-marked unused raises `possibly_unused`, and a user-given cancellation date raises `charged_after_cancel` for parsed debits after that date. The API computes both from parsed transactions (INV-3).
- Parked: analytics events for OKR-8..OKR-11 are count-only log lines, as for OKR-9; no analytics store in the MVP.
- Decision: 2026-12-09 — The 7-day reminder switch starts on. The record holds item key, merchant name, channel and dates on the device only, and the user can switch it off per item (resolves Sally's OQ-2).
- Decision: 2026-12-09 — A reload loses the report and every choice, as the Session ends on page hide (INV-8). The report says so (E04-REQ-18); no session-through-reload change (resolves Sally's OQ-3).
- Decision: 2026-12-09 — Sofia drafted `apps/web/content/guidance.json`: steps for UPI AutoPay (Google Pay, PhonePe, Paytm), card standing instructions, bank mandates and other, plus the dispute template and bank-decides note. All grievance links are null on purpose, so the app shows "Find your bank's grievance page" until the user supplies verified links. The user reviews every step before launch.
- Decision: 2026-12-09 — Winston's `arch-epic` is not run. The spine already fixes item ids, enums, Action values and bank codes; story 1 shapes the few new endpoints against those conventions. Re-open if the endpoints grow past action, unused, cancellation date and savings.
- Assumption: Each Action, unused mark and cancellation date lives in the Session and is lost with it. An Is this yours answer lives in the browser only, because the item stays flagged on the API (Sally's OQ-5).
- Assumption: The item id from the spine (hash of normalised merchant and channel) stays stable between sessions when Claude names a merchant differently, because it uses the extracted merchant, not the Claude name (Sally's OQ-6); story 1 proves it.
- Open question: Is each cancellation step, dispute paragraph and bank grievance link accurate? Owner: the user, before launch, by reviewing `apps/web/content/guidance.json` (Sally's OQ-4). It does not block building.
- Open question: Are the OKR-8..OKR-11 bands right? Owner: the user, before launch (PRD OQ-2). It does not block building.
