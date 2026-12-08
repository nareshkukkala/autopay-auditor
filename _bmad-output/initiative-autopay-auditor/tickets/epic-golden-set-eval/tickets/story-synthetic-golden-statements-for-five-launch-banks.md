---
id: 1
type: story
title: "Synthetic golden statements for five launch banks"
parent: epic-golden-set-eval
covers: [E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05]
okrs: [OKR-1]
invariants: [INV-9]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md]
after: []
refined: true
hitl: false
risk: medium
---

# Synthetic golden statements for five launch banks

## Description

A generator writes realistic synthetic PDF, password-protected PDF and CSV statements with full labels for HDFC, SBI, ICICI, Axis and Union Bank. Parsers and the harness use it from Sprint 1.

## Requirements

- **E01-REQ-01 — Synthetic statements:** WHEN a developer runs the generator, the generator shall write one PDF and one CSV statement for each launch bank.
- **E01-REQ-01 — Bank layouts:** The generator shall reproduce each launch bank's column order, date format and narration style in its PDF.
- **E01-REQ-02 — Encrypted copies:** The generator shall write one password-protected copy of each launch bank's PDF, with the password in that bank's labels.
- **E01-REQ-03 — Hard cases:** The synthetic set shall include an annual subscription seen once, a varying utility bill, an EMI and a one-off payment to a recurring merchant.
- **E01-REQ-03 — Channels covered:** The synthetic set shall include UPI AutoPay, card standing instruction and NACH/ECS debits.
- **E01-REQ-04 — Transaction labels:** Each statement's labels file shall list every transaction with date, description, debit, credit and balance.
- **E01-REQ-04 — Recurring labels:** Each statement's labels file shall list every recurring item with merchant, channel, frequency and flags.
- **E01-REQ-05 — No real data:** The generator shall use only invented names, account numbers and UPI IDs.
- **E01-REQ-05 — Reproducible:** WHEN the generator runs twice with the same seed, the generator shall write identical labels.

## Invariants & Boundaries

- Binding invariants: `INV-9` (no training use)
- Must not change: the label format documented in `eval/golden/README.md` once ingestion story 1 consumes it.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | Run generator | `eval/golden/<bank>/` holds PDF, CSV, labels.json for hdfc, sbi, icici, axis, union | Pytest file check |
| E01-REQ-02 | Open encrypted PDF without, then with, the labelled password | Fails, then opens | Pytest with pikepdf |
| E01-REQ-03 | Read labels | Each hard case and each channel present across the set | Pytest label scan |
| E01-REQ-04 | Sum labelled debits and credits | Balances reconcile row by row | Pytest |
| E01-REQ-05 | Same seed twice | Identical labels; names match the invented list | Pytest |

Verify: Run `uv run eval/generate_synthetic.py`; open one encrypted PDF with its labelled password and see a realistic HDFC-style statement.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-golden-set-eval/epic-golden-set-eval.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-10), section Consistency conventions (bank codes, Channel and Flag values)
- source — input/PRD AutoPay Auditor.md, section AI eval plan

## Notes

- Assumption: Statement layouts are modelled from public descriptions of each bank's statement, not real statements.
