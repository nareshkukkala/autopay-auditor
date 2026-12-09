---
name: AutoPay Auditor Report — Experience Spine
status: final
sources:
  - ./DESIGN.md
  - ../epic-report-actions.md
  - ../../../prd-autopay-auditor.md
  - ../../../arch-spine-autopay-auditor.md
  - ../../../../../input/PRD AutoPay Auditor.md
updated: 2026-12-09
---

# AutoPay Auditor Report — Experience Spine

Epic E04 "Report and guided actions". This spine settles screens, states and copy. It holds no stories and no code. Visual values live in [DESIGN.md](DESIGN.md). Where this spine and a mockup disagree, this spine wins.

## Requirements map

UX-derived handles for the epic. The epic ticket has no numbered requirements, so these `E04-REQ-nn` IDs are new and belong to this run. Sofia may adopt or renumber them.

| ID | Handle | Source | Where settled |
| --- | --- | --- | --- |
| E04-REQ-01 | Report list with totals and flags | FR-7, source flow step 4, UJ-1 | [Report](#surface-report) |
| E04-REQ-02 | Keep, Cancel or Dispute per item | FR-8, flow step 5, OKR-10 | [Action control](#component-patterns) |
| E04-REQ-03 | Channel cancellation steps with feedback button | FR-8, flow step 6, UJ-1 | [Cancel guide](#surface-cancel-guide) |
| E04-REQ-04 | Dispute draft, bank-decides note, grievance link | FR-9, flow step 7, INV-12, UJ-2 | [Dispute draft](#surface-dispute-draft) |
| E04-REQ-05 | "Is this yours?" prompt | INV-10, UJ-3 | [Is this yours](#surface-is-this-yours) |
| E04-REQ-06 | "Anything missing?" prompt | PRD E04 saved notes, missed-mandate risk | [Anything missing](#surface-anything-missing) |
| E04-REQ-07 | On-device 7-day follow-up | OKR-11, decision 2026-12-09 | [Follow-up](#surface-follow-up) |
| E04-REQ-08 | Mark item unused | decision 2026-12-09, `possibly_unused` | [Item detail](#surface-item-detail) |
| E04-REQ-09 | Enter cancellation date | decision 2026-12-09, `charged_after_cancel` | [Item detail](#surface-item-detail) |
| E04-REQ-10 | Totals come from the API only | INV-3, AD-11 | [Component patterns](#component-patterns) |
| E04-REQ-11 | Analytics events, count-only | epic Notes (parked), OKR-8..OKR-11 | [Events](#events-non-ui) |
| E04-REQ-12 | Session ends cleanly | INV-8, AD-3 | [State patterns](#state-patterns) |

## Foundation

Mobile-first, single column, 375 px base. Responsive web in a phone browser; no native shell. The report is a new route in the existing Next.js app. The upload page stays as shipped. No UI library. Dark mode is out of scope. Accessibility floor below applies to every surface.

Posture: the report must feel like a careful accountant, not a sales tool. It says what it found, shows where each number came from, and asks when it does not know.

## Information Architecture

| Surface | Reached from | Purpose | Covers |
| --- | --- | --- | --- |
| <a id="surface-report"></a>Report | Upload page after parsing completes | Totals, flagged items first, one card per recurring item | E04-REQ-01, 02, 10 |
| <a id="surface-item-detail"></a>Item detail | Tap an item card | Explanation, debit history, flags, action choice, mark unused, cancellation date | E04-REQ-02, 08, 09 |
| <a id="surface-cancel-guide"></a>Cancel guide | Choose Cancel in Item detail | Channel-specific steps with feedback button | E04-REQ-03 |
| <a id="surface-dispute-draft"></a>Dispute draft | Choose Dispute in Item detail | Editable bank message, bank-decides note, grievance link | E04-REQ-04 |
| <a id="surface-is-this-yours"></a>Is this yours? | Inline on Report card and Item detail when `is_this_yours` is true | Ask before guessing | E04-REQ-05 |
| <a id="surface-anything-missing"></a>Anything missing? | Last card on every Report, including an empty one | Recover missed mandates | E04-REQ-06 |
| <a id="surface-follow-up"></a>Follow-up card | Top of the upload page and Report on a visit 7 days or more after a cancel | Ask if the cancellation worked | E04-REQ-07 |
| <a id="surface-session-ended"></a>Session ended | Any API call that returns `session_not_found` | Explain and route back to upload | E04-REQ-12 |

Navigation: Report is the home of the epic. Item detail opens as a new page on phones with a Back control at top left. It returns to Report with focus on the card just left and the scroll position kept. The Cancel guide and Dispute draft are sections of Item detail, not separate pages. A sticky Savings bar sits at the bottom of Report. The existing "Delete my data" control (owned by E02) stays visible in the Report footer.

Desktop at 960 px and wider: same single column, centered at `36rem`. No two-pane layout in this epic.

→ Mockup: [mockups/report-flow.html](mockups/report-flow.html). Spine wins on conflict.

## Voice and Tone

Plain Indian English. Short sentences. Second person. No exclamation marks, no jargon such as "mandate" without a gloss on first use.

| Do | Don't |
| --- | --- |
| "You pay ₹2,988 a year for this." | "Optimize your spend!" |
| "We could not read this one. Is it yours?" | "Unrecognised entity detected" |
| "The bank decides. This draft only asks." | "We will get your money back." |
| "Revoke" next to "stop" on first use: "Revoke (stop) the AutoPay" | Bare "revoke" |
| "Saved." | "✓ Successfully updated your preference" |

## Component Patterns

Behavioral rules. Visual specs live in [DESIGN.md](DESIGN.md#components).

| Component | Rules |
| --- | --- |
| Totals header | The web app shall show `total_yearly_cost` and `total_monthly_cost` exactly as the API returns them. The web app shall not sum amounts (AD-11, INV-3). The header shows the item count and the count of items that need a look. |
| Savings bar | WHEN one or more items hold Cancel or Dispute, the web app shall show the bar. The bar shows the yearly ₹ value the API returns for those items. The bar hides when no item holds Cancel or Dispute. |
| Filter chips | Three chips: All, Needs a look, Decided. "Needs a look" lists items with a flag or `is_this_yours` true and no action yet. Default is All. |
| Sort | Items with open prompts come first. Then items with a flag. Then the rest. Inside each group, higher `yearly_cost` comes first. |
| Item card | Tap anywhere except the action control opens Item detail. The card shows merchant, raw narration, channel, frequency, yearly cost, flag chips, action control. |
| Merchant name | WHEN `merchant_confidence` is `low` or `is_this_yours` is true, the card shows "Possibly {merchant}". The card always shows the raw narration in `meta` size. |
| Action control | Keep, Cancel, Dispute. One selected at most. Selecting the selected button clears it. Choosing posts the Action to the API. The card updates after the API replies. |
| Suggested action | The card shows "Suggested: {action}" in `meta` text from the flag table. The control never preselects it. |
| Flag chip | Icon plus label from the [flag copy table](#flag-copy). The API `detail` string shows verbatim in Item detail, never in the chip. |
| Step list | Numbered steps. Each step has the text button "This step didn't match". The button opens the [step feedback](#surface-cancel-guide) sheet. |
| Copy button | WHEN the user taps "Copy message", the web app writes the draft text to the clipboard and shows "Copied." for 3 seconds. |
| Reminder switch | Default on. Label: "Remind me in 7 days on this device." The switch is disabled when local storage is unavailable. |

### Flag copy

| API `flags[].type` | Chip label | Suggested action | Plain line in Item detail |
| --- | --- | --- | --- |
| `price_increase` | Price went up | Cancel | "The amount rose. {detail}. Check if you changed plans." |
| `duplicate` | Charged twice | Dispute | "Two debits landed in one cycle. {detail}. One may be a mistake." |
| `possibly_unused` | Maybe unused | Cancel | "{detail}. If you do not use this, cancel it." |
| `unrecognised` | We don't recognise this | Dispute | "We could not name this with confidence." |
| `charged_after_cancel` | Charged after you cancelled | Dispute | "{detail}. You told us you cancelled on {date}." |

## Surface: Report

Layout, top to bottom, at 375 px.

1. Title "Your recurring payments".
2. Totals header: "₹{total_yearly_cost} a year" in total size; "₹{total_monthly_cost} a month · {n} payments · {k} need a look" in meta size.
3. Filter chips.
4. Item cards.
5. Anything missing card.
6. Footer: "Delete my data" link and the privacy line "Nothing is saved after this session."
7. Sticky Savings bar when active.

Copy:

| Element | Copy |
| --- | --- |
| Savings bar | "You marked {n} to stop: ₹{value} a year" · button "Review" scrolls to the first marked card |
| Needs-a-look nudge under chips | "{k} payments need a look. Start with the top one." |
| Card action hint | "Choose what to do with this one." |

## Surface: Item detail

Sections in order:

1. Back control and merchant name (with "Possibly" when unsure).
2. Raw narration line: "Bank wrote: {raw_narration}".
3. [Is this yours?](#surface-is-this-yours) block when `is_this_yours` is true.
4. Explanation: the API `explanation` text. IF the explanation is null, THEN the section reads "We have no plain-language note for this one."
5. Facts table: channel, frequency, monthly cost, yearly cost. Values come from the API.
6. Debit history: each `amounts[]` row as "{date} · ₹{amount}". Newest first. Show 6 rows and "Show all {n}".
7. Flags: one block per flag with the [plain line](#flag-copy).
8. Action control.
9. Mark unused: checkbox row "I don't use this". Helper: "We will flag it as maybe unused." Checking posts `unused: true` to the API.
10. Next-steps section: Cancel guide or Dispute draft, by the chosen action.

Cancellation date, shown in the Cancel guide after the steps:

- Label: "Already cancelled? Tell us the date."
- Field: date input, max today, min the earliest `amounts[].date`.
- Button: "Check for later debits".
- WHEN the API returns later debits, the section shows a danger chip "Charged after you cancelled", the API `detail`, and the button "Dispute these debits", which selects Dispute.
- WHEN the API returns none, the section shows: "No debits after {date} in your statements. Check again after the next billing date."

Marked-unused note: marking unused does not change the action. The Suggested line changes to "Suggested: Cancel".

## Surface: Cancel guide

Header: "How to stop {merchant}". Subline by channel (copy below). Steps come from the editable content file that Sofia drafts. The UX contract is the structure, not the words.

Structure of each channel guide:

1. One plain sentence on where this payment lives.
2. App picker (UPI AutoPay only): chips for the apps in the content file plus "Another app". Default is none selected; the guide shows generic UPI steps until the user picks.
3. Numbered steps, at most 6. Each step is one instruction of at most 20 words.
4. "After you cancel" notice: "Keep an eye on your next statement. We can remind you in 7 days."
5. Reminder switch.
6. Cancellation date block.
7. "Also tell the merchant" line, when the content file sets it.

| Channel | Subline |
| --- | --- |
| `upi_autopay` | "This payment runs through a UPI app. You stop it inside that app." |
| `card_si` | "This payment runs on a standing instruction on your card. You stop it with the card issuer or the merchant." |
| `nach_ecs` | "This payment runs on a bank mandate. You stop it with your bank, and ask the merchant to stop it too." |
| `other` | "We could not tell how this is paid. Start with the merchant, then your bank." |

Step feedback (per step):

- Opens a bottom sheet "What went wrong with step {n}?"
- Options as radio rows: "My app looks different", "I could not find this option", "The step is wrong", "Something else".
- Button "Send". Sends the channel, app name, step number and option. It sends no free text and no merchant name.
- Result: "Thanks. We use this to fix the steps." The sheet closes after 2 seconds and focus returns to the step button.
- WHEN sending fails, the sheet shows "Could not send. Try again." and keeps the choice.

## Surface: Dispute draft

Shown when Dispute is chosen. Order:

1. Bank-decides notice (always visible, never collapsed): "The bank decides every dispute. This message only asks them to look. It is not legal advice."
2. Bank picker: "Which bank holds this account?" Chips for HDFC Bank, SBI, ICICI Bank, Axis Bank, Union Bank of India. Preselected when the API returns `bank`.
3. Draft message in an editable text area, filled from the dispute template. The template picks wording by flag.
4. Fill-in note: "Add your account number and name in the brackets. We never ask for them here."
5. Buttons: "Copy message" (primary), "Open {bank} grievance page" (secondary, opens in a new tab, label ends with an external-link icon).
6. After copy: "Next: paste it into your bank's complaint form or email."

Draft template shape (words by Sofia; fields fixed here):

```
To: {bank} customer support / grievance cell
Subject: Request to review {n} debit(s) of ₹{amount} to {merchant}

Dear Sir or Madam,

My account [your account number] shows these debits to "{raw_narration}":
{date} · ₹{amount}
{date} · ₹{amount}

{flag paragraph: one of duplicate, unrecognised, charged after cancel, price change}

Please review these debits and tell me the result. Please stop any mandate for this payee.

[your name]
```

Flag paragraphs: duplicate — "Two debits fell in one billing cycle. I ask you to review the second one." Unrecognised — "I do not recognise this payee and did not knowingly authorise it." Charged after cancel — "I cancelled this service on {date}. Debits continued after that date." Price change — "The amount changed from ₹{old} to ₹{new} without a notice I can find."

Amounts and dates in the draft come from the API response. The browser inserts them as given and does not compute them.

The grievance link per bank lives in the editable content file with the cancel steps. IF a bank has no link in the file, THEN the button reads "Find your bank's grievance page" and opens a web search for "{bank} customer grievance". The user or Sofia verifies every link before launch.

## Surface: Is this yours?

INV-10 shows this prompt when `is_this_yours` is true. It appears on the Report card (compact) and at the top of Item detail (full).

- Title: "Is this yours?"
- Body: "We could not name this with confidence. The bank wrote: {raw_narration}. It debits ₹{amount} {frequency}."
- Buttons, three: "Yes, it's mine", "No, I don't know it", "Not sure".

| Answer | Result |
| --- | --- |
| Yes, it's mine | Prompt closes. Chip "We don't recognise this" clears for this session. The card shows the action control with no suggestion. Notice: "Got it. Choose Keep or Cancel." |
| No, I don't know it | The web app selects Dispute and opens the Dispute draft with the unrecognised paragraph. Notice: "We drafted a message to your bank." |
| Not sure | Prompt shrinks to a line: "Still not sure? Check the date and amount against your UPI app or card statement." The chip stays. The card moves to the end of "Needs a look". |

IF the API later returns the item with `is_this_yours` false, THEN the prompt does not return in this session.

## Surface: Anything missing?

Last card on every Report. It never hides, because a missed mandate costs the user money.

- Title: "Anything missing?"
- Body: "We only see what is in the statements you uploaded. Is a recurring payment missing from this list?"
- Chips, one tap: "It's on another account or bank", "It's a yearly payment", "I'm not sure it was in these months", "Nothing is missing".
- Result by chip:

| Chip | Result copy | Button |
| --- | --- | --- |
| It's on another account or bank | "Add that account's statement. We will rebuild the list." | "Upload another statement" |
| It's a yearly payment | "A yearly payment shows up once in 12 months. Upload a statement from the month it is charged." | "Upload another statement" |
| I'm not sure it was in these months | "Try a longer period. We read up to 12 months." | "Upload another statement" |
| Nothing is missing | "Great. Your list is complete as far as we can see." | none |

WHEN the user taps "Upload another statement", the web app returns to the upload page with the same Session open. The report refreshes after parsing.

The chip choice sends a count-only event. It sends no text.

## Surface: Follow-up

On-device 7-day reminder (decision 2026-12-09). The service stores nothing.

What the browser keeps in local storage, per cancelled item: `item key`, `merchant display name`, `channel`, `marked date`, `cancellation date` (optional), `snoozed until` (optional). It keeps no amounts, narrations or account details.

When a record is written: WHEN the user selects Cancel and the reminder switch is on, the web app writes a record. WHEN the user clears Cancel, the web app deletes that record.

When the card shows: on the first visit where `today − (cancellation date or marked date)` is 7 days or more.

Card copy and answers:

- Title: "Did cancelling {merchant} work?"
- Body: "You marked it to stop on {date}."
- Buttons: "Yes, it stopped", "No, I was charged again", "I haven't cancelled yet".

| Answer | Result |
| --- | --- |
| Yes, it stopped | "Good. We have removed this reminder." Record deleted. Count-only event `cancellation_confirmed`. |
| No, I was charged again | Notice: "Upload a fresh statement. We will check for debits after {date}." Button "Upload statement". The new Report prefills the cancellation date from the record. The old record stays until the user answers "Yes" or clears it. |
| I haven't cancelled yet | "No problem. We will ask again in 3 days." Sets `snoozed until`. Link "Show me the steps" opens the upload page with a note, since no Session exists. |

Other rules:

- The card shows at most 3 items. A link "{n} more" expands the rest.
- A text link "Clear all reminders" deletes every record and confirms with "Reminders cleared."
- Privacy line under the card: "Kept on this device only. We never see it."
- IF local storage is full or blocked, THEN the reminder switch is off and disabled, with the line "Your browser blocks reminders. Set a calendar reminder for 7 days." The cancellation flow continues.
- The card shows on the upload page and at the top of Report. It never blocks either screen.

## Surface: Session ended

IF any API call returns `session_not_found` or `consent_required`, THEN the web app replaces the screen with:

- Title: "Your session ended."
- Body: "For your privacy we delete statements after 30 minutes of no use, or when you close the tab. Your Keep, Cancel and Dispute choices are gone too."
- Button: "Start again". It returns to the upload page.
- Follow-up records in local storage stay.

## State Patterns

| State | Surface | Treatment |
| --- | --- | --- |
| Loading report | Report | Skeleton totals and 3 skeleton cards. Line: "Reading your statements… this can take up to 30 seconds." [ASSUMPTION: enrichment is slow] A "Cancel" link is not offered. |
| Report slow (over 30 s) | Report | Line changes to "Still working. Naming your payments." Skeleton stays. |
| Empty report | Report | Title "We found no recurring payments." Body "That can mean none exist, or that the statement covers too few months." Anything missing card shows, plus "Upload another statement". Totals header is hidden. |
| Single month only | Report | Notice above the list: "These statements cover 1 month. We find more with 3 or more months." [ASSUMPTION: API exposes months covered] |
| Naming failed | Item card | Merchant shows raw narration with the prefix "Possibly"; explanation block reads "We have no plain-language note for this one."; `is_this_yours` prompt shows. |
| Report load error | Report | Danger notice "We could not build your report." Button "Try again". Text "Your statements are still safe in this session." |
| Action save in flight | Action control | Selected button shows a spinner and stays pressed. Other buttons stay enabled. |
| Action save error | Action control | The control returns to its previous choice. Inline danger text under the control: "Could not save. Try again." Focus stays on the control. |
| Totals refresh in flight | Savings bar | The bar keeps its last value with the label dimmed until the API replies. |
| Unused / date check error | Item detail | Inline danger text under the field. Field keeps its value. |
| Date in the future | Cancellation date | Field shows "Pick today or an earlier date." Button stays disabled. |
| Date check returns none | Cancellation date | Neutral line, see [Item detail](#surface-item-detail). |
| Clipboard denied | Dispute draft | "Copy message" selects the text area content and shows "Press and hold, then choose Copy." |
| Offline | Any | Banner "You are offline. Your choices will not save." Action controls disable. Copy and Open-grievance stay enabled when the draft already shows. |
| Local storage blocked | Reminder switch | See [Follow-up](#surface-follow-up). |
| Bank unknown | Dispute draft | Bank picker has no default and "Copy message" stays disabled until a bank is picked. |
| Grievance link missing | Dispute draft | Fallback button text, see [Dispute draft](#surface-dispute-draft). |
| Focus | Everywhere | Browser default focus ring, 2 px minimum, never removed. |
| Permission denied | n/a | The epic asks for no browser permission except clipboard write. |

### Keyframes

Action control on a card, `K0 → K1 → K2`:

- K0 No choice. Hint "Choose what to do with this one."
- K1 User taps Cancel. Cancel shows a spinner. Hint unchanged.
- K2 API replies. Cancel shows selected. The Savings bar appears or updates. The card shows "Marked to stop. See the steps." as a link to the Cancel guide.
- K2-error API fails. Control returns to K0. Danger line shows.

Follow-up card, `K0 → K1 → K2`:

- K0 Card with three answer buttons.
- K1 User taps "Yes, it stopped". Buttons disable.
- K2 Card turns to the ok notice "Good. We have removed this reminder." After 4 seconds the card collapses and focus moves to the next focusable element.

## Key Flows

### Flow 1 — Audit and cancel (Rhea, salaried professional, UJ-1)

Covers E04-REQ-01, 02, 03, 07, 10.

1. Rhea finishes upload. The Report opens with the skeleton.
2. Totals appear: "₹31,260 a year". Six of nine payments need a look.
3. She taps a "Price went up" card and opens Item detail.
4. She reads the explanation and the debit history.
5. She taps Cancel. The Cancel guide opens with UPI AutoPay steps.
6. She picks her UPI app. The steps adjust.
7. She leaves the reminder switch on.
8. She goes back. The Savings bar reads "You marked 1 to stop: ₹2,988 a year".
9. **Climax:** she marks a second item. The bar updates from the API value. She sees real rupees she can keep.

Failure: the API fails on the action. The control reverts. She taps again.
Recovery: the session ends. The Session ended screen explains. She starts again.

### Flow 2 — Dispute a duplicate (Rhea, UJ-2)

Covers E04-REQ-04, 10.

1. Rhea opens a card with "Charged twice".
2. Item detail shows the two debit dates and the API `detail`.
3. She taps Dispute.
4. The bank-decides notice shows above the draft. She picks her bank.
5. She reads the draft, with both dates and amounts filled in.
6. She taps "Copy message", then "Open HDFC Bank grievance page".
7. **Climax:** the message pastes into the bank form with exact dates and amounts. She only adds her account number and name.

Failure: clipboard denied. The text area selects and the hint tells her to press and hold.

### Flow 3 — Helper explains (Mohan helps his mother, UJ-3)

Covers E04-REQ-05, 02.

1. Mohan opens the Report from his mother's statement.
2. A card reads "Possibly Sarva Seva Ltd" with the raw narration under it and a warn border.
3. He taps the card and reads the plain explanation.
4. The "Is this yours?" prompt shows. He asks his mother. She says no.
5. He taps "No, I don't know it".
6. **Climax:** the Dispute draft opens with the unrecognised paragraph. Mohan sees what to send, with the bank-decides note.
7. He copies the draft and sends it.

Failure: his mother is unsure. He taps "Not sure". The card moves down the list and stays flagged.

### Flow 4 — Something is missing (Rhea)

Covers E04-REQ-06.

1. Rhea scrolls to the end of the Report.
2. She taps "It's on another account or bank".
3. The card says to add that account's statement.
4. She taps "Upload another statement".
5. **Climax:** the Report refreshes with the extra payment from the second account.

### Flow 5 — Seven days later (Rhea)

Covers E04-REQ-07, 09.

1. Rhea opens the app 8 days after she marked Cancel.
2. The upload page shows "Did cancelling Streaming service work?".
3. She taps "No, I was charged again".
4. She uploads a fresh statement.
5. The Report opens. Item detail for that item has the cancellation date prefilled.
6. She taps "Check for later debits".
7. **Climax:** the API reports one debit after her date. The card shows "Charged after you cancelled" and the Dispute button.

Failure: she taps "Yes, it stopped". The record deletes and the count event fires.

### Flow 6 — Marks unused, no longer pays (Rhea)

Covers E04-REQ-08.

1. Rhea opens a gym payment that has no flag.
2. She checks "I don't use this".
3. The API returns the item with "Maybe unused". The suggestion reads "Suggested: Cancel".
4. She taps Cancel and follows the steps.

## Interaction Primitives

- Tap to act. Cards open on tap. No swipe actions.
- The action control saves on tap. No separate Save button.
- Bottom sheets only for step feedback. Sheets stack one level deep.
- **Banned:** confetti, progress bars toward a savings goal, streaks, urgency timers, auto-opened dialogs, pre-selected actions.

## Accessibility Floor

Behavioral rules; visual contrast values are in [DESIGN.md](DESIGN.md#colors).

- Every tap target is at least 44 px by 44 px.
- Keyboard order follows reading order. Back control, then content, then actions, then footer.
- Action control is a radio group named "Action for {merchant}". Each button announces its name and state.
- WHEN an API reply changes the Savings bar, the bar announces its new text in a polite live region.
- WHEN an error shows, the error text sits in an assertive live region and keeps focus on the failed control.
- Flag chips and status notices always hold text; icons are decorative.
- Bottom sheet traps focus, closes on Escape, and returns focus to the control that opened it.
- Body text is at least 16 px. Text reflows at 200% zoom with no horizontal scroll at 375 px.
- Motion: no animation except a 150 ms fade on notices. WHEN reduce-motion is set, the fade does not run.
- The date field uses the native date input. A text hint shows the format "DD MMM YYYY".
- External links name the bank and say "opens in a new tab".

## Events (non-UI)

Count-only log lines. No narrations, amounts, names or merchants. No analytics store in the MVP (epic Notes). Names are proposals. [ASSUMPTION]

| Event | Fires when | Measures |
| --- | --- | --- |
| `report_viewed` | Report finishes loading | OKR-9 |
| `action_set` with `action` | An action saves | OKR-8, OKR-10 |
| `report_ended` | The Session ends (Delete my data, tab close or 30 minutes idle) after a report was built; carries `marked` (items set to Cancel or Dispute) and a savings band (none, under_1000, 1000_2499, 2500_4199, 4200_plus), no id and no exact amount | OKR-8, OKR-10 |
| `cancel_guide_opened` with `channel` | Cancel guide shows | funnel |
| `step_feedback` with `channel`, `app`, `step`, `option` | Feedback sends | steps accuracy |
| `dispute_copied`, `grievance_opened` with `bank` | Buttons tap | funnel |
| `is_this_yours` with `answer` | Prompt answered | INV-10 health |
| `anything_missing` with `chip` | Chip tapped | missed-mandate guardrail |
| `cancellation_confirmed` | "Yes, it stopped" | OKR-11 |
| `cancellation_failed` | "No, I was charged again" | OKR-11 |

## Data the screens need from the API

This is a UX requirement list for the architect and Sofia, not an API design. Items marked NEW are not in `GET /sessions/{id}/recurring` today.

| Need | Status | Used by |
| --- | --- | --- |
| `merchant`, `raw_narration`, `channel`, `frequency`, `amounts[]`, `monthly_cost`, `yearly_cost`, `flags[]`, `merchant_confidence`, `explanation`, `is_this_yours` | exists | Report, Item detail |
| `total_monthly_cost`, `total_yearly_cost` | exists | Totals header |
| Stable item `id` (AD ID convention) | NEW | Action posts, local reminder key |
| Posting an Action per item; returning the item's chosen action | NEW (AD-11) | Action control |
| Yearly ₹ of items marked Cancel or Dispute | NEW (AD-11) | Savings bar |
| Posting `unused` per item and getting the new flag | NEW (decision 2026-12-09) | Mark unused |
| Posting a cancellation date and getting `charged_after_cancel` with `detail` | NEW (decision 2026-12-09) | Cancellation date |
| Bank code for the session, if known | NEW, optional | Dispute draft preselect |
| Months covered by the statements | NEW, optional | Single-month notice |
| Cancellation steps, dispute template and grievance links as one editable content file | NEW, Sofia drafts | Cancel guide, Dispute draft |
| `is_this_yours` answer posted back, to clear the flag | NEW, optional [ASSUMPTION: session-local state is enough] | Is this yours? |

## Inspiration & Anti-patterns

- **Lifted from tax-filing summaries:** one number on top, then the list that adds up to it.
- **Lifted from bank statements:** show the raw narration beside any friendly name.
- **Rejected — red destructive Cancel button:** Cancel is what the user came to do. Red would imply danger.
- **Rejected — savings celebrations:** confetti and "You saved!" before the user has cancelled anything overstates a result.
- **Rejected — auto-sending the dispute:** the product never acts for the user (epic non-goal).
- **Rejected — free-text feedback boxes:** users may paste account details. Chip feedback carries no personal data.
