---
title: 'A user downloads a one-page savings summary that matches the report'
type: feature
ticket: '1'
created: '2026-12-09'
status: built
baseline_revision: '825df9c'
route: full
route_source: auto
risk: low
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
  - services/api/autopay/api/app.py
  - apps/web/app/report/page.tsx
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E05-REQ-01..07; OKR-8; INV-3, INV-8, INV-12

**Problem:** A user who marks items to stop has nothing to keep: no record of what they decided to save.

**Approach:** `GET /sessions/{id}/summary.pdf` builds a one-page reportlab PDF in memory from the same payload as the report; the report page gets a Download savings summary button. The Session stays open.

## Boundaries & Constraints

**Always:** the PDF total is the API's `savings_yearly`; no raw narration; nothing written to disk; Dispute marked as the bank's decision.

**Never:** sharing, email, a designed layout, deleting the Session on export.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E05-REQ-01/02 | Marked items | 2 Cancel, 1 Dispute | One page listing them; total equals savings bar | n/a |
| E05-REQ-03 | None marked | Download | Button disabled with line; API 409 nothing_marked | n/a |
| E05-REQ-05 | 14 marked | Export | Top 12 plus one rest line, one page | n/a |
| E05-REQ-06 | Export | n/a | One count-only log line | n/a |

</frozen-after-approval>

## Code Map

`services/api/autopay/report.py` (PDF layout), `api/app.py` `summary` route, `pyproject.toml` (reportlab to runtime), `apps/web/lib/api.ts` `getSummary`, `app/report/page.tsx` button.

## Plan Change Log

## Review Triage Log

Quick review, about 30 findings.

| Verdict | Route | Finding |
|---|---|---|
| medium | patch | The table was 6 mm wider than the page frame and plain cells could spill over neighbours. Every cell is now a wrapping paragraph, columns total 180 mm, merchant names are cut at 48 characters; tests prove 15 long-named items with 7-digit amounts still fit one page. |
| medium | patch | The headline promised "you keep" a total that includes Dispute items. It now says the marked items add up to about that amount a year. |
| low | patch | Docstring claimed the module forms no number; it now says the rest line is added from the API's own Decimal costs. reportlab is pinned. The download revokes its link after 10 seconds, appends the anchor, and shows the mark-first line on a nothing_marked race. |
| low | defer | The PDF prints "Possibly" for any unsure item even after the user answered Yes on the report (the API does not hold that answer); the Prepared-on date uses the server's zone; the export log fires when the PDF is built, not when the browser saves it; rupee formatting is kept in two places (web and API); the Playwright check does not open the PDF or compare its total; no phone-viewport run. |
| low | reject | Rs instead of the rupee sign: the PDF's standard font has no rupee glyph. |

## Verification

- `uv run --project services/api pytest eval services/api/tests -q`
- `cd apps/web && npx playwright test && npm run build`
