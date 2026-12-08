---
type: epic
title: "Statement ingestion"
parent: initiative-autopay-auditor
covers: [E02, CAP-2, CAP-6]
okrs: [OKR-1, OKR-9]
invariants: [INV-1, INV-2, INV-3, INV-7, INV-8, INV-9]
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

# Statement ingestion

## Description

A consenting user uploads up to 12 statements; password-protected PDFs unlock in the browser; the Python service returns exact transactions for HDFC Bank, SBI, ICICI Bank, Axis Bank and Union Bank of India, and deletes them at session end. See the [initiative](../../initiative-autopay-auditor.md) and the [architecture spine](../../arch-spine-autopay-auditor.md).

## Outcome

Users get every transaction from their statements with correct date and amount at OKR-1 Good (99%), without the PDF password leaving their device.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Parsing accuracy | none | 98% | 99% | 99.8% | Golden-set harness, every change | S1, S2 |
| OKR-9 | Visitors who upload and reach the report | none | 15% | 25% | 40% | Count-only activation event, weekly | S1 |

## Invariants

- **INV-1 — Password stays on device:** The web app shall unlock password-protected PDFs in the browser.
- **INV-2 — No password on server:** IF a request carries a PDF password, THEN the Python service shall reject the request.
- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-7 — Consent first:** The web app shall record consent, with purpose and retention period, before upload.
- **INV-8 — Session deletion:** IF the user has not opted in to save, THEN the Python service shall delete uploaded files and transactions at session end.
- **INV-9 — No training use:** The Python service shall not send statement data to any training dataset.

## Requirements

- **E02-REQ-01 — Consent creates session:** WHEN the user gives consent, the API shall create a Session and append one consent record.
- **E02-REQ-02 — No consent, no upload:** IF an upload arrives for a Session without a consent record, THEN the API shall reject the upload.
- **E02-REQ-03 — Browser unlock:** WHEN the user enters a statement password, the web app shall decrypt the PDF in the browser before upload.
- **E02-REQ-04 — Wrong password:** IF the password does not open the PDF, THEN the web app shall ask for the password again without uploading.
- **E02-REQ-05 — Password refused:** IF an upload request carries a password field, THEN the API shall reject the request.
- **E02-REQ-06 — Launch-bank PDFs parse:** WHEN a launch-bank PDF statement arrives, the API shall return its transactions with date, description, debit, credit and balance.
- **E02-REQ-07 — CSV exports parse:** WHEN a launch-bank CSV export arrives, the API shall return its transactions in the same Transaction shape.
- **E02-REQ-08 — Unsupported layout:** IF no bank parser matches a statement, THEN the API shall return an unsupported-format error naming the five launch banks.
- **E02-REQ-09 — Twelve files:** The API shall accept up to 12 statement files of 10 MB each per Session.
- **E02-REQ-10 — Progress:** WHILE the API parses a file, the web app shall show that file's progress.
- **E02-REQ-11 — Delete on request:** WHEN the user selects "Delete my data", the API shall delete the Session and its transactions.
- **E02-REQ-12 — Idle deletion:** IF a Session is idle for 30 minutes, THEN the API shall delete the Session.
- **E02-REQ-13 — Memory only:** The API shall keep statement bytes and transactions only in process memory.
- **E02-REQ-14 (OKR-1) — Accuracy gate:** WHEN the golden-set harness runs, the parsers shall extract each launch bank's transactions at 99% correct date and amount.
- **E02-REQ-15 (OKR-9) — Activation event:** WHEN a Session's statements finish parsing, the API shall log one count-only activation event.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | A consented Session turns an HDFC PDF or CSV into transactions through the API, then deletes them | E02-REQ-01, 02, 05, 06, 07, 09, 11, 12, 13, 15 | INV-2, INV-3, INV-7, INV-8, INV-9 | OKR-1, OKR-9 |
| **S2** | All five launch banks parse at Good accuracy; unknown layouts get a clear error | E02-REQ-06, 08, 14 | INV-3 | OKR-1 |
| **S3** | A user consents, unlocks a password-protected PDF in the browser and uploads it with progress | E02-REQ-03, 04, 10 | INV-1, INV-7 | OKR-9 |

## Done when

- `pytest eval/` shows OKR-1 at 99% or higher for each launch bank on the golden set.
- A password-protected synthetic statement unlocks in the browser and parses; a request log shows no password reached the API (INV-1, INV-2).
- A test shows Session data is gone after "Delete my data" and after 30 idle minutes (INV-8).
- Upload is refused without a consent record (INV-7).

## Boundaries

- Non-goal: recurring detection, flags and report (E03, E04).
- Non-goal: LLM fallback parser for unknown layouts — parked as stretch; unknown layouts return an error in the MVP.
- Non-goal: deletion after report export (E05 owns the export trigger).
- Touch point: golden set and harness — consumed for OKR-1; owner: epic-golden-set-eval.

## References

- parent — _bmad-output/initiative-autopay-auditor/initiative-autopay-auditor.md, section Invariants
- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map (E02 saved notes)
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, section Invariants and decisions (AD-1, AD-2, AD-3, AD-4, AD-8, AD-9)
- source — input/PRD AutoPay Auditor.md, section Functional requirements

## Notes

- Decision: 2026-12-08 — No epic PRD needed: the initiative PRD, saved notes and spine settle behavior, rules and failure paths.
- Parked: LLM fallback parser for unknown layouts; revisit after the five launch banks reach Good.
- Decision: 2026-12-08 — Upload limits 10 MB per file and 12 files per Session, from the spine operational envelope.
- Open question: Consent retention period (initiative Notes); S1 writes it from config so the value can change without code.
