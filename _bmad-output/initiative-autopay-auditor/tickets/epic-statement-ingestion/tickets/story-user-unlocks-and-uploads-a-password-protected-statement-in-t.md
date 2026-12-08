---
id: 3
type: story
title: "User unlocks and uploads a password-protected statement in the browser"
parent: epic-statement-ingestion
covers: [E02-REQ-03, E02-REQ-04, E02-REQ-10]
okrs: [OKR-9]
invariants: [INV-1, INV-7]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md]
after: [1]
refined: true
hitl: false
risk: medium
---

# User unlocks and uploads a password-protected statement in the browser

## Description

In the Next.js web app a user consents, unlocks a password-protected PDF in the browser, uploads it straight to the API with per-file progress, and can delete their data. It calls the API from story 1.

## Requirements

- **E02-REQ-03 — Consent screen:** WHEN a user opens the upload page, the web app shall show the consent text with purpose and retention before any file picker.
- **E02-REQ-03 — Browser unlock:** WHEN the user enters a statement password, the web app shall decrypt the PDF in the browser with qpdf-wasm.
- **E02-REQ-03 — Plain upload:** WHEN decryption succeeds, the web app shall upload the decrypted PDF to the API without the password.
- **E02-REQ-04 — Wrong password:** IF the password does not open the PDF, THEN the web app shall show an error and ask again without uploading.
- **E02-REQ-10 — Progress:** WHILE the API parses a file, the web app shall show that file's name and progress.
- **E02-REQ-10 — Result:** WHEN parsing finishes, the web app shall show the transaction count per file.
- **E02-REQ-10 — Delete control:** WHEN the user selects "Delete my data", the web app shall call the API delete and confirm deletion.

## Invariants & Boundaries

- Binding invariants: `INV-1` (password stays on device), `INV-7` (consent first)
- Must not change: the API contract from ingestion story 1; the web app sums no amounts (spine AD-11).
- Layout: responsive single column for phone browsers; no UX epic exists for this flow.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-03 | Encrypted synthetic HDFC PDF, correct password | Upload succeeds; captured request has no password | Playwright + network capture |
| E02-REQ-04 | Wrong password | Error shown; no network upload | Playwright |
| E02-REQ-10 | Upload two files | Per-file progress, then counts | Playwright |
| E02-REQ-10 | Delete my data | Confirmation; API Session gone | Playwright + API |

Verify: In a 375-px-wide browser, consent, unlock the synthetic encrypted HDFC PDF, see the transaction count, then delete your data.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/epic-statement-ingestion.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-1, AD-2, AD-11)

## Notes

- Decision: 2026-12-08 — No UX epic for the upload flow; builder uses a plain responsive layout. Report screens get UX at E04 inception.
