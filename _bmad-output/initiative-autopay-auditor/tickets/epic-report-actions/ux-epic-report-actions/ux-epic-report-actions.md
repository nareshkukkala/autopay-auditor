---
title: "E04 Report and guided actions — Epic UX Design"
template: ux-epic
label: "Epic UX Design"
version: 1.1.0
category: ux-product
description: "Epic UX design: inherits system DESIGN.md; defines epic screens, flows, states, microcopy, and mockups."
agents: [bmad-agent-ux-designer]
companions: [EXPERIENCE.md, DESIGN.md]
sources:
  - ../epic-report-actions.md
  - ../../../prd-autopay-auditor.md
  - ../../../arch-spine-autopay-auditor.md
  - ../../../../../input/PRD AutoPay Auditor.md
  - ../../../../../apps/web/app/globals.css
  - ../../../../../apps/web/app/page.tsx
status: final
created: "2026-12-09"
updated: "2026-12-09"
mode: freeform
---

# E04 Report and guided actions — Epic UX Design

Run summary and router for Sofia. The contracts live in [EXPERIENCE.md](EXPERIENCE.md) and [DESIGN.md](DESIGN.md). This run settles the screens, states and copy. It slices no stories and writes no code.

## Table of Contents

- [Context and inherited system](#context-and-inherited-system)
- [Screens and IA](#screens-and-ia)
- [Flows and journeys](#flows-and-journeys)
- [States and edge cases](#states-and-edge-cases)
- [Component and visual deltas](#component-and-visual-deltas)
- [Microcopy and accessibility](#microcopy-and-accessibility)
- [Mockups and visual references](#mockups-and-visual-references)
- [System impact and deferred](#system-impact-and-deferred)
- [Decisions made without the user](#decisions-made-without-the-user)
- [Open questions](#open-questions)

## Context and inherited system

- Epic: [E04 Report and guided actions](../epic-report-actions.md). Decisions dated 2026-12-09 are treated as settled: UX first, on-device 7-day reminder, Sofia drafts the steps and the dispute template, user-driven flags move here.
- Journeys: UJ-1 audit and cancel, UJ-2 dispute a duplicate, UJ-3 helper explains, in the [initiative PRD](../../../prd-autopay-auditor.md#journeys). Invariants: INV-10 ask, don't guess; INV-12 dispute is not legal advice; INV-3 and AD-11 the API owns every number.
- Source flow steps 4 to 8 and the flag table are in the [source PRD](../../../../../input/PRD%20AutoPay%20Auditor.md).
- Parent design system: none. No `ux-system` exists. [DESIGN.md](DESIGN.md) is therefore included. It reuses every value from the shipped [globals.css](../../../../../apps/web/app/globals.css) and adds status tints. The first epic to ship screens owns these tokens; later epics and E05 inherit them.
- Shipped UI: the upload page only (36rem column, white cards, `#1a56db` buttons, 44 px targets).

## Screens and IA

Eight surfaces. Full table with routes of entry: [EXPERIENCE.md#information-architecture](EXPERIENCE.md#information-architecture).

| Surface | Purpose | Covers |
| --- | --- | --- |
| Report | Totals, flagged first, one card per item, Savings bar | E04-REQ-01, 02, 10 |
| Item detail | Explanation, history, flags, action, mark unused | E04-REQ-02, 08, 09 |
| Cancel guide (section of Item detail) | Channel steps, feedback, reminder, cancellation date | E04-REQ-03, 07, 09 |
| Dispute draft (section of Item detail) | Editable message, bank-decides note, grievance link | E04-REQ-04 |
| Is this yours? | Ask before guessing | E04-REQ-05 |
| Anything missing? | Recover missed mandates | E04-REQ-06 |
| Follow-up card | 7-day check, on device | E04-REQ-07 |
| Session ended | Plain exit when the session is gone | E04-REQ-12 |

E04-REQ-11 (count-only analytics events) is non-UI. [EXPERIENCE.md#events-non-ui](EXPERIENCE.md#events-non-ui) lists the events. The service owns the log lines.

## Flows and journeys

Six flows in [EXPERIENCE.md#key-flows](EXPERIENCE.md#key-flows).

| Flow | Journey | Climax |
| --- | --- | --- |
| 1 Audit and cancel | UJ-1 | Savings bar shows real rupees after the second item |
| 2 Dispute a duplicate | UJ-2 | Draft pastes into the bank form with exact dates and amounts |
| 3 Helper explains | UJ-3 | "No, I don't know it" opens a ready dispute draft |
| 4 Something is missing | missed-mandate risk | Report refreshes with the payment from the second account |
| 5 Seven days later | OKR-11 | Cancellation date prefilled; API shows the later debit |
| 6 Marks unused | decision 2026-12-09 | Maybe-unused flag appears and Cancel is suggested |

## States and edge cases

Matrix of 19 states in [EXPERIENCE.md#state-patterns](EXPERIENCE.md#state-patterns), with keyframes for the action control and the follow-up card. Covers cold load, slow load, empty, single month, naming failed, save error, offline, clipboard denied, local storage blocked, bank unknown, grievance link missing, date errors, session ended.

## Component and visual deltas

[EXPERIENCE.md#component-patterns](EXPERIENCE.md#component-patterns) holds behavior. [DESIGN.md](DESIGN.md#components) holds looks. New components: totals header, item card, action control, flag chip, notice, savings bar, step list. No component library is added.

## Microcopy and accessibility

Every screen's words are in [EXPERIENCE.md](EXPERIENCE.md): flag chips and plain lines, channel sublines, the bank-decides note, the draft template fields, prompt answers, error lines. Rules: no exclamation marks, glossed first use of "revoke", no guess without the raw narration beside it. Accessibility floor is [EXPERIENCE.md#accessibility-floor](EXPERIENCE.md#accessibility-floor): 44 px targets, radio group action control, live regions, focus return, reflow at 200% zoom.

Words that need an accuracy review before launch: the cancellation steps per channel and app, the dispute paragraphs, and every bank grievance link. Sofia drafts them in the content file. The user reviews them.

## Mockups and visual references

| File | Shows | Linked from |
| --- | --- | --- |
| [mockups/report-flow.html](mockups/report-flow.html) | Interactive 375 px prototype with a state switcher: Report with filters and action control, Loading, Empty, Cancel guide with app picker and step feedback, Dispute draft with bank picker and copy, Is this yours, 7-day card, Session ended | [EXPERIENCE.md#information-architecture](EXPERIENCE.md#information-architecture) |

The prototype uses hard-coded demo numbers. The product takes every number from the API. [EXPERIENCE.md](EXPERIENCE.md) wins on any conflict with the mockup.

## System impact and deferred

New shared pieces to fold upstream when a `ux-system` exists:

- The status tint set (`warn`, `danger`, `ok`, `info`) in [DESIGN.md](DESIGN.md#colors).
- The notice, flag chip and action control patterns. E05 reuses the Savings bar value.

Deferred past this epic: dark mode, two-pane desktop layout, saved reports across sessions, multi-language copy, per-app screenshots in cancellation steps.

Handoff to E05: the Savings bar shows the API value for items marked Cancel or Dispute. A "Download savings summary" button is E05's. This epic reserves the space beside "Review" and adds no button.

## Decisions made without the user

The invoking session could not answer questions. These calls were made to finish the run. Each is tagged [ASSUMPTION] and listed in [Open questions](#open-questions) when it needs a person.

- [ASSUMPTION: the report is its own route; Item detail is a page on phones, not a modal] Chosen for back-button and deep-link behavior in a phone browser.
- [ASSUMPTION: Cancel guide and Dispute draft are sections of Item detail, not separate pages] Keeps the action control and the next steps on one screen.
- [ASSUMPTION: no action starts selected; the suggestion shows as text] Prevents inflated OKR-8 and OKR-10 numbers (counter-metric: Cancel then reported as wanted).
- [ASSUMPTION: the 7-day reminder switch is on by default] The record holds merchant name, channel and dates on the device only. See OQ-2.
- [ASSUMPTION: feedback buttons use chips and send no free text] Free text can hold account details.
- [ASSUMPTION: "Anything missing?" results are guidance and a route back to upload, with no free-text merchant entry] The tool never finds a payment that is not in a statement.
- [ASSUMPTION: the dispute draft leaves account number and name as brackets for the user to fill outside the app] Account data is masked and never typed into the product (INV-6 spirit).
- [ASSUMPTION: bank picker offers the five launch banks; the API may supply a default] Source PRD names those five.
- [ASSUMPTION: event names in EXPERIENCE.md are proposals] Epic Notes park the analytics design.
- [ASSUMPTION: the epic's requirements get new `E04-REQ-nn` IDs from this run] The ticket has none.

## Open questions

| ID | Question | Decides | Needed by |
| --- | --- | --- | --- |
| OQ-1 | The screens need an item `id`, an Actions endpoint, a marked-savings total, an `unused` post and a cancellation-date post, plus optional bank code and months covered. See [EXPERIENCE.md#data-the-screens-need-from-the-api](EXPERIENCE.md#data-the-screens-need-from-the-api). How are they shaped? | Winston (`arch-epic` for E04) | Before E04 stories are written |
| OQ-2 | Is a default-on reminder acceptable, or must the user opt in? It stores merchant names on the device. | User | Before the follow-up story |
| OQ-3 | The upload page deletes the Session on `pagehide`, so a reload loses the report and every action. Is that acceptable for the report, or does the report need a warning? | User with Winston | Before the Report story |
| OQ-4 | Are cancellation steps, dispute paragraphs and each bank's grievance link accurate? | User, after Sofia drafts | Before launch |
| OQ-5 | Should "Is this yours?" answers persist in the Session so a refresh of the report keeps them? | Winston | Before the prompt story |
| OQ-6 | The item key (hash of merchant plus channel) must stay stable between sessions so the 7-day record can match a new report. Does AD's ID rule guarantee that when Claude names a merchant differently? | Winston | Before the follow-up story |
