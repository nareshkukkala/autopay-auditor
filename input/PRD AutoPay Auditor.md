# PRD: AutoPay Auditor

Dec 8, 2026 · @naresh

## Overview

AutoPay Auditor is a web app that reads a user's bank statements, finds every recurring debit, flags the ones that look unused, duplicated or wrong, and walks the user through cancelling or disputing each one.

**Problem.** Recurring payments through UPI AutoPay, card mandates and NACH are easy to start and easy to forget. Users pay for subscriptions they no longer use, get charged after cancelling, and struggle to find where a mandate lives. The regulator has noticed: RBI asked NPCI to examine a spike in incorrect UPI AutoPay deductions and user difficulties in cancelling recurring payment mandates (February 2026).

**The gap.** Mandates are scattered across UPI apps, card portals and bank netbanking. No single place shows a user everything that debits them on a schedule, what it costs per year, and how to stop it.

**Goals**

- Find every recurring debit in up to 12 months of statements, with merchant, amount, frequency and channel (UPI AutoPay, card, NACH or ECS).
- Flag likely problems: price increases, duplicates, charges after a gap in use, and debits the user does not recognise.
- Show the yearly cost of each subscription and the total, so the user can decide what to keep.
- Give step-by-step cancellation guidance per channel, and a dispute draft for wrong debits.

**Non-goals**

- Cancelling mandates on the user's behalf or connecting to payment apps in the MVP.
- Recovering money directly from banks or merchants.
- Budgeting or general expense tracking beyond recurring payments.

## Personas and jobs to be done

The primary user is the salaried professional with many subscriptions; the family finance manager is the strongest repeat user.

| Persona | Job to be done | Pain today | Success looks like |
| --- | --- | --- | --- |
| Salaried professional (25-40, metro) | "Show me every subscription I'm paying for and what it costs a year" | OTT, cloud, apps, gym and insurance mandates spread across UPI apps and cards | One list, a yearly total, and three subscriptions cancelled |
| Family finance manager | "Make sure nothing is debiting the family accounts that shouldn't be" | Checks several statements by hand each month | Uploads statements monthly and reviews only the flagged items |
| Elderly or less digital user (with a helper) | "Why does this money keep leaving my account?" | Mandates set up by agents or apps they don't remember | Helper sees each debit explained in plain language and stops the unwanted ones |
| Freelancer or small business owner | "Which SaaS and tool subscriptions can I drop?" | Business and personal debits mixed on one account | A clear split and a cancellation list |

## MVP scope

The MVP is a responsive web app: the user uploads statement PDFs, gets a subscription report, and follows guided steps to cancel or dispute. Nothing is stored after the session unless the user opts in.

**In scope**

- Upload bank statement PDFs (password-protected PDFs unlocked in the browser by the user) or CSV exports, up to 12 months.
- Support statement formats from HDFC Bank, SBI, ICICI Bank, Axis Bank and Union Bank of India first, with an LLM fallback for others.
- Detect recurring debits and group them by merchant, amount pattern and frequency.
- Flag problems: price increase, duplicate, charge after a long gap, unrecognised merchant.
- Show monthly and yearly cost per item and in total.
- For each item: Keep, Cancel or Dispute, with channel-specific cancellation steps and a dispute message draft.
- Export the report as PDF.

**Out of scope**

- Account Aggregator integration (planned for v2, so no manual upload is needed).
- Cancelling mandates directly through UPI apps or card networks.
- Mobile apps; the web app is responsive for phone browsers.
- Ongoing monitoring and monthly alerts (v2).

**User flow**

1. The user lands on the page and sees a sample report and a privacy promise.
2. The user uploads one or more statements and confirms consent.
3. The app parses transactions and shows progress.
4. The report lists each recurring payment with merchant, channel, frequency, amount, yearly cost and any flag.
5. The user marks each item Keep, Cancel or Dispute.
6. For Cancel, the app shows steps for that channel (for example: open your UPI app, go to AutoPay or mandates, find the merchant, revoke).
7. For Dispute, the app drafts a message to the bank with the dates and amounts.
8. The user downloads a one-page summary with the savings from items marked Cancel.

## Functional requirements

The governing rule: recurrence detection is deterministic code; the LLM only names merchants, classifies categories and writes explanations, so every amount and date shown comes straight from the statement.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Parse statement PDFs and CSVs into transactions: date, description, debit, credit, balance | Must |
| FR-2 | Unlock password-protected PDFs in the browser; never send the password to the server | Must |
| FR-3 | Detect recurring debits: same normalised merchant, similar amount, regular interval (weekly, monthly, quarterly, yearly) | Must |
| FR-4 | Identify the channel from the narration: UPI AutoPay, card standing instruction, NACH or ECS, other | Must |
| FR-5 | Normalise cryptic narrations to a readable merchant name and category using the LLM, with the raw narration shown alongside | Must |
| FR-6 | Flag: price increase, duplicate within one cycle, debit after a gap of 2 or more cycles, unrecognised merchant | Must |
| FR-7 | Compute monthly and yearly cost per item and in total | Must |
| FR-8 | Keep, Cancel or Dispute per item, with channel-specific cancellation steps | Must |
| FR-9 | Draft a dispute message to the bank with transaction dates, amounts and reference numbers | Must |
| FR-10 | Export the report as PDF | Should |
| FR-11 | Delete all uploaded data at session end unless the user opts in to save | Must |
| FR-12 | Account Aggregator import and monthly alerts | Could (v2) |

