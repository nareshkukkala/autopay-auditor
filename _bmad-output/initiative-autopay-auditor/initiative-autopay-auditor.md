---
type: initiative
title: "AutoPay Auditor MVP"
parent: none
okrs: [OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7, OKR-8, OKR-9, OKR-10, OKR-11]
sources:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - input/PRD AutoPay Auditor.md
companions:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
after: []
risk: high
---

# AutoPay Auditor MVP

## Description

A user uploads up to 12 months of bank statements and gets every recurring debit with channel, flags and yearly cost, then follows guided steps to cancel or dispute each one; nothing is stored after the session. Derived from the [initiative PRD](prd-autopay-auditor.md) and built under the [architecture spine](arch-spine-autopay-auditor.md).

## Outcome

Salaried professionals, family finance managers and helpers see every recurring debit with its yearly cost and act on unwanted ones, with numbers they can trust (OKR-1, OKR-2) and savings they keep (OKR-8).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Parsing accuracy: transactions with correct date and amount | none | 98% | 99% | 99.8% | Golden-set harness, every change | E02 (E01 measures) |
| OKR-2 | Recurring recall | none | 92% | 95% | 98% | Golden-set harness, every change | E03 (E01 measures) |
| OKR-3 | Recurring precision | none | 85% | 90% | 95% | Golden-set harness, every change | E03 (E01 measures) |
| OKR-4 | Channel accuracy | none | 85% | 90% | 97% | Golden-set harness, every change | E03 (E01 measures) |
| OKR-5 | Merchant naming judged correct | none | 80% | 85% | 92% | Golden-set harness, `llm` marker | E03 (E01 measures) |
| OKR-6 | Flag accuracy | none | 80% | 85% | 92% | Golden-set harness, every change | E03 (E01 measures) |
| OKR-7 | Explanation quality, 1–5 | none | 3.5 | 4.0 | 4.5 | Two reviewers, `llm` marker | E03, E04 |
| OKR-8 | Median yearly ₹ marked Cancel or Dispute per report | none | ₹1,000 | ₹2,500 | ₹4,200 | Product analytics, weekly | E03, E04, E05 |
| OKR-9 | Visitors who upload and reach the report | none | 15% | 25% | 40% | Product analytics, weekly | E02, E04 |
| OKR-10 | Reports with one or more Cancel or Dispute | none | 40% | 60% | 75% | Product analytics, weekly | E03, E04 |
| OKR-11 | Users who confirm cancellation worked (7-day prompt) | none | 30% | 50% | 70% | Product analytics, weekly | E04 |

Counter-metric: wrong amounts or missed mandates reported per 100 reports, Passable ≤ 3, Good ≤ 1 (owner E04 feedback, measured weekly).

## Capabilities

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-1 | Golden-set eval: labelled statements and a harness grading every change | E01 | OKR-1..OKR-7 (measures) |
| CAP-2 | Statement ingestion: consent, upload, browser unlock, PDF/CSV parsing | E02 | OKR-1, OKR-9 |
| CAP-3 | Recurring intelligence: detection, channel, flags, costs, masked Claude naming | E03 | OKR-2..OKR-8, OKR-10 |
| CAP-4 | Report and guided actions: Keep/Cancel/Dispute, steps, dispute drafts | E04 | OKR-8..OKR-11 |
| CAP-5 | Savings export: one-page summary and PDF | E05 | OKR-8 |
| CAP-6 | Privacy lifecycle: consent log, session deletion, masking | E02, E03 | counter-metric |
| E01 | Golden set and eval harness | epic-golden-set-eval | OKR-1..OKR-7 |
| E02 | Statement ingestion | epic-statement-ingestion | OKR-1, OKR-9 |
| E03 | Recurring detection and naming | epic-recurring-detection | OKR-2..OKR-8, OKR-10 |
| E04 | Report and guided actions | epic-report-actions | OKR-8..OKR-11 |
| E05 | Savings summary export | epic-savings-export | OKR-8 |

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

## Done when

- The golden-set harness reports OKR-1..OKR-6 at Good and OKR-7 at 4.0 or higher, with INV-11 enforced on every change.
- A user completes the audit-and-cancel and dispute-a-duplicate journeys on a password-protected demo statement in a phone browser.
- A test shows no PDF password, unmasked narration or session data outlives the Session (INV-1, INV-2, INV-5, INV-8).
- The savings summary PDF shows the yearly savings from items marked Cancel, matching the report's numbers (INV-3).
- Product analytics record OKR-8..OKR-11 events from launch.

## Boundaries

- Non-goal: cancelling mandates on the user's behalf or connecting to payment apps or card networks.
- Non-goal: recovering money from banks or merchants; budgeting or general expense tracking.
- Non-goal: native mobile apps; Account Aggregator import and monthly alerts (v2).
- Non-goal: opt-in saved reports in Postgres (after launch); business/personal split for freelancers.
- Touch point: Claude API — merchant name, category, explanation from masked narrations; owner: E03.
- Touch point: bank grievance pages — outbound link only; owner: E04.

## References

- prd — _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md, section Epic map
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md, section Invariants and decisions
- source — input/PRD AutoPay Auditor.md

## Notes

- Decision: 2026-12-08 — Sprint 1 golden set is synthetic per launch-bank format; anonymised real statements replace it before launch.
- Decision: 2026-12-08 — Opt-in saved reports deferred past MVP; business/personal split not in MVP.
- Decision: 2026-12-08 — Epic split adopted verbatim from the PRD Epic map; build starts with E02 and E01 together.
- Decision: 2026-12-08 — Browser decrypts with qpdf-wasm; default Claude model claude-haiku-5-5 in config (spine AD-1, AI section).
- Decision: 2026-12-08 — E01 and E02 interleave by story (golden statements → API and HDFC parser → harness → other banks → web upload); the epic-level order conflict is intended.
- Open question: How long the consent log keeps each line (DPDP retention period); owner: user; needed before E02 ships.
- Open question: Are the proposed product bands for OKR-8..OKR-11 right; owner: user; needed before launch.
- Open question: Collect 30–40 consented, anonymised real statements; owner: user; needed before launch.
