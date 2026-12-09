---
id: 3
type: story
title: "A user gets cancellation steps and a dispute draft with the bank-decides note"
parent: epic-report-actions
covers: [E04-REQ-03, E04-REQ-04, E04-REQ-09, E04-REQ-11, E04-REQ-14, E04-REQ-15]
okrs: [OKR-10]
invariants: [INV-3, INV-12]
context: [apps/web/content/guidance.json, _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md, apps/web/lib/api.ts]
after: [2]
refined: true
hitl: true
risk: medium
---

# A user gets cancellation steps and a dispute draft with the bank-decides note

## Description

Choosing Cancel shows channel-specific steps with a feedback button and a cancellation-date check; choosing Dispute shows an editable bank message with exact dates and amounts, the bank-decides note and the grievance link. A person reviews the drafted steps and template for accuracy.

## Requirements

- **E04-REQ-03 — Cancel steps:** WHEN the user chooses Cancel, the web app shall show numbered steps for the item's channel, each with a feedback button.
- **E04-REQ-04 — Dispute draft:** WHEN the user chooses Dispute, the web app shall show an editable bank message holding the item's narration, dates and amounts.
- **E04-REQ-09 — Cancellation date:** WHEN the user gives a cancellation date, the API shall raise `charged_after_cancel` naming each parsed debit after that date.
- **E04-REQ-11 (OKR-8, OKR-9, OKR-10, OKR-11) — Events:** WHEN a measured step happens, the service shall write one count-only log line holding no narration, amount, name or merchant.
- **E04-REQ-14 — Bank decides:** The Dispute draft shall show above the message that the bank decides, with a link to the bank's grievance page.
- **E04-REQ-15 — Content file:** The web app shall read cancellation steps, dispute wording and grievance links from one editable content file.

## Invariants & Boundaries

- Binding invariants: `INV-3` (amounts and dates in the draft come from the API), `INV-12` (the bank decides; link to the bank's grievance process)
- Must not change: the Action control and savings bar from story 2; the content file's top-level shape without telling the owner.
- Out of this story: sending anything to the bank or the merchant for the user, free-text feedback, per-app screenshots, the on-device reminder (story 4).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-15 | Change a step in `apps/web/content/guidance.json` and reload | The Cancel guide shows the new step without a code change | Playwright |
| E04-REQ-03 | Choose Cancel on a UPI item, a card item and a mandate item | Each shows its channel sublines and at most 6 steps of 20 words or fewer; UPI shows the app picker; each step has This step didn't match; feedback sends channel, app, step and option only | Playwright + request capture |
| E04-REQ-09 | Give a date before the last debit, then a future date | First shows the danger chip, the API detail and Dispute these debits; the future date is refused with Pick today or an earlier date | Playwright |
| E04-REQ-04 | Choose Dispute on the duplicate item | Editable message holds the raw narration, both dates and amounts exactly as the API returned them, the duplicate paragraph and bracketed account number and name | Playwright |
| E04-REQ-14 | Open the Dispute draft with no bank, then pick one | The bank-decides note is visible above the draft in both states; Copy message is disabled until a bank is picked; a null grievance link shows Find your bank's grievance page | Playwright |
| E04-REQ-11 | Open the guide, send step feedback, copy and open grievance | Events `cancel_guide_opened`, `step_feedback`, `dispute_copied`, `grievance_opened` carry only channel, app, step, option or bank | API log test |

Verify: Walk Flow 2 in EXPERIENCE on the duplicate item: Dispute, pick a bank, read the draft with exact dates and amounts, copy it. Then the owner reviews every step and paragraph in `apps/web/content/guidance.json` for accuracy and supplies verified grievance links.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/epic-report-actions.md, section Requirements
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#surface-cancel-guide
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#surface-dispute-draft
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/mockups/report-flow.html
- content — apps/web/content/guidance.json (first draft by Sofia; reviewed: false)

## Notes

- hitl: the owner reviews the drafted steps, dispute paragraphs and supplies each bank's grievance link; set `reviewed` true per entry. Building does not wait for it; launch does.
- The draft inserts amounts and dates as given by the API and computes nothing.
