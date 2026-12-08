---
title: "AutoPay Auditor MVP"
template: prd
label: "Initiative PRD"
version: 1.5.0
status: final
created: "2026-12-08"
updated: "2026-12-08"
sources:
  - input/PRD AutoPay Auditor.md
---

# AutoPay Auditor MVP

## Table of Contents

- [Problem and users](#problem-and-users) — who has the problem, personas
- [OKRs](#okrs) — eval accuracy and product outcome bands
- [Scope and non-goals](#scope-and-non-goals) — MVP in, v2, never
- [Invariants](#invariants) — privacy and number-integrity rules every epic inherits
- [Shared nouns and seams](#shared-nouns-and-seams) — Statement, Transaction, Recurring item; browser, service, Claude API
- [Journeys](#journeys) — audit-and-cancel, dispute a duplicate, helper review
- [Capabilities Matrix](#capabilities-matrix) — CAP to epic to OKR
- [Epic map](#epic-map) — E01..E05 and the first epic
- [Deferred decisions and risks](#deferred-decisions-and-risks) — open questions with owners

## Problem and users

Readers: the architect, the product owner and the coding agents who build the MVP. This document adopts the [source PRD](../../input/PRD%20AutoPay%20Auditor.md) as settled input; its functional requirements, flag rules, output schema and eval targets stay authoritative and are saved under the epic that owns each one.

**Problem.** Recurring debits through UPI AutoPay, card mandates and NACH/ECS start easily and are forgotten. Users pay for unused subscriptions, are charged after cancelling, and cannot find where a mandate lives. Mandates are scattered across UPI apps, card portals and netbanking, so no single place shows every scheduled debit, its yearly cost and how to stop it.

**Why now.** In February 2026 RBI asked NPCI to examine a spike in incorrect UPI AutoPay deductions and difficulty cancelling mandates.

**What this is.** A responsive web app: the user uploads up to 12 months of bank statements, gets a report of every recurring debit with flags and yearly cost, and follows guided steps to cancel or dispute each one. Nothing is stored after the session unless the user opts in.

| Persona | Job to be done | Success looks like |
| --- | --- | --- |
| Salaried professional, 25–40, metro (primary) | See every subscription and its yearly cost | One list, a yearly total, three subscriptions cancelled |
| Family finance manager (strongest repeat user) | Nothing debits the family accounts that shouldn't | Monthly upload, reviews only flagged items |
| Elderly or less digital user, with a helper | Understand why money keeps leaving | Helper sees plain-language explanations and stops unwanted debits |
| Freelancer or small business owner | Drop unneeded SaaS and tools | A cancellation list (business/personal split is Later, decided 2026-12-08) |

**Non-users.** People wanting budgeting or general expense tracking; banks and merchants (white-label is a later business model, not an MVP user).

## OKRs

**O1 — Numbers users can trust.** Every amount and date is exact and the recurring list is complete, because a missed mandate means money keeps leaving unseen.

Good bands are the source PRD's MVP targets. Passable and Excellent bands are [ASSUMPTION: John's proposal, for you to react to]. All are measured by the pytest golden-set harness on every parser, rule or prompt change, and read at each release.

| ID | Measure | Today | Passable | Good | Excellent | Epics |
| --- | --- | --- | --- | --- | --- | --- |
| **OKR-1 — Parsing accuracy** | Transactions extracted with correct date and amount | none | 98% | 99% | 99.8% | E02 |
| **OKR-2 — Recurring recall** | Labelled recurring items found | none | 92% | 95% | 98% | E03 |
| **OKR-3 — Recurring precision** | Found items that are truly recurring | none | 85% | 90% | 95% | E03 |
| **OKR-4 — Channel accuracy** | Correct UPI AutoPay, card, NACH/ECS or other | none | 85% | 90% | 97% | E03 |
| **OKR-5 — Merchant naming** | Readable name judged correct by a reviewer | none | 80% | 85% | 92% | E03 |
| **OKR-6 — Flag accuracy** | Correct flags against the labelled set | none | 80% | 85% | 92% | E03 |
| **OKR-7 — Explanation quality** | Two reviewers score clarity and correctness, 1–5 | none | 3.5 | 4.0 | 4.5 | E03, E04 |

**O2 — Users act on what the audit finds.** Measured from product analytics after launch; read weekly. Bands are [ASSUMPTION: John's proposal — the source PRD names these metrics without numbers; see OQ-2].

| ID | Measure | Today | Passable | Good | Excellent | Epics |
| --- | --- | --- | --- | --- | --- | --- |
| **OKR-8 — Yearly savings (north star)** | Median yearly ₹ of items marked Cancel or Dispute per report | none | ₹1,000 | ₹2,500 | ₹4,200 | E03, E04 |
| **OKR-9 — Activation** | Visitors who upload a statement and reach the report | none | 15% | 25% | 40% | E02, E04 |
| **OKR-10 — Value** | Reports with at least one item marked Cancel or Dispute | none | 40% | 60% | 75% | E03, E04 |
| **OKR-11 — Follow-through** | Users who confirm the cancellation worked, 7-day prompt | none | 30% | 50% | 70% | E04 |

**Counter-metrics**

- **Wrong amounts or missed mandates reported per 100 reports** keeps OKR-2 and OKR-8 honest: Passable ≤ 3, Good ≤ 1, Excellent 0 [ASSUMPTION: bands proposed].
- **Items marked Cancel then reported as wanted** keeps OKR-8 honest (savings inflated by over-flagging) [ASSUMPTION].

Retention (90-day return) and growth (savings-card shares) are tracked but not graded in the MVP; they validate v2.

## Scope and non-goals

**In now (MVP, two weeks)**

- Upload of bank statement PDFs (password-protected PDFs unlocked in the browser) or CSV exports, up to 12 months.
- Launch formats: HDFC Bank, SBI, ICICI Bank, Axis Bank, Union Bank of India, with an LLM fallback for other layouts.
- Recurring-debit detection, channel identification, flags, monthly and yearly cost per item and in total.
- Merchant naming, category and plain-language explanation by Claude, from masked narrations.
- Keep, Cancel or Dispute per item; channel-specific cancellation steps; dispute message draft.
- One-page savings summary and PDF export.
- Consent screen, consent log, session-end deletion; golden-set eval harness.

**Later (with what brings it in)**

- Account Aggregator import — v2, removes manual upload.
- Monthly monitoring and alerts — v2, after Account Aggregator; validates premium monitoring.
- Family plan across several accounts — after free-audit retention is proven.
- Opt-in saved reports in Postgres — after launch, when retention data shows users return.
- Business/personal split for freelancers — when freelancer usage justifies it.

**Never (this product will not)**

- Cancel mandates on the user's behalf or connect to payment apps or card networks.
- Recover money directly from banks or merchants.
- Do budgeting or general expense tracking beyond recurring payments.
- Ship native mobile apps; the web app is responsive for phone browsers.

**Scope check.** Two weeks for five epics is tight but holds because E01 starts with a synthetic golden set and the LLM fallback parser stays a stretch inside E02. [ASSUMPTION: cut candidates if time slips — LLM fallback parser, PDF export (Should in source), CSV path for banks beyond the five.]

## Invariants

- **INV-1 — Password stays on device:** The web app shall unlock password-protected PDFs in the browser.
- **INV-2 — No password on server:** IF a request carries a PDF password, THEN the Python service shall reject the request.
- **INV-3 — Code writes every number:** The Python service shall compute every amount and date in the report from parsed transactions.
- **INV-4 — LLM writes no numbers:** IF the Claude API output contains an amount or date, THEN the Python service shall discard that output field.
- **INV-5 — Masked LLM input:** The Python service shall send only masked narrations to the Claude API.
- **INV-6 — Masking scope:** IF a narration holds an account number, name, balance or UPI ID, THEN the Python service shall mask that value before any Claude API call.
- **INV-7 — Consent first:** The web app shall record consent, with purpose and retention period, before upload.
- **INV-8 — Session deletion:** IF the user has not opted in to save, THEN the Python service shall delete uploaded files and transactions at session end.
- **INV-9 — No training use:** The Python service shall not send statement data to any training dataset.
- **INV-10 — Ask, don't guess:** IF merchant confidence is low, THEN the report shall show an "Is this yours?" prompt.
- **INV-11 — Release gate:** IF parsing accuracy (OKR-1) or recurring recall (OKR-2) falls below its Passable band, THEN the eval harness shall block the release.
- **INV-12 — Dispute is not legal advice:** The report shall show that the bank decides each dispute, with a link to the bank's grievance process.

## Shared nouns and seams

| Noun | What it is | Major states | System of record |
| --- | --- | --- | --- |
| **Statement** | One uploaded PDF or CSV for one account | locked → unlocked → parsed → deleted | Browser (unlock), Python service in memory |
| **Transaction** | One parsed row: date, description, debit, credit, balance | parsed → masked | Python service, in memory |
| **Narration** | Transaction description, raw and masked | raw → masked | Python service |
| **Recurring item** | Group of debits with one merchant, amount pattern and frequency | detected → named → flagged → actioned | Python service; report JSON per source output schema |
| **Channel** | upi_autopay, card standing instruction, nach_ecs, other | — | Python service rules |
| **Flag** | price_increase, duplicate, possibly_unused, unrecognised, charged_after_cancel | raised → confirmed or dismissed by user | Python service rules |
| **Action** | Keep, Cancel or Dispute on one recurring item | none → chosen | Web app session |
| **Report** | All recurring items, totals and flags for one session | built → reviewed → exported | Web app session |
| **Savings summary** | One page: yearly cost of items marked Cancel or Dispute | — | Web app (PDF export) |
| **Consent record** | User consent with purpose and retention period | given → expired | Python service log [ASSUMPTION: see OQ-3] |
| **Session** | One audit, from consent to deletion | open → closed → deleted | Python service |
| **Golden statement** | Anonymised statement with labelled recurring items and flags | labelled → in eval set | Repo eval fixtures |

```mermaid
erDiagram
  SESSION ||--|| CONSENT_RECORD : requires
  SESSION ||--|{ STATEMENT : holds
  STATEMENT ||--|{ TRANSACTION : yields
  TRANSACTION ||--|| NARRATION : has
  RECURRING_ITEM }|--|{ TRANSACTION : groups
  RECURRING_ITEM ||--o{ FLAG : carries
  RECURRING_ITEM ||--o| ACTION : gets
  REPORT ||--|{ RECURRING_ITEM : lists
  REPORT ||--|| SAVINGS_SUMMARY : produces
```

**Seams**

| System | What crosses | Owner of the other side |
| --- | --- | --- |
| Browser (pdf.js) → Python service | Unlocked statement bytes or CSV; never the password | This initiative |
| Python service → Claude API | Masked narrations in; merchant name, category, explanation out | Anthropic |
| Next.js on Vercel ↔ Python service container | Upload, report JSON, actions | This initiative |
| Postgres | Opted-in saved reports only | This initiative (after launch) |
| Bank grievance pages | Outbound link only | Each bank |

```mermaid
flowchart LR
  U[User browser<br/>pdf.js unlock] -->|unlocked file, no password| W[Next.js web app<br/>Vercel]
  W -->|statement| P[Python FastAPI service<br/>parse, detect, flag, cost]
  P -->|masked narrations| C[Claude API]
  C -->|name, category, explanation| P
  P -->|report JSON| W
  P -.->|opt-in only| DB[(Postgres)]
  W -.->|link| B[Bank grievance page]
```

## Journeys

- **UJ-1 — Audit and cancel (salaried professional).** Starts on the landing page with a sample report and privacy promise → gives consent and uploads a password-protected statement, unlocked in the browser (E02) → sees parsing progress (E02) → reads the report of recurring items, yearly total and flags (E03, E04) → marks two items Cancel and follows the UPI AutoPay revoke steps (E04) → downloads the savings summary (E05).
- **UJ-2 — Dispute a duplicate (salaried professional).** In the report, opens a Duplicate flag (E03) → marks it Dispute (E04) → copies the drafted bank message with dates, amounts and references (E04).
- **UJ-3 — Helper explains (helper for an elderly user).** Uploads the parent's statement (E02) → reads each debit's plain-language explanation and answers "Is this yours?" prompts (E03, E04) → marks unwanted items Cancel (E04).
- **UJ-4 — Monthly check (family finance manager).** Uploads several statements (E02) → reviews only flagged items (E04). [ASSUMPTION: multi-account in one session is MVP; monthly reminders are v2.]

```mermaid
flowchart LR
  A[Landing + privacy] --> B[Consent + upload<br/>E02] --> C[Parse<br/>E02] --> D[Detect, flag, name<br/>E03] --> E[Report<br/>E04]
  E -->|Cancel| F[Channel steps<br/>E04]
  E -->|Dispute| G[Dispute draft<br/>E04]
  E -->|Keep| E
  F --> H[Savings summary PDF<br/>E05]
  G --> H
```

## Capabilities Matrix

| ID | Capability | Owning Epics | OKRs Moved |
| --- | --- | --- | --- |
| **CAP-1 — Golden-set eval** | Labelled statements and a harness grading every change | E01 | OKR-1..OKR-7 (measures all) |
| **CAP-2 — Statement ingestion** | Consent, upload, browser unlock, PDF/CSV parsing to transactions | E02 | OKR-1, OKR-9 |
| **CAP-3 — Recurring intelligence** | Detection, channel, flags, costs, masked Claude naming and explanation | E03 | OKR-2..OKR-7, OKR-8, OKR-10 |
| **CAP-4 — Report and guided actions** | Report view, Keep/Cancel/Dispute, cancellation steps, dispute drafts | E04 | OKR-8..OKR-11 |
| **CAP-5 — Savings export** | One-page savings summary and PDF export | E05 | OKR-8 |
| **CAP-6 — Privacy lifecycle** | Consent log, session-end deletion, masking | E02, E03 | Counter-metric; INV-5..INV-9 |

## Epic map

### E01: Golden set and eval harness
Owns CAP-1. Delivers anonymised labelled statements and a pytest harness that scores parsing, detection, channel, naming, flags and explanations. Done when one command prints every OKR-1..OKR-7 score and fails the run below a Passable band. Moves the measurement of OKR-1..OKR-7. Needs E02's transaction format.
Saved for this epic:
- Sprint 1 uses synthetic labelled statements per launch-bank format (PDF and CSV, password-protected included); anonymised real statements replace them when collected.
- Target set: 30 to 40 real statements, written consent, at least 5 formats per major bank, PDF and CSV, password-protected included.
- Names, account numbers, addresses and UPI IDs replaced with placeholders before labelling; originals deleted once anonymised; amounts, dates and narration patterns kept.
- Hard cases: annual subscriptions seen once, varying amounts (utilities, SIPs), EMIs, one-off payments to the same merchant.

### E02: Statement ingestion
Owns CAP-2 and part of CAP-6. Delivers consent, upload and browser-side unlock, then PDF/CSV parsing into transactions for the five launch banks. Done when a password-protected statement from each launch bank parses at OKR-1 Good on the golden set. Moves OKR-1, OKR-9. Needs nothing.
Saved for this epic:
- Source requirements 1, 2 and 11: parse to date, description, debit, credit, balance; unlock in browser; delete at session end unless opted in.
- pdfplumber or camelot, per-bank templates plus an LLM fallback for unknown layouts.

### E03: Recurring detection and naming
Owns CAP-3 and part of CAP-6. Delivers recurring items with channel, frequency, flags, monthly and yearly cost, and Claude-written names, categories and explanations from masked narrations. Done when the golden set scores OKR-2..OKR-6 at Good. Moves OKR-2..OKR-8, OKR-10. Needs E02 transactions.
Saved for this epic:
- Source requirements 3 to 7 and the flag-rule table: price increase above 5% over the previous cycle; duplicate within one cycle; debit after a gap of 2 or more cycles; unrecognised merchant; charged after cancel.
- Weekly, monthly, quarterly, yearly intervals; pandas rules; the per-item output schema in the source PRD.

### E04: Report and guided actions
Owns CAP-4. Delivers the report view and Keep, Cancel or Dispute per item, with channel-specific cancellation steps and a dispute draft. Done when a user completes UJ-1 and UJ-2 on a demo statement. Moves OKR-8..OKR-11. Needs E03 report JSON.
Saved for this epic:
- Source requirements 8 and 9; steps kept in an editable content file per channel and app, with a feedback button on each step.
- "Anything missing?" prompt on every report; 7-day follow-through prompt.

### E05: Savings summary export
Owns CAP-5. Delivers the one-page savings summary and PDF export of the report. Done when the PDF shows the savings from items marked Cancel. Moves OKR-8. Needs E04 actions.
Saved for this epic:
- Source requirement 10 (Should); shareable savings card for growth.

**First epic: E02 Statement ingestion, with E01 built alongside it in Sprint 1.** Every later epic depends on correct transactions, and E01 cannot score anything until E02 emits them. Least certain: E02, because real bank layouts may differ from the synthetic set.

## Deferred decisions and risks

| ID | Decision or question | Settled by | Needed by |
| --- | --- | --- | --- |
| **OQ-1 — Real golden set** | Collect 30–40 consented, anonymised real statements to replace synthetic ones | User | Before launch |
| **OQ-2 — Product metric bands** | Are the proposed OKR-8..OKR-11 bands right? | User | Before launch |
| **OQ-3 — Consent log store** | Where the consent record lives when nothing else is stored | Winston (architecture spine) | Start of E02 |
| **OQ-6 — Session end** | What ends a session (tab close, timeout length, explicit delete) | Winston | Start of E02 |
| **OQ-7 — Claude model and masking method** | Model choice, masking approach, prompt eval loop | Winston | Start of E03 |

**Risks to the whole**

| Risk | What is being done |
| --- | --- |
| Statement data leaks | In-memory processing, session deletion, encryption in transit and at rest (INV-5..INV-9) |
| Wrong amount or date shown | Code computes all numbers; LLM output stripped of numbers (INV-3, INV-4) |
| Missed mandate | Recall-first detection, release gate (INV-11), "Anything missing?" prompt |
| Bank formats vary more than five templates cover | LLM fallback parser; golden set includes at least 5 formats per bank |
| Two-week timeline | Cut candidates listed in Scope check |
