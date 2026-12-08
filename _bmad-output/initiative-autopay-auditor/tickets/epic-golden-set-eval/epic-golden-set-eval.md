---
type: epic
title: "Golden set and eval harness"
parent: initiative-autopay-auditor
covers: [E01, CAP-1]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7]
invariants: [INV-9, INV-11]
sources:
  - _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - input/PRD AutoPay Auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
after: []
refined: true
risk: high
---

# Golden set and eval harness

## Description

Labelled golden statements for the five launch banks and a pytest harness that scores every parser, rule and prompt change and blocks release below Passable. Sprint 1 uses synthetic statements; anonymised real statements replace them later. See the [initiative](../../initiative-autopay-auditor.md) and spine AD-10.

## Outcome

The team knows on every change whether numbers are trustworthy: one command prints OKR-1..OKR-7 scores and fails below Passable (INV-11).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Parsing accuracy | none | 98% | 99% | 99.8% | This harness | S2 |
| OKR-2 | Recurring recall | none | 92% | 95% | 98% | This harness (pending E03) | S2 |
| OKR-3 | Recurring precision | none | 85% | 90% | 95% | This harness (pending E03) | S2 |
| OKR-4 | Channel accuracy | none | 85% | 90% | 97% | This harness (pending E03) | S2 |
| OKR-5 | Merchant naming | none | 80% | 85% | 92% | This harness, `llm` marker (pending E03) | S2 |
| OKR-6 | Flag accuracy | none | 80% | 85% | 92% | This harness (pending E03) | S2 |
| OKR-7 | Explanation quality | none | 3.5 | 4.0 | 4.5 | Reviewer scores file, `llm` marker (pending E03) | S2 |

## Invariants

- **INV-9 — No training use:** The Python service shall not send statement data to any training dataset.
- **INV-11 — Release gate:** IF parsing accuracy (OKR-1) or recurring recall (OKR-2) falls below its Passable band, THEN the eval harness shall block the release.

## Requirements

- **E01-REQ-01 — Synthetic statements:** The generator shall produce labelled synthetic statements for each launch bank in PDF and CSV.
- **E01-REQ-02 — Encrypted copies:** The generator shall produce one or more password-protected PDFs per launch bank.
- **E01-REQ-03 — Hard cases:** The synthetic set shall include annual subscriptions, varying amounts, EMIs and one-off payments to a recurring merchant.
- **E01-REQ-04 — Labels:** Each golden statement shall carry labels for every transaction and every recurring item with merchant, channel, frequency and flags.
- **E01-REQ-05 — No real data:** The synthetic set shall contain no real names, account numbers or UPI IDs.
- **E01-REQ-06 — One command:** WHEN a developer runs the harness, the harness shall print OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6 and OKR-7 scores, marking unavailable ones pending.
- **E01-REQ-07 — Release gate:** IF OKR-1 or OKR-2 falls below its Passable band, THEN the harness shall fail the run.
- **E01-REQ-08 — One thresholds file:** The harness shall read every Passable and Good band from one thresholds file.
- **E01-REQ-09 — Real statements drop in:** WHEN anonymised real statements and labels are added to the golden folder, the harness shall grade them without code changes.
- **E01-REQ-10 — LLM marker:** The harness shall run merchant naming and explanation metrics only under the `llm` marker.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | A generator writes synthetic PDF, encrypted PDF and CSV statements with labels for five launch banks | E01-REQ-01, 02, 03, 04, 05 | INV-9 | OKR-1 |
| **S2** | One command grades parsing on the golden set, reports pending metrics, and fails below Passable | E01-REQ-06, 07, 08, 09, 10 | INV-11 | OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7 |

## Done when

- `uv run eval/generate_synthetic.py` writes statements and labels for all five launch banks, including encrypted PDFs.
- `pytest eval/` prints OKR-1 and lists OKR-2..OKR-7 as pending until E03 lands.
- Lowering a parser's output in a test makes `pytest eval/` fail (INV-11).

## Boundaries

- Non-goal: collecting real statements (user, before launch); detection metrics' implementation (E03 supplies the detector the harness calls).
- Touch point: ingest parsers — imported directly; owner: epic-statement-ingestion.

## References

- parent — _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md, section OKRs
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map (E01 saved notes)
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, section Invariants and decisions (AD-9, AD-10)
- source — input/PRD AutoPay Auditor.md, section AI eval plan

## Notes

- Decision: 2026-12-08 — Synthetic golden set for Sprint 1 (user choice); real anonymised statements replace it before launch.
- Decision: 2026-12-08 — No epic PRD needed: the source eval plan and spine AD-10 settle it.
