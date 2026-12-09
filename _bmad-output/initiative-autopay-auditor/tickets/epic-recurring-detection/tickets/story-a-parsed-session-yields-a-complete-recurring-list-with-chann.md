---
id: 1
type: story
title: "A parsed session yields a complete recurring list with channel and cost"
parent: epic-recurring-detection
covers: ['E03-REQ-01', 'E03-REQ-02', 'E03-REQ-03', 'E03-REQ-04', 'E03-REQ-05', 'E03-REQ-06', 'E03-REQ-07', 'E03-REQ-08', 'E03-REQ-09']
okrs: ['OKR-2', 'OKR-3', 'OKR-4', 'OKR-8']
invariants: ['INV-3', 'INV-9']
context: ['_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md', 'eval/golden/README.md']
after: ['2.2', '1.2']
refined: true
hitl: false
risk: high
---

# A parsed session yields a complete recurring list with channel and cost

## Description

The API turns a Session's parsed transactions into recurring items, each with channel, frequency and monthly and yearly cost, all computed by code. The harness replaces its pending recall, precision and channel lines with scores.

## Requirements

- **E03-REQ-01 — Group debits:** WHEN a Session holds parsed transactions, the API shall group debits into recurring items by normalised merchant, amount pattern and interval.
- **E03-REQ-02 — Intervals:** The API shall detect weekly, monthly, quarterly and yearly intervals between a recurring item's debits.
- **E03-REQ-03 — Varying amounts:** WHEN debits to one merchant repeat at a regular interval with changing amounts, the API shall group them as one item.
- **E03-REQ-04 — One-offs stay out:** IF a debit to a recurring merchant has no mandate narration and breaks the item's interval, THEN the API shall leave it out of the item.
- **E03-REQ-05 — Seen once:** WHEN a debit with a standing-instruction narration appears once, the API shall list it as a yearly recurring item.
- **E03-REQ-06 — Channel:** The API shall set each item's channel to `upi_autopay`, `card_si`, `nach_ecs` or `other` from its narrations.
- **E03-REQ-07 — Cost:** The API shall compute each item's yearly and monthly cost and the total from parsed amounts, as 2-dp Decimals.
- **E03-REQ-08 — Item output:** WHEN a client requests recurring items, the API shall return each item in the source PRD schema, with amounts and dates from parsed transactions.
- **E03-REQ-09 (OKR-2, OKR-3, OKR-4) — Detection gate:** WHEN the harness runs, it shall score recurring recall, precision and channel accuracy against the golden labels.

## Invariants & Boundaries

- Binding invariants: `INV-3` (code writes every number), `INV-9` (no training use)
- Must not change: the Transaction model, the parsers, and amounts as 2-dp strings with ISO dates (spine AD-4).
- Out of this story: flags (next story) and every Claude call; `name` fields hold the narration-derived merchant until the Claude story.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-01/02 | Synthetic statements for all five banks | Every labelled recurring item found with its labelled frequency | Harness |
| E03-REQ-03 | Utility debits with changing amounts | One monthly item | API test |
| E03-REQ-04 | One-off UPI payment to the streaming merchant | Not among the item's dates | API test |
| E03-REQ-05 | Yearly domain renewal seen once | One yearly item | API test |
| E03-REQ-06 | Each channel's narrations | Labelled channel per item | Harness |
| E03-REQ-07 | Streaming item 199 to 249 | Yearly cost 2988.00, monthly 249.00, total is the sum | API test |
| E03-REQ-08 | GET recurring on a parsed Session | Items in source schema, amounts as 2-dp strings | API test |
| E03-REQ-09 | `pytest eval/` | OKR-2, OKR-3, OKR-4 print as numbers; recall below Passable fails | Harness and negative test |

Verify: Upload the synthetic HDFC statement through the API, fetch its recurring items, and compare them with `eval/golden/hdfc/labels.json`; run `pytest eval/` and read OKR-2 to OKR-4.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-recurring-detection/epic-recurring-detection.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-4, AD-5, AD-10)
- source — input/PRD AutoPay Auditor.md, section Functional requirements (FR-3, FR-4, FR-7) and Output schema

## Notes

- Decision: 2026-12-09 — A standing-instruction debit seen once counts as a yearly item (recall first).
- Decision: 2026-12-09 — Yearly cost is the latest amount times debits per year (52, 12, 4, 1); monthly is yearly divided by 12.
- Risk is high because a missed mandate means unseen money leaving; the builder adds one check beyond the criteria: every debit of every labelled item appears in some returned item's dates.
