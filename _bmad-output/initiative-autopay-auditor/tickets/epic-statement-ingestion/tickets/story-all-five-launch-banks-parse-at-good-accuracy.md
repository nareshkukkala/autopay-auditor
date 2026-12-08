---
id: 2
type: story
title: "All five launch banks parse at Good accuracy"
parent: epic-statement-ingestion
covers: [E02-REQ-06, E02-REQ-08, E02-REQ-14]
okrs: [OKR-1]
invariants: [INV-3]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md]
after: [1, '1.2']
refined: true
hitl: false
risk: high
---

# All five launch banks parse at Good accuracy

## Description

SBI, ICICI, Axis and Union Bank parsers join HDFC so every launch bank reaches 99% on the golden set, and unknown layouts get a clear error. The harness from golden-set story 2 proves it.

## Requirements

- **E02-REQ-06 — SBI, ICICI, Axis, Union PDFs:** WHEN an SBI, ICICI Bank, Axis Bank or Union Bank of India PDF arrives, the API shall return its transactions.
- **E02-REQ-06 — Bank detection:** WHEN a statement arrives, the API shall select the one bank parser whose detect check matches.
- **E02-REQ-06 — CSV for all banks:** WHEN a CSV export from any launch bank arrives, the API shall return its transactions in the Transaction shape.
- **E02-REQ-08 — Unsupported layout:** IF no bank parser matches a statement, THEN the API shall return error `unsupported_format` naming the five launch banks.
- **E02-REQ-14 (OKR-1) — Accuracy gate:** WHEN the golden-set harness runs, each launch bank's parser shall reach 99% correct date and amount.

## Invariants & Boundaries

- Binding invariants: `INV-3` (code writes every number)
- Must not change: the HDFC parser's accuracy from ingestion story 1; the parser plugin interface (spine AD-9).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-06 | Synthetic PDF and CSV for each of sbi, icici, axis, union | Transactions equal labels | Harness + API test |
| E02-REQ-08 | PDF from an unlisted layout | `unsupported_format` listing five banks | Negative API test |
| E02-REQ-14 | `pytest eval/` | OKR-1 ≥ 99% for all five banks | Harness |

Verify: Run `pytest eval/` and see OKR-1 at 99% or higher for HDFC, SBI, ICICI, Axis and Union.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/epic-statement-ingestion.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-9)

## Notes

- Parked: LLM fallback parser for unknown layouts (epic Notes).
