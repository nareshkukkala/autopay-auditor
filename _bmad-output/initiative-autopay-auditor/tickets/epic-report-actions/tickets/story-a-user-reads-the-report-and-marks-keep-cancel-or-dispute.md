---
id: 2
type: story
title: "A user reads the report and marks Keep, Cancel or Dispute"
parent: epic-report-actions
covers: [E04-REQ-01, E04-REQ-02, E04-REQ-05, E04-REQ-06, E04-REQ-10, E04-REQ-11, E04-REQ-12, E04-REQ-18, E04-REQ-19]
okrs: [OKR-7, OKR-8, OKR-9, OKR-10]
invariants: [INV-3, INV-8, INV-10]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, apps/web/app/page.tsx, apps/web/app/globals.css, apps/web/lib/api.ts]
after: [1, '3.3']
refined: true
hitl: false
risk: high
---

# A user reads the report and marks Keep, Cancel or Dispute

## Description

After upload the user sees a phone-sized report with totals from the API, flagged items first, and a Keep, Cancel or Dispute control per item. Is this yours and Anything missing prompts, the savings bar, the reload warning and the Session ended screen are included.

## Requirements

- **E04-REQ-01 — Report:** WHEN a Session holds recurring items, the web app shall show a report with each item's merchant, raw narration, channel, frequency, yearly cost and flags.
- **E04-REQ-02 (OKR-10) — Action:** WHEN the user chooses Keep, Cancel or Dispute for an item, the web app shall post that Action to the API.
- **E04-REQ-05 — Is this yours:** IF an item's `is_this_yours` is true, THEN the web app shall show an Is this yours prompt with Yes, No and Not sure.
- **E04-REQ-06 — Anything missing:** The web app shall show an Anything missing prompt on every report, including an empty one.
- **E04-REQ-10 — Totals from the API:** The web app shall render totals and savings exactly as the API returns them, summing no amounts.
- **E04-REQ-11 (OKR-8, OKR-9, OKR-10, OKR-11) — Events:** WHEN a measured step happens, the service shall write one count-only log line holding no narration, amount, name or merchant.
- **E04-REQ-12 — Session ended:** IF an API call returns `session_not_found` or `consent_required`, THEN the web app shall show the Session ended screen.
- **E04-REQ-18 — Reload warning:** The report shall tell the user that Keep, Cancel and Dispute choices are lost when the page reloads.
- **E04-REQ-19 (OKR-7) — Explanation:** WHEN the user opens an item, the web app shall show the API's plain-language explanation beside the raw narration.

## Invariants & Boundaries

- Binding invariants: `INV-3`, `INV-8`, `INV-10` (low confidence shows Is this yours)
- Must not change: the upload page, consent and Delete my data from E02; API item fields from E03 and story 1.
- Out of this story: Cancel guide and Dispute draft content (story 3), the follow-up card (story 4), the savings PDF (E05), dark mode, two-pane desktop layout, saved reports.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-01 | Open the report for the synthetic statement at 375 px | Cards for every item with merchant, raw narration, channel, frequency, yearly cost and flag chips; flagged items first; filter chips All, Needs a look, Decided | Playwright |
| E04-REQ-10 | Compare the header and savings bar with the API response | Values match the API strings exactly; no browser-side sum exists | Playwright + code search |
| E04-REQ-02 | Tap Cancel on two cards | Each posts to the API, the control shows the saved choice, the savings bar reads the API value; tapping the selected button clears it; a failed post reverts with Could not save | Playwright (API stubbed to fail once) |
| E04-REQ-05 | Open a card with `is_this_yours` true; answer No, Yes, Not sure | No selects Dispute; Yes clears the chip for this session and shows the control; Not sure moves the card to the end of Needs a look | Playwright |
| E04-REQ-06 | Open an empty report and a full report | The Anything missing card is last in both; each chip shows the copy from EXPERIENCE; Upload another statement returns to upload with the Session open | Playwright |
| E04-REQ-12 | End the Session then tap an action | Session ended screen with Start again; no choices remain | Playwright |
| E04-REQ-19 | Open Item detail for a named item and for an item with no explanation | The API explanation shows under the raw narration; a null explanation shows We have no plain-language note for this one | Playwright |
| E04-REQ-18 | Read the report footer | States that choices are lost when the page reloads | Playwright |
| E04-REQ-11 | Load the report, set an action, answer a prompt | Count-only events `report_viewed`, `action_set`, `action_value_marked`, `is_this_yours`, `anything_missing` reach the log with no text | API log test |

Verify: On the synthetic statement in a 375 px browser, walk Flow 1 in EXPERIENCE: read the totals, mark two items Cancel, answer one Is this yours, and watch the savings bar take the API value.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/epic-report-actions.md, section Requirements
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#surface-report
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#surface-item-detail
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#component-patterns
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md#state-patterns
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/mockups/report-flow.html
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-3, AD-11)

## Notes

- Decision: 2026-12-09 — The report is its own route; Item detail is a page on phones (Sally's assumption, adopted).
- Decision: 2026-12-09 — No action starts selected; the suggestion shows as text, so OKR-8 and OKR-10 are not inflated.
- Out: the Cancel guide and Dispute draft sections of Item detail render as an empty next-steps area until story 3.
