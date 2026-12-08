---
type: epic
title: "Recurring detection and naming"
parent: initiative-autopay-auditor
covers: [E03, CAP-3]
okrs: [OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7, OKR-8, OKR-10]
invariants: [INV-3, INV-4, INV-5, INV-6, INV-9, INV-10]
sources:
  - _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
after: []
refined: false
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
| OKR-2 | Recurring recall | none | 92% | 95% | 98% | Golden-set harness | set at inception |
| OKR-3 | Recurring precision | none | 85% | 90% | 95% | Golden-set harness | set at inception |
| OKR-4 | Channel accuracy | none | 85% | 90% | 97% | Golden-set harness | set at inception |
| OKR-5 | Merchant naming | none | 80% | 85% | 92% | Harness, `llm` marker | set at inception |
| OKR-6 | Flag accuracy | none | 80% | 85% | 92% | Golden-set harness | set at inception |
| OKR-7 | Explanation quality, 1–5 | none | 3.5 | 4.0 | 4.5 | Two reviewers | set at inception |

## Invariants

- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-4 — LLM writes no numbers:** IF the Claude API output contains an amount or date, THEN the Python service shall discard that output field.
- **INV-5 — Masked LLM input:** The Python service shall send only masked narrations to the Claude API.
- **INV-6 — Masking scope:** IF a narration holds an account number, name, balance or UPI ID, THEN the Python service shall mask that value before any Claude API call.
- **INV-9 — No training use:** The Python service shall not send statement data to any training dataset.
- **INV-10 — Ask, don't guess:** IF merchant confidence is low, THEN the report shall show an "Is this yours?" prompt.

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
