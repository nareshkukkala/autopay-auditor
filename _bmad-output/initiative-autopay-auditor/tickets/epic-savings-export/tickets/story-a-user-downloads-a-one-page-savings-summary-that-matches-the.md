---
id: 1
type: story
title: "A user downloads a one-page savings summary that matches the report"
parent: epic-savings-export
covers: [E05-REQ-01, E05-REQ-02, E05-REQ-03, E05-REQ-04, E05-REQ-05, E05-REQ-06, E05-REQ-07]
okrs: [OKR-8]
invariants: [INV-3, INV-8, INV-12]
context: [_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, services/api/autopay/api/app.py, services/api/autopay/detect.py, apps/web/app/report/page.tsx, apps/web/lib/api.ts]
after: ['4.4']
refined: true
hitl: false
risk: low
---

# A user downloads a one-page savings summary that matches the report

## Description

From the report, the user downloads a one-page PDF of the items marked Cancel or Dispute with each item's cost and the yearly total the API computed. The Session stays open after the download.

## Requirements

- **E05-REQ-01 (OKR-8) — Summary PDF:** WHEN the user asks for the savings summary and items hold Cancel or Dispute, the API shall return a one-page PDF listing each such item's merchant, channel, Action, monthly cost and yearly cost.
- **E05-REQ-02 — Matches the report:** The PDF shall show a yearly total equal to the `savings_yearly` the report shows, taken from the same API code.
- **E05-REQ-03 — Nothing marked:** IF no item holds Cancel or Dispute, THEN the API shall refuse the summary with `nothing_marked` and the web app shall disable the download and say to mark an item first.
- **E05-REQ-04 (INV-8) — Nothing stored:** The API shall build the PDF in memory, keep the Session open after the download, and print no raw narration or account number.
- **E05-REQ-05 — One page:** IF more than 12 items hold Cancel or Dispute, THEN the PDF shall list the top 12 by yearly cost and one line for the rest, computed by the API.
- **E05-REQ-06 (OKR-8) — Event:** WHEN the summary is downloaded, the service shall write one count-only log line holding the number of items and no name, amount or narration.
- **E05-REQ-07 (INV-12) — Honest labels:** The PDF shall mark Dispute items as awaiting the bank's decision and state that it is an estimate from the user's statements and not financial advice.

## Invariants & Boundaries

- Binding invariants: `INV-3` (every amount in the PDF is computed by the API), `INV-8` (in memory only), `INV-12` (the bank decides)
- Must not change: the Action control, savings bar and `savings_yearly` from story 4.1 and 4.2.
- Out of this story: a shareable card, email or sharing of the PDF, a designed layout beyond a plain list, saving the PDF on the server.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E05-REQ-01 | Two items Cancel, one Dispute; GET the summary | `application/pdf`, one page, text holds each merchant, channel, Action, monthly and yearly cost | API test with pdfplumber |
| E05-REQ-02 | Same Session | The total in the PDF text equals `savings_yearly` from `/recurring` | API test |
| E05-REQ-03 | No item marked | API 409 `nothing_marked`; web download button disabled with the mark-first line | API test + Playwright |
| E05-REQ-04 | Export, then GET `/recurring` | Session still holds the Actions; PDF text holds no raw narration; nothing written to disk | API test |
| E05-REQ-05 | 14 items marked | 12 listed by yearly cost and one line for the other 2 with their API-computed yearly cost; still one page | API test |
| E05-REQ-06 | Export | One log line with item count only | API log test |
| E05-REQ-07 | A Dispute item | PDF says awaiting the bank's decision and carries the estimate line | API test |

Verify: In a phone-sized browser, mark two items Cancel and one Dispute, tap Download savings summary, open the PDF and compare its total with the savings bar; then end the Session and tap again to see Session ended.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-savings-export/epic-savings-export.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-3, AD-11)
- design — _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md

## Notes

- The download control sits with the savings bar on the report page; one button, no new screen.
- reportlab moves from the dev group to runtime dependencies in `services/api/pyproject.toml`.
- Items use the report's naming rule ("Possibly {merchant}" when unsure) and never print the raw narration.
