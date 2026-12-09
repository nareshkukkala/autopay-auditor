---
title: 'A user gets cancellation steps and a dispute draft with the bank-decides note'
type: feature
ticket: '3'
created: '2026-12-09'
status: built
baseline_revision: '7bddc35'
route: full
route_source: auto
risk: medium
context:
  - apps/web/content/guidance.json
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/mockups/report-flow.html
  - apps/web/lib/api.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-03, E04-REQ-04, E04-REQ-09, E04-REQ-11, E04-REQ-14, E04-REQ-15; OKR-10; INV-3, INV-12

**Problem:** Choosing Cancel or Dispute on a report item leads nowhere: no steps to stop the payment, no way to say it was already cancelled, no message to send the bank.

**Approach:** Item detail renders a Cancel guide or a Dispute draft by the chosen action. Both read every word from `apps/web/content/guidance.json`. The browser inserts API strings (dates, amounts, flag detail) into the draft and computes nothing.

## Boundaries & Constraints

**Always:** INV-3 amounts and dates come from the API as strings; INV-12 the bank-decides note sits above the draft in every state; events carry only channel, app, step, option or bank.

**Never:** Sending anything to a bank or merchant; free-text feedback; the 7-day reminder switch and cancellation_confirmed events (story 4.4); changing the Action control or savings bar; inventing grievance links (null stays null).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-15 | Edit content | Change a step in guidance.json | Guide shows it after reload | n/a |
| E04-REQ-03 | Cancel guide | UPI, card, mandate item | Channel sublines, at most 6 steps of 20 words or fewer, UPI app picker, This step didn't match | Feedback failure keeps the choice and says Could not send |
| E04-REQ-09 | Date | Date before last debit; future date | Danger chip, API detail, Dispute these debits; future refused | Future: Pick today or an earlier date |
| E04-REQ-04 | Dispute | Duplicate item | Editable message with narration, both dates and amounts as returned, duplicate paragraph, bracketed placeholders | n/a |
| E04-REQ-14 | Bank | No bank, then one | Note visible both times; Copy disabled until a bank is picked; null link shows Find your bank's grievance page | n/a |
| E04-REQ-11 | Events | Guide, feedback, copy, grievance | cancel_guide_opened, step_feedback, dispute_copied, grievance_opened with allowed fields only | Event failures never block |

</frozen-after-approval>

## Code Map

- `apps/web/app/report/[id]/page.tsx` — add next-steps section after the mark-unused row.
- `apps/web/lib/api.ts` — add `setCancelled`; `sendEvent` exists.
- `services/api/autopay/api/app.py` `/cancelled`, `detect.charged_after` — flag detail is `N debit(s) after {date}: {date} for {amount}, ...`; duplicate detail is `two debits on {d1} and {d2}`; price detail is `{old} to {new} on {date}`.
- New: `lib/guidance.ts`, `lib/dispute.ts`, `components/CancelGuide.tsx`, `components/DisputeDraft.tsx`.

## Design Notes

- The API has no bank code yet, so no preselect. The draft debits are the dates found in the primary flag's detail, looked up in `amounts[]`; otherwise the last three debits.
- The reminder sentence and switch wait for story 4.4.

## Plan Change Log

## Review Triage Log

Quick review, about 20 findings.

| Verdict | Route | Finding |
|---|---|---|
| medium | patch | The Dispute draft kept `[your bank]` or the old bank once the user had typed. The To line now follows the picker and the user's edits stay. Test added. |
| medium | patch | Dispute these debits failed silently, could double-submit and ignored offline. It now guards, disables offline and shows Could not save. |
| low | patch | Future date copy now ends with a period; date field says day, month, year; grievance link names the bank and says it opens in a new tab; clipboard-denied now selects the text and says Press and hold; price-increase draft lists the debit before the increase; the After you cancel line moved to guidance.json; meta text is 16 px. |
| low | defer | Flag arriving after the user's first edit does not rewrite the paragraph; subject amount for mixed-amount debits; stored cancellation date not shown on return; persistent live regions; feedback options grouped in a fieldset; bottom-sheet shape; cancel_guide_opened fires per mount; Rs versus the rupee sign and grouping in the draft. Recorded in deferred work. |
| low | reject | Content-file test rewrites guidance.json; safe with one worker and restored in finally. |

## Verification

- `cd apps/web && npx playwright test` — all pass
- `cd apps/web && npm run build` — builds
