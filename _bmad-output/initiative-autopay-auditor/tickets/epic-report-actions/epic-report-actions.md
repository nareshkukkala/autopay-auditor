---
type: epic
title: "Report and guided actions"
parent: initiative-autopay-auditor
covers: [E04, CAP-4]
okrs: [OKR-7, OKR-8, OKR-9, OKR-10, OKR-11]
invariants: [INV-3, INV-8, INV-10, INV-12]
sources:
  - _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
after: []
refined: false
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

- Open question: UX for the report and Actions screens; offer Sally (ux-epic) in a fresh chat at E04 inception.
