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
refined: true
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
| OKR-8 | Median yearly ₹ marked Cancel or Dispute | none | ₹1,000 | ₹2,500 | ₹4,200 | Analytics, weekly | S1 |

## Invariants

- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-8 — Session deletion:** IF the user has not opted in to save, THEN the Python service shall delete uploaded files and transactions at session end.

## Requirements

- **E05-REQ-01 (OKR-8) — Summary PDF:** WHEN the user asks for the savings summary and items hold Cancel or Dispute, the API shall return a one-page PDF listing each such item's merchant, channel, Action, monthly cost and yearly cost.
- **E05-REQ-02 — Matches the report:** The PDF shall show a yearly total equal to the `savings_yearly` the report shows, taken from the same API code.
- **E05-REQ-03 — Nothing marked:** IF no item holds Cancel or Dispute, THEN the API shall refuse the summary with `nothing_marked` and the web app shall disable the download and say to mark an item first.
- **E05-REQ-04 (INV-8) — Nothing stored:** The API shall build the PDF in memory, keep the Session open after the download, and print no raw narration or account number.
- **E05-REQ-05 — One page:** IF more than 12 items hold Cancel or Dispute, THEN the PDF shall list the top 12 by yearly cost and one line for the rest, computed by the API.
- **E05-REQ-06 (OKR-8) — Event:** WHEN the summary is downloaded, the service shall write one count-only log line holding the number of items and no name, amount or narration.
- **E05-REQ-07 (INV-12) — Honest labels:** The PDF shall mark Dispute items as awaiting the bank's decision and state that it is an estimate from the user's statements and not financial advice.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | A user downloads a one-page savings summary that matches the report | E05-REQ-01, 02, 03, 04, 05, 06, 07 | INV-3, INV-8, INV-12 | OKR-8 |

## Done when

- The PDF shows the yearly savings from items marked Cancel or Dispute, equal to the report's savings bar.
- The Session stays open after export and still ends on Delete my data, tab close or 30 minutes idle (spine AD-3).

## Boundaries

- Non-goal: shareable savings card beyond the PDF (growth, later).

## References

- parent — _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md, section Capabilities
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map (E05 saved notes)

## Notes

- Decision: 2026-12-09 — The PDF lists items marked Cancel or Dispute and its total equals the report's savings bar, not Cancel alone. The epic's earlier wording said Cancel only; corrected (user's call).
- Decision: 2026-12-09 — Export does not delete the Session. The user may export and then keep working on a Dispute; the Session still ends on Delete my data, tab close or 30 minutes idle. Source conflict resolved: spine AD-3 and this epic said "after report export"; both now say otherwise (user's call).
- Decision: 2026-12-09 — The API builds the PDF with reportlab in the report module, so no number is formed in the browser (AD-11); reportlab moves from a dev to a runtime dependency. Winston's `arch-epic` is not run: one endpoint, no new storage.
- Decision: 2026-12-09 — Sally's `ux-epic` is not run: the screen change is one download button on the report and the PDF is a plain one-page list in DESIGN.md's colours. Reopen if the user wants a designed, shareable page (non-goal now).
- Assumption: The PDF names items as the report does, with "Possibly" before a merchant the report is unsure of, and shows no raw narration because narrations can hold account references.
- Parked: a shareable savings card beyond the PDF (growth, later).
