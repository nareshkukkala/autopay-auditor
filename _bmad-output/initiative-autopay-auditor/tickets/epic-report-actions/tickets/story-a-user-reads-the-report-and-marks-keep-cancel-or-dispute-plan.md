---
title: 'A user reads the report and marks Keep, Cancel or Dispute'
type: feature
ticket: '2'
created: '2026-12-09'
status: built
baseline_revision: '72f53c8'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/EXPERIENCE.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/DESIGN.md
  - _bmad-output/initiative-autopay-auditor/tickets/epic-report-actions/ux-epic-report-actions/mockups/report-flow.html
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E04-REQ-01, E04-REQ-02, E04-REQ-05, E04-REQ-06, E04-REQ-10, E04-REQ-11, E04-REQ-12, E04-REQ-18, E04-REQ-19; OKR-7, OKR-8, OKR-9, OKR-10; INV-3, INV-8, INV-10

**Problem:** After upload the user has no screen for the findings: no totals, no per-item action, no prompt when a name is uncertain, no way to see what is missing.

**Approach:** A client-side Session context keeps the Session, report and prompt answers in memory. `/report` lists items from the API with the action control, sticky savings bar, Is this yours and Anything missing prompts; `/report/[id]` shows the explanation, history, flags, action and mark-unused. Every number is the API's string, only regrouped.

## Boundaries & Constraints

**Always:** INV-3 and AD-11 the browser adds or rounds nothing; INV-8 nothing outlives the Session (a reload ends it); INV-10 uncertain items ask before guessing; no action starts selected.

**Never:** Cancel guide, Dispute draft and cancellation date (story 4.3); the follow-up card (4.4); the savings export (E05); dark mode and two-pane layout; saving anything beyond the Session.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E04-REQ-01 | Report | Synthetic statement | Header from API, every item with raw narration, open prompts first | Load error shows Try again |
| E04-REQ-02 | Action | Tap Cancel twice, then once more | Saves, shows API savings, clears on the second tap | Failed save reverts with Could not save |
| E04-REQ-05 | Prompt | No / Yes / Not sure | Dispute selected / prompt gone / hint line | Failed Dispute post leaves the prompt answered |
| E04-REQ-06 | Missing | Any report, empty report | Card shows; chips answer | n/a |
| E04-REQ-12 | Ended | Session deleted or page reloaded | Session ended screen with Start again | n/a |
| E04-REQ-18 | Reload | Footer | States choices are lost on reload | n/a |
| E04-REQ-19 | Detail | Open an item | Explanation or the no-note line, history newest first | n/a |

</frozen-after-approval>

## Implementation Notes

Full route, implemented directly: `lib/api.ts` (types, report and action calls, events), `app/session.tsx` (context, pagehide delete moved from the upload page, `useReport`), `lib/format.ts` and `lib/report.ts` (grouping, flag copy, sort), `components/*`, `app/report/page.tsx`, `app/report/[id]/page.tsx`, styles in `globals.css`, the upload page's "See your report" link. Tests: `e2e/report.spec.ts` against the real API with no Claude key, so items take the fallback and ask Is this yours. Mark-unused sits in Item detail because it is one control on an existing endpoint.

## Plan Change Log

## Review Triage Log

Quick review, about 35 findings: 4 medium bugs, 9 UX or accessibility gaps patched; the rest rejected or deferred.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | The unused checkbox followed the code's flag, so it could not be unticked on items the code already flagged. The API now returns the user's own `unused` mark and the checkbox follows it; API and Playwright tests. |
| medium | patch | A slower background fetch could overwrite a newer action result. Action results bump a revision; a fetch started before one is ignored. |
| medium | patch | Review did nothing when the filter hid the marked card. It now switches to All and focuses the first marked card as listed. Test added. |
| medium | patch | Returning to upload reset the per-file count and hid the report link. The count starts from the Session's count and the link shows when a report exists. Test added. |
| low | patch | No-answer failure left no signal; the prompt now stays and says Could not save. Delete my data flashed Session ended and failed silently; it now leaves cleanly and reports a failed delete. |
| low | patch | Name and the K2 hint link to details; singular copy; offline banner on both screens and controls disabled; second tap ignored while saving; pending radio announces its name and state. |
| low | patch | Action control is now native radios (arrow keys, group semantics); prompt is a labelled group with a live hint; chips use aria-pressed; glyphs are hidden from readers; checkbox target is 44 px; savings text has an always-mounted live region. |
| low | patch | Styles leaked onto the upload page (h2, bottom padding); scoped to `main.report`. `report_viewed` fired on every return; it now fires once per Session after the load. |
| low | defer | The filter and scroll position reset on Back (focus is kept). Recorded in deferred work. |
| low | defer | Dim the savings bar while saving; the Got it notice after Yes; mark-unused error placement; Flags heading when every flag type is unknown. Cosmetic. |
| low | reject | Dispute from No counts as an action_set. Spec-mandated: EXPERIENCE says No selects Dispute. |
| low | reject | is_this_yours and anything_missing events fire on each tap; repeat taps are rare and count-only. |

## Verification

**Commands:**
- `cd apps/web && npx playwright test` -- expected: all pass
- `cd apps/web && npm run build` -- expected: builds
- `uv run --project services/api pytest eval services/api/tests -q` -- expected: all pass