**Flag categories**

| Flag | Rule | Suggested action |
| --- | --- | --- |
| Price increase | Latest amount higher than the previous cycle by more than 5% | Check whether the plan changed; downgrade or cancel |
| Duplicate | Two debits from the same merchant in one cycle | Dispute the extra debit |
| Possibly unused | User marks the service unused, or a debit appears after a long gap | Cancel |
| Unrecognised | Merchant cannot be named with confidence | Ask the user; dispute if unknown |
| Charged after cancel | User says they cancelled but debits continue | Dispute and revoke the mandate |

**Output schema per recurring item**

```json
{
  "merchant": "Streaming service",
  "raw_narration": "UPI-AUTOPAY-XXXXXXXX-MANDATE-REF",
  "category": "entertainment",
  "channel": "upi_autopay",
  "frequency": "monthly",
  "amounts": [{"date": "2026-09-05", "amount": 199}, {"date": "2026-10-05", "amount": 199}, {"date": "2026-11-05", "amount": 249}],
  "yearly_cost": 2988,
  "flags": [{"type": "price_increase", "detail": "199 to 249 in November"}],
  "merchant_confidence": "medium",
  "cancel_steps": ["Open the UPI app used for this mandate", "Go to AutoPay or mandates", "Select the merchant and revoke"],
  "explanation": "This charges you every month. The price went up by Rs 50 in November."
}
```

The values above are illustrative.

## Architecture and tech stack

Parsing, recurrence detection, flags and costs are plain code; Claude only names merchants, assigns categories and writes explanations from masked narrations.

&#91;embedded content: statement-to-report pipeline · browser unlock, 6 steps, 3 actions\]

The PDF password never leaves the browser, and the LLM never sees account numbers, names or balances.

| Layer | Choice | Why |
| --- | --- | --- |
| Frontend | Next.js web app, responsive | Upload, report and guided actions; works in phone browsers |
| PDF unlock | pdf.js in the browser | Password stays on the device |
| Parsing | Python with pdfplumber or camelot; per-bank templates plus an LLM fallback for unknown layouts | Exact amounts and dates |
| Detection and flags | Python rules (pandas) | Deterministic, testable, explainable |
| LLM | Claude API | Turns cryptic narrations into merchant names, categories and plain-language explanations |
| Backend | FastAPI | Same language as the parser and eval harness |
| Storage | None by default; Postgres only for opted-in saved reports | Privacy first |
| Hosting | Vercel (frontend) plus a container for the Python service | Simple deploys for the demo |
| Eval | pytest harness plus golden-set statements | Runs on every parser, rule or prompt change |

## AI eval plan

The numbers must be exact and the recurring list complete; a missed mandate means money keeps leaving the account unseen.

**Golden set.** 30 to 40 real statements, collected with written consent and anonymised before labelling:

- At least 5 formats per major bank, PDF and CSV, including password-protected files.
- Each statement labelled with every recurring item: merchant, channel, frequency and flags.
- Hard cases: annual subscriptions seen only once in 12 months, amounts that vary (utility bills, SIPs), EMIs, and one-off payments to the same merchant.

| Metric | How it is measured | MVP target |
| --- | --- | --- |
| Parsing accuracy | Transactions extracted with correct date and amount | 99% or higher |
| Recurring recall | Labelled recurring items found | 95% or higher |
| Recurring precision | Found items that are truly recurring | 90% or higher |
| Channel accuracy | Correct UPI AutoPay, card, NACH or other | 90% or higher |
| Merchant naming | Readable name judged correct by a reviewer | 85% or higher |
| Flag accuracy | Correct flags against the labelled set | 85% or higher |
| Explanation quality | Two reviewers score clarity and correctness, 1 to 5 | Average 4 or higher |

These targets are starting proposals to be revised after the first eval run.

**How it runs**

- A pytest harness runs the full golden set on every parser, rule or prompt change; any drop in parsing accuracy or recurring recall blocks release.
- Amounts and dates in the report are checked against the parsed transactions by code, never by the LLM.
- Low-confidence merchants go to an "Is this yours?" prompt instead of a guess.

## Product success metrics

The north-star metric is yearly savings identified and acted on: the yearly cost of items users mark Cancel or Dispute.

