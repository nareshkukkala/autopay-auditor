---
id: 2
type: story
title: "Deterministic flags: price increase, duplicate and possibly unused"
parent: epic-recurring-detection
covers: ['E03-REQ-10', 'E03-REQ-11', 'E03-REQ-12', 'E03-REQ-13']
okrs: ['OKR-6']
invariants: ['INV-3']
context: ['_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md', 'eval/golden/README.md']
after: [1]
refined: true
hitl: false
risk: medium
---

# Deterministic flags: price increase, duplicate and possibly unused

## Description

Each recurring item carries the flags that code can raise from its own debits. The harness scores flag accuracy on the golden set.

## Requirements

- **E03-REQ-10 — Price increase:** WHEN an item's latest amount exceeds the previous cycle's amount by more than 5%, the API shall raise `price_increase` with both amounts.
- **E03-REQ-11 — Duplicate:** WHEN an item has two debits within one cycle, the API shall raise `duplicate` naming both dates.
- **E03-REQ-12 — Possibly unused:** WHEN an item's debit follows a gap of two or more cycles, the API shall raise `possibly_unused` naming the gap.
- **E03-REQ-13 (OKR-6) — Flag gate:** WHEN the harness runs, it shall score raised flags against the golden labels.

## Invariants & Boundaries

- Binding invariants: `INV-3` (code writes every number)
- Must not change: item grouping and cost from the previous story; flag types stay exactly `price_increase`, `duplicate`, `possibly_unused`.
- Out of this story: `unrecognised` (Claude story), user-marked unused and `charged_after_cancel` (report epic E04).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-10 | Streaming 199 then 249 | `price_increase` naming 199.00 and 249.00; 5% exactly raises none | API test |
| E03-REQ-11 | Music debits on 12 and 14 August | `duplicate` naming both dates | API test |
| E03-REQ-12 | Gym debits skip March to May | `possibly_unused` naming the gap | API test |
| E03-REQ-13 | `pytest eval/` | OKR-6 prints as a number | Harness |

Verify: Fetch recurring items for the synthetic statement and see exactly the labelled flags; run `pytest eval/` and read OKR-6.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-recurring-detection/epic-recurring-detection.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-4, AD-10)
- source — input/PRD AutoPay Auditor.md, section Flag categories

## Notes

- Decision: 2026-12-09 — Flag ownership split: code raises three here; Claude confidence raises `unrecognised`; E04 raises user-driven flags.
