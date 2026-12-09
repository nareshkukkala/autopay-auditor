---
type: epic
title: "Recurring detection and naming"
parent: initiative-autopay-auditor
covers: [E03, CAP-3]
okrs: [OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7, OKR-8, OKR-10]
invariants: [INV-3, INV-4, INV-5, INV-6, INV-9, INV-10]
sources:
  - _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - input/PRD AutoPay Auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
after: []
refined: true
risk: high
---

# Recurring detection and naming

## Description

Parsed transactions become recurring items with channel, frequency, flags, monthly and yearly cost, and Claude-written merchant names, categories and explanations from masked narrations. See the [initiative](../../initiative-autopay-auditor.md) and the [PRD Epic map](../../prd-autopay-auditor.md#epic-map).

## Outcome

Users get a complete, exact list of recurring debits they can understand, with recall (OKR-2) and naming (OKR-5) at Good.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-2 | Recurring recall | none | 92% | 95% | 98% | Golden-set harness | S1 |
| OKR-3 | Recurring precision | none | 85% | 90% | 95% | Golden-set harness | S1 |
| OKR-4 | Channel accuracy | none | 85% | 90% | 97% | Golden-set harness | S1 |
| OKR-5 | Merchant naming | none | 80% | 85% | 92% | Harness, `llm` marker | S3 |
| OKR-6 | Flag accuracy | none | 80% | 85% | 92% | Golden-set harness | S2, S3 |
| OKR-7 | Explanation quality, 1–5 | none | 3.5 | 4.0 | 4.5 | Two reviewers | S3 |

## Invariants

- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-4 — LLM writes no numbers:** IF the Claude API output contains an amount or date, THEN the Python service shall discard that output field.
- **INV-5 — Masked LLM input:** The Python service shall send only masked narrations to the Claude API.
- **INV-6 — Masking scope:** IF a narration holds an account number, name, balance or UPI ID, THEN the Python service shall mask that value before any Claude API call.
- **INV-9 — No training use:** The Python service shall not send statement data to any training dataset.
- **INV-10 — Ask, don't guess:** IF merchant confidence is low, THEN the report shall show an "Is this yours?" prompt.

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
- **E03-REQ-10 — Price increase:** WHEN an item's latest amount exceeds the previous cycle's amount by more than 5%, the API shall raise `price_increase` with both amounts.
- **E03-REQ-11 — Duplicate:** WHEN an item has two debits within one cycle, the API shall raise `duplicate` naming both dates.
- **E03-REQ-12 — Possibly unused:** WHEN an item's debit follows a gap of two or more cycles, the API shall raise `possibly_unused` naming the gap.
- **E03-REQ-13 (OKR-6) — Flag gate:** WHEN the harness runs, it shall score raised flags against the golden labels.
- **E03-REQ-14 — Mask first:** The API shall replace digit runs of four or more, UPI handles and the account holder name in every narration before any Claude request.
- **E03-REQ-15 — Enrich:** WHEN narrations are masked, the API shall request merchant name, category, explanation and merchant confidence from Claude for each item.
- **E03-REQ-16 — Numbers stripped:** IF a Claude text field contains an amount or date, THEN the API shall replace that field with a template built from code values.
- **E03-REQ-17 — Fallback:** IF a Claude request times out, fails or returns invalid output, THEN the API shall show the raw narration with low confidence.
- **E03-REQ-18 — Unrecognised:** IF an item's merchant confidence is low, THEN the API shall raise `unrecognised` and mark the item for an Is this yours prompt.
- **E03-REQ-19 — Spend limits:** The API shall make at most five Claude requests per Session, batch up to 25 items per request, and allow 20 seconds and one retry.
- **E03-REQ-20 (OKR-5) — Naming gate:** WHEN the harness runs with the `llm` marker, it shall score merchant naming against the golden labels.
- **E03-REQ-21 (OKR-7) — Explanation gate:** WHEN the harness runs with the `llm` marker, it shall collect explanations for two-reviewer rating.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | A Session's transactions become recurring items with channel and cost, scored by the harness | E03-REQ-01, 02, 03, 04, 05, 06, 07, 08, 09 | INV-3, INV-9 | OKR-2, OKR-3, OKR-4, OKR-8 |
| **S2** | Items carry the price-increase, duplicate and possibly-unused flags, scored by the harness | E03-REQ-10, 11, 12, 13 | INV-3 | OKR-6 |
| **S3** | Masked narrations get Claude names, categories and explanations, with fallbacks and the unrecognised flag | E03-REQ-14, 15, 16, 17, 18, 19, 20, 21 | INV-3, INV-4, INV-5, INV-6, INV-9, INV-10 | OKR-5, OKR-6, OKR-7 |

## Done when

- The golden-set harness scores OKR-2..OKR-6 at Good and OKR-7 at 4.0 or higher.
- A test proves every Claude API request holds only masked narrations (INV-5, INV-6).
- Report JSON follows the source PRD output schema with every amount and date from parsed transactions (INV-3, INV-4).

## Boundaries

- Non-goal: report screens and Actions (E04); PDF export (E05).
- Non-goal: business/personal split for freelancers.
- Touch point: Claude API — names, categories, explanations; owner: this epic.

## References

- parent — _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md, section Capabilities
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map (E03 saved notes)
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, section AI and probabilistic boundaries (AD-5, AD-6, AD-7)
- source — input/PRD AutoPay Auditor.md, sections Functional requirements and Flag categories

## Notes

- Decision: 2026-12-09 — No epic PRD needed: the source PRD requirements 3 to 7, the flag-rule table and the output schema settle behavior and failure paths.
- Decision: 2026-12-09 — A standing-instruction debit seen once counts as a yearly recurring item (recall first; the golden set labels the domain renewal).
- Decision: 2026-12-09 — Flags split by who knows: price increase, duplicate and possibly unused come from code here; unrecognised comes from Claude confidence in S3; user-marked unused and charged-after-cancel are raised in E04 from the user's input.
- Decision: 2026-12-09 — Yearly cost is the latest amount times debits per year (52, 12, 4, 1); monthly cost is yearly cost divided by 12, as in the source PRD example.
- Decision: 2026-12-09 — Claude is called only from S3; S1 and S2 are code only so the release gate can run without an API key.
- Parked: OKR-8 and OKR-10 are product metrics measured when users act on items (E04); E03 only supplies the yearly cost they sum.
- Parked: LLM fallback parser for unknown layouts (E02 Notes).
- Source conflict: E03-REQ-10 says the latest amount versus the previous cycle, but the golden label flags the November rise although December repeats 249. Story 3.2 flags a rise wherever it occurred. Correct the wording through spec.md or change the label.
