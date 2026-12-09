---
title: 'A user is asked seven days later whether the cancellation worked'
type: feature
ticket: '4'
created: '2026-12-09'
status: built
baseline_revision: 'c48a2b1'
route: full
route_source: auto
risk: medium
context:
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md
  - apps/web/app/page.tsx
  - apps/web/lib/api.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-07, E04-REQ-11, E04-REQ-16; OKR-11; INV-3, INV-8

**Problem:** After a user marks Cancel nothing brings them back to learn whether it worked, and no one measures it.

**Approach:** Marking Cancel with the reminder switch on (default on) keeps a record in local storage: item key, merchant name, channel and dates. On a visit 7 or more days later a card asks Yes, No or Not yet. The service stores nothing.

## Boundaries & Constraints

**Always:** the record holds no amounts or narrations (INV-8); events carry no text.

**Never:** server storage, monthly reminders, email or push, reminders for Dispute; changes to the Cancel flow or savings bar.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-16 | Record | Mark Cancel, switch on | One record of key, merchant, channel, dates | Blocked storage: switch off and disabled, Cancel works |
| E04-REQ-07 | Card | 8 days later vs 6 | Card at 8, none at 6; 3 shown then a more link | n/a |
| E04-REQ-07 | Answers | Yes / No / Not yet | Yes deletes and counts; No counts, keeps record, prefills date; Not yet snoozes 3 days | n/a |
| E04-REQ-11 | Events | Answer | cancellation_confirmed / cancellation_failed, no text | Event failure never blocks |

</frozen-after-approval>

## Code Map

`lib/reminders.ts` store and due rule; `components/FollowUp.tsx` card on upload page and report; `ActionControl` writes and removes the record; `CancelGuide` switch and date prefill.

## Design Notes

Dates are ISO strings compared as dates; no money. The record key is the API item id, stable across sessions, so a new report matches the old record.

## Plan Change Log

## Review Triage Log

Quick review, about 25 findings.

| Verdict | Route | Finding |
|---|---|---|
| medium | patch | Answering No left the card due on every visit and counted each press. It now snoozes 3 days, so one answer is one count. |
| medium | patch | The date field was prefilled with a record made today. Only an older record prefills now. Turning the switch on no longer overwrites the original marked date or a snooze. |
| low | patch | Dates show as DD MMM YYYY; the snooze date no longer slips a day at UTC+12 or beyond; each answer button names its merchant and the card is labelled by its title. |
| low | defer | Show me the steps lands on the plain upload page with no note; Upload statement from the report resumes the live Session; storage that is full rather than blocked is not detected; blocked storage is explained only in the guide; no focus management or persistent live regions after an answer; the card body shows the marked date while due uses the cancellation date; Clear all reminders has no confirmation; the switch is one global preference. |
| low | reject | Reminders persist across users of one browser: by design (device-only record), with Clear all reminders. |

## Verification

- `cd apps/web && npx playwright test` — all pass
- `cd apps/web && npm run build` — builds
