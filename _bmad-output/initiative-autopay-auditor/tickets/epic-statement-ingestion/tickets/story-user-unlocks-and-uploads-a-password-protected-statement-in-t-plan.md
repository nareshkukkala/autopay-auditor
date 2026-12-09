---
title: 'User unlocks and uploads a password-protected statement in the browser'
type: feature
ticket: '3'
created: '2026-12-09'
status: built
baseline_revision: '8d69b8f'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E02-REQ-03, E02-REQ-04, E02-REQ-10, INV-1, INV-7, OKR-9

**Problem:** Users have no way to consent, unlock a password-protected PDF and upload statements; the password must never leave the device.

**Approach:** A Next.js page in `apps/web`: consent first, then a file picker; encrypted PDFs are decrypted in the browser with qpdf-wasm and the plain PDF goes straight to the API. Plain responsive single column. Work on `main` only.

## Boundaries & Constraints

**Always:** INV-1 the password is used only in the browser and never appears in any request. INV-7 consent text shows before any file picker and a session exists before upload. The app calls the API directly (AD-2) and sums no amounts (AD-11). Money shown only as returned strings. API base URL from `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

**Never:** No change to the API contract or API code. No report, flags or detection UI (E04). No account or storage. No design system or UX epic work.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E02-REQ-03 | Consent first | Open page | Consent text with purpose and retention; no file picker until accepted | — |
| E02-REQ-03 | Unlock and upload | Encrypted HDFC PDF, right password | Decrypted PDF uploaded; no request carries the password | — |
| E02-REQ-04 | Wrong password | Encrypted PDF, wrong password | Error shown, asks again, no upload request | stay on prompt |
| E02-REQ-10 | Progress | Two files | Each file's name and status shown while parsing | — |
| E02-REQ-10 | Result | Parse done | Transaction count per file | API error code shown as plain text |
| E02-REQ-10 | Delete | "Delete my data" | API delete called; confirmation shown; list cleared | — |
| INV-1 | Plain PDF | Unencrypted PDF or CSV | Uploaded directly, no password prompt | — |

</frozen-after-approval>

## Code Map

- `apps/web/` -- new Next.js 16.5.1 app (App Router, TypeScript, React 19.3.1); `app/page.tsx` the single page, `app/globals.css` plain responsive CSS.
- `apps/web/lib/api.ts` -- fetch wrappers: createSession, uploadStatement, deleteSession.
- `apps/web/lib/unlock.ts` -- `isEncrypted(bytes)` and `decrypt(bytes, password)` using `@neslinesli93/qpdf-wasm` 0.3.1 (wasm served from `public/`).
- `apps/web/e2e/upload.spec.ts` -- Playwright tests against the real API and golden files `eval/golden/hdfc/statement-locked.pdf` (password in `labels.json`).
- `apps/web/playwright.config.ts` -- starts the API (uv) and the web app, 375 px viewport.
- Reuse the API from stories 2.1/2.2; set `ALLOWED_ORIGIN` for CORS in the e2e run.

## Tasks & Acceptance

**Execution:**
- [x] `apps/web` scaffold and deps -- Next.js, TS, qpdf-wasm, Playwright -- foundation
- [x] `apps/web/lib/api.ts`, `lib/unlock.ts` -- API client and browser decrypt -- INV-1
- [x] `apps/web/app/page.tsx`, `globals.css` -- consent, picker, password prompt, per-file status, delete -- REQ-03/04/10
- [x] `apps/web/e2e/upload.spec.ts` -- tests for every matrix row -- coverage proof

**Acceptance Criteria:**
- INV-1: The captured upload request for a locked PDF shall hold no field or text containing the password.
- E02-REQ-04: IF the password is wrong, THEN no request to the statements endpoint shall be sent.
- OKR-9: The page shall show the transaction count only as returned by the API.

## Implementation Notes

- Turbopack is Next 16's default; `next.config.mjs` aliases `fs`/`path` to an empty module for the browser instead of a webpack fallback.
- qpdf-wasm's typings omit `FS.writeFile`; cast used. Wasm is copied to `public/qpdf.wasm` by `npm run copy-wasm` (gitignored).
- Password input is named `statement-secret`, and the e2e test records the real upload FormData from inside the page (Playwright cannot read streamed file bodies).
- E2E uses API port 8765 (port 8000 was taken by an unrelated process) and a throwaway consent log in /tmp.
- Wrong or damaged PDFs: any decrypt failure is reported as a password problem.

## Plan Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Count shown is the session running total, not per file | high | patch | UI subtracts the previous total; test now expects the per-file count |
| Reload or tab close orphans the session | medium | patch | `pagehide` fires a keepalive DELETE |
| Expired session leaves page stuck on a bare code | medium | patch | `consent_required` returns the user to the consent screen |
| Filename containing "password" rejected after unlock | medium | patch | Uploaded name neutralised; row keeps the real name |
| Unexpected throw leaves picker disabled | medium | patch | Queue loop in try/finally; unreadable file marked errored |
| Duplicate file names collapse rows | medium | patch | Rows keyed by id |
| Old upload loop can touch a new session after delete | medium | patch | Generation counter checked in loop and send |
| No way out of the password prompt | medium | patch | "Skip this file" |
| isEncrypted scans only last 4 KB | medium | patch | Scans whole file |
| Owner-password-only PDFs still ask for a password | low | patch | Empty password tried first |
| Error code shown instead of message | low | patch | Message used |
| Consent copy promised export | low | patch | Reworded |
| Status not announced; delete had no error handling; stale password error | low | patch | aria-live, try/catch, reset on delete |
| Progress/retry/delete-clears-list untested | medium | patch | Three tests added |
| wasm module never released; no client-side 12-file/10 MB check; layout untested; fixed ports | low | defer | deferred-work |

## Design Notes

Encrypted detection looks for `/Encrypt` in the PDF trailer bytes; qpdf-wasm opens with `--password` argument inside the browser only and writes `--decrypt` output to its in-memory FS. Files are processed one at a time so progress is per file.

## Verification

**Commands:**
- `cd apps/web && npm run build` -- expected: success
- `cd apps/web && npx playwright test` -- expected: all pass
