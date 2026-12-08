---
type: epic
title: "Savings summary export"
parent: initiative-autopay-auditor
covers: [E05, CAP-5]
okrs: [OKR-8]
invariants: [INV-3, INV-8]
sources:
  - _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
after: []
refined: false
risk: low
---

# Savings summary export

## Description

A user downloads a one-page savings summary PDF of the items marked Cancel or Dispute. See the [PRD Epic map](../../prd-autopay-auditor.md#epic-map).

## Outcome

Users leave with a record of what they will save, matching the report exactly (INV-3).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-8 | Median yearly ₹ marked Cancel or Dispute | none | ₹1,000 | ₹2,500 | ₹4,200 | Analytics, weekly | set at inception |

## Invariants

- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-8 — Session deletion:** IF the user has not opted in to save, THEN the Python service shall delete uploaded files and transactions at session end.

## Done when

- The PDF shows the yearly savings from items marked Cancel, equal to the report's total.
- The Session is deleted after export (spine AD-3).

## Boundaries

- Non-goal: shareable savings card beyond the PDF (growth, later).

## References

- parent — _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md, section Capabilities
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map (E05 saved notes)
