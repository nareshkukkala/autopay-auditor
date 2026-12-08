---
id: 2
type: story
title: "One command grades parsing and gates release"
parent: epic-golden-set-eval
covers: [E01-REQ-06, E01-REQ-07, E01-REQ-08, E01-REQ-09, E01-REQ-10]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7]
invariants: [INV-11]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md]
after: ['2.1']
refined: true
hitl: false
risk: medium
---

# One command grades parsing and gates release

## Description

pytest eval/ grades the parsers against the golden set, prints OKR scores with detection metrics marked pending, and fails below Passable. It relies on the Transaction model from ingestion story 1.

## Requirements

- **E01-REQ-06 — One command:** WHEN a developer runs `pytest eval/`, the harness shall print OKR-1 parsing accuracy per launch bank and overall.
- **E01-REQ-06 — Pending metrics:** WHILE no detector exists, the harness shall print OKR-2, OKR-3, OKR-4, OKR-5, OKR-6 and OKR-7 as pending.
- **E01-REQ-06 (OKR-1) — Accuracy rule:** The harness shall count a transaction correct only when its date and amount both equal the label.
- **E01-REQ-07 — Release gate:** IF OKR-1 or OKR-2 falls below its Passable band, THEN the harness shall fail the run.
- **E01-REQ-07 — Good warning:** IF a metric sits between Passable and Good, THEN the harness shall print a warning without failing.
- **E01-REQ-08 — Thresholds file:** The harness shall read every Passable and Good band from `eval/thresholds.toml`.
- **E01-REQ-09 — Drop-in statements:** WHEN a new statement folder with labels appears under `eval/golden/`, the harness shall grade it without code changes.
- **E01-REQ-10 — LLM marker:** The harness shall run OKR-5 and OKR-7 tests only when pytest selects the `llm` marker.

## Invariants & Boundaries

- Binding invariants: `INV-11` (release gate)
- Must not change: parser modules; the harness imports them directly (spine AD-10) and never over HTTP.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-06 | `pytest eval/` on the synthetic set | Table of OKR-1 per bank; OKR-2..OKR-7 pending | Run |
| E01-REQ-07 | Parser patched to drop 3% of rows | Run fails naming OKR-1 and the bank | Negative test |
| E01-REQ-08 | Raise OKR-1 Passable to 100% in thresholds | Run fails | Config test |
| E01-REQ-09 | Copy a bank folder under a new name | New folder appears in the score table | Run |
| E01-REQ-10 | `pytest eval/` vs `pytest eval/ -m llm` | LLM tests skipped vs selected | Run |

Verify: Run `pytest eval/` and read the OKR table; break one parser and watch the run fail.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-golden-set-eval/epic-golden-set-eval.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-9, AD-10)
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section OKRs
