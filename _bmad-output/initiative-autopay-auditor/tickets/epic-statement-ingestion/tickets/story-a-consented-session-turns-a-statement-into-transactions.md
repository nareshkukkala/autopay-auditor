---
id: 1
type: story
title: "A consented session turns a statement into transactions"
parent: epic-statement-ingestion
covers: [E02-REQ-01, E02-REQ-02, E02-REQ-05, E02-REQ-06, E02-REQ-07, E02-REQ-09, E02-REQ-11, E02-REQ-12, E02-REQ-13, E02-REQ-15]
okrs: [OKR-1, OKR-9]
invariants: [INV-2, INV-3, INV-7, INV-8, INV-9]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md]
after: ['1.1']
refined: true
hitl: false
risk: high
---

# A consented session turns a statement into transactions

## Description

The FastAPI service creates a Session on consent, parses an HDFC PDF or CSV into transactions in memory, and deletes the Session on request or after 30 idle minutes. It uses golden-set story 1's synthetic HDFC statements as fixtures.

## Requirements

- **E02-REQ-01 — Consent creates session:** WHEN a client posts consent, the API shall create a Session and return its UUIDv4.
- **E02-REQ-01 — Consent record:** WHEN a client posts consent, the API shall append one JSON line with session UUID, purpose, retention period, consent version and UTC time.
- **E02-REQ-02 — No consent, no upload:** IF an upload names a Session without a consent record, THEN the API shall return error `consent_required`.
- **E02-REQ-05 — Password refused:** IF an upload request holds a field whose name contains `password`, THEN the API shall return error `password_not_accepted`.
- **E02-REQ-06 — HDFC PDF:** WHEN an HDFC PDF statement arrives, the API shall return its transactions with date, description, debit, credit and balance.
- **E02-REQ-07 — HDFC CSV:** WHEN an HDFC CSV export arrives, the API shall return its transactions in the same Transaction shape.
- **E02-REQ-09 — Limits:** IF a Session exceeds 12 files or a file exceeds 10 MB, THEN the API shall return error `upload_limit`.
- **E02-REQ-11 — Delete on request:** WHEN a client calls delete for a Session, the API shall remove the Session and its transactions.
- **E02-REQ-12 — Idle deletion:** IF a Session has no request for 30 minutes, THEN the API shall remove the Session.
- **E02-REQ-13 — Memory only:** The API shall parse statement bytes from memory buffers without writing them to disk.
- **E02-REQ-15 (OKR-9) — Activation event:** WHEN a Session's statements finish parsing, the API shall log one event with session UUID and transaction count only.

## Invariants & Boundaries

- Binding invariants: `INV-2` (no password on server), `INV-3` (code writes every number), `INV-7` (consent first), `INV-8` (session deletion), `INV-9` (no training use)
- Must not change: Transaction model fields once the harness reads them; money as Decimal strings and ISO dates (spine AD-4).
- Must not log: narrations, amounts, names or file names (spine Consistency conventions).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-01 | POST consent | Session UUID; one new consent line with no personal data | API test |
| E02-REQ-02 | Upload with unknown Session | `consent_required` | Negative API test |
| E02-REQ-05 | Upload with `password` form field | `password_not_accepted` | Negative API test |
| E02-REQ-06/07 | Synthetic HDFC PDF and CSV | Transactions equal labels exactly | API test vs labels |
| E02-REQ-09 | 13th file; 11 MB file | `upload_limit` | Negative API test |
| E02-REQ-11/12 | Delete; clock advanced 31 min | Session lookup returns not found | API test |
| E02-REQ-13 | Upload while watching temp dir | No statement file written | Test |
| E02-REQ-15 | Parse completes | One log line, count only | Log assertion |

Verify: Start the API locally, give consent, upload the synthetic HDFC PDF with curl, compare returned transactions to its labels, then delete the Session.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/epic-statement-ingestion.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-2, AD-3, AD-4, AD-8, AD-9), section Structural seed and operations
- source — input/PRD AutoPay Auditor.md, section Functional requirements

## Notes

- Decision: 2026-12-08 — Consent retention period comes from config `CONSENT_RETENTION_DAYS` until the user settles it.