| Type | Metric | Why it matters |
| --- | --- | --- |
| North star | Yearly rupees saved per user (items marked Cancel or Dispute) | Ties the product to money the user keeps |
| Activation | Share of visitors who upload a statement and reach the report | Tests whether the privacy promise earns trust |
| Value | Share of reports with at least one item marked Cancel or Dispute | Shows the audit finds something worth acting on |
| Follow-through | Share of users who confirm the cancellation worked (prompt after 7 days) | Tests whether the guidance actually works |
| Guardrail | Wrong amounts or missed mandates reported by users per 100 reports | Trust collapses if numbers are wrong |
| Retention | Share of users who return to audit again within 90 days | Validates a monthly-alert subscription in v2 |
| Growth | Share of users who share their savings summary | Drives word-of-mouth |

## Risks, responsible AI and DPDP compliance

Bank statements are among the most sensitive files a person owns, so privacy is the product's first feature, not a footnote.

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Statement data leaks | Severe harm to users; end of the product | Process in memory; delete files at session end by default; encryption in transit and at rest; no data used for training |
| PDF password exposed | Account details at risk | Unlock in the browser; the password never leaves the device |
| LLM sees full account details | Unneeded exposure under the DPDP Act | Send only merchant narrations to the LLM, with account numbers, names and balances masked |
| Wrong amount or date shown | User acts on false information | All numbers computed by code from parsed rows; the LLM never writes numbers |
| Missed mandate | Money keeps leaving unseen | Recall-first detection; "Anything missing?" prompt on every report |
| Outdated cancellation steps | User gets stuck | Steps kept in an editable content file per channel and app; user feedback button on each step |
| User treats a dispute draft as legal advice | Misplaced expectations | Clear note that the bank decides; link to the bank's official grievance process |
| Consent not recorded | DPDP non-compliance | Explicit consent screen; logged consent with purpose and retention period |

## Go-to-market and business model

Launch with a free one-time audit, then charge for ongoing monitoring once Account Aggregator import removes the manual upload.

**Positioning.** "Find every subscription draining your account. Cancel the ones you don't use."

**Channels**

- Shareable savings card ("I found ₹4,200 a year in forgotten subscriptions") after each audit.
- Short videos on how to find and revoke UPI AutoPay mandates in popular apps, linking to the free audit.
- Personal finance creators and newsletters.
- SEO pages for searches like "how to cancel UPI AutoPay" for each major app and service.

**Business model (hypotheses to test)**

| Model | Customer | What they pay for |
| --- | --- | --- |
| Free audit | Individual users | Nothing; drives reach and trust |
| Premium monitoring | Individual users | Monthly alerts for new mandates, price increases and duplicates (v2, via Account Aggregator) |
| Family plan | Households | Audits across several family accounts |
| White-label audit | Banks and neobanks | A "subscription manager" inside their app; fewer AutoPay complaints |

Price points are set after testing willingness to pay with the first 100 users.

## Build plan and demo

The MVP takes two weeks; the parser and the golden set come first, because every later step depends on correct transactions.

1. **Days 1 to 3: data.** Collect 30 to 40 real statements across the five launch banks' formats with written consent, anonymise them, label recurring items and flags, lock the output schema.
2. **Days 4 to 6: parsing.** Build PDF and CSV parsers with browser-side unlocking; reach 99% parsing accuracy on the golden set.
3. **Days 7 to 9: detection.** Build recurrence detection, channel identification and flags in code; add Claude for merchant naming, categories and explanations.
4. **Days 10 to 12: web app.** Upload page, report view, Keep, Cancel or Dispute actions, cancellation steps, dispute drafts and PDF export.
5. **Days 13 to 14: submission.** Final eval report, privacy review, a 3-minute demo video and the submission deck.

**Demo script (3 minutes)**

1. Show the landing page and the privacy promise; upload a password-protected anonymised statement, unlocked in the browser.
2. Show the report: 9 recurring items and the yearly total.
3. Open a flagged price increase and a duplicate debit.
4. Mark two items Cancel and show the UPI AutoPay revoke steps.
5. Mark the duplicate Dispute and show the drafted message to the bank.
6. Download the savings summary; close on the eval table.

**Decisions**

- Launch bank formats: HDFC Bank, SBI, ICICI Bank, Axis Bank and Union Bank of India.
- Hosting: the Next.js frontend on Vercel, with parsing, detection and the Claude calls in a separate Python (FastAPI) service.
- Eval data: anonymised real statements, collected with written consent that names the purpose and retention period. Names, account numbers, addresses and UPI IDs are replaced with placeholders before labelling, and the originals are deleted once anonymised; amounts, dates and narration patterns are kept.

## Sources

- [RBI asks NPCI to review rise in UPI Autopay debit complaints](https://www.angelone.in/news/market-updates/rbi-asks-npci-to-review-rise-in-upi-autopay-debit-complaints-report), Angel One, February 2026
