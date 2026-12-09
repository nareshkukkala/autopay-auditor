---
id: 4
type: story
title: "A user is asked seven days later whether the cancellation worked"
parent: epic-report-actions
covers: [E04-REQ-07, E04-REQ-11, E04-REQ-16]
okrs: [OKR-11]
invariants: [INV-3, INV-8]
context: [_bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md, apps/web/app/page.tsx, apps/web/lib/api.ts]
after: [3]
refined: true
hitl: false
risk: medium
---

# A user is asked seven days later whether the cancellation worked

## Description

Marking Cancel keeps a small record on the device, and on the first visit seven or more days later a card asks whether the cancellation worked and prefills the cancellation date for a fresh report. The service stores nothing for it.

## Requirements

- **E04-REQ-07 (OKR-11) — Seven-day follow-up:** WHEN seven days have passed since the user marked Cancel, the web app shall ask on the next visit whether the cancellation worked.
- **E04-REQ-11 (OKR-8, OKR-9, OKR-10, OKR-11) — Events:** WHEN a measured step happens, the service shall write one count-only log line holding no narration, amount, name or merchant.
- **E04-REQ-16 — Reminder on device:** The web app shall keep only item key, merchant name, channel and dates on the device for follow-up and never amounts or narrations.

## Invariants & Boundaries

- Binding invariants: `INV-3`, `INV-8` (the service stores nothing; the record is the user's, on the device)
- Must not change: Cancel flow and savings bar from stories 2 and 3.
- Out of this story: any server storage or monthly reminders (v2), email or push, reminders for Dispute.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-16 | Mark Cancel with the reminder switch on, then read local storage | One record per item with item key, merchant name, channel and dates only; no amount or narration | Playwright |
| E04-REQ-07 | Set the clock 7 days ahead and open the upload page and the report | The follow-up card shows for the item with Yes, No and Not yet; at 6 days it does not show; at most 3 items then a more link | Playwright with clock control |
| E04-REQ-07 | Answer Yes, then No, then I haven't cancelled yet | Yes deletes the record and logs `cancellation_confirmed`; No logs `cancellation_failed`, goes to upload and the next report prefills the date; Not yet snoozes 3 days | Playwright |
| E04-REQ-16 | Block local storage | The switch is off and disabled with the calendar-reminder line; Cancel still works | Playwright |
| E04-REQ-11 | Answer the card | Events `cancellation_confirmed` and `cancellation_failed` carry no text | API log test |

Verify: Walk Flow 5 in EXPERIENCE with the browser clock set 8 days ahead.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/epic-report-actions.md, section Requirements
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#surface-follow-up
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/mockups/report-flow.html

## Notes

- Decision: 2026-12-09 — The reminder switch starts on; the record is device-only.
- Assumption: the prefill matches an old record to a new item by the item id from story 1.
