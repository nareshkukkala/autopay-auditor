---
title: "AutoPay Auditor MVP — Architecture Spine"
template: arch-spine
label: "Architecture Spine"
version: 1.0.0
status: final
created: "2026-12-08"
updated: "2026-12-08"
sources:
  - _bmad-output/initiative-autopay-auditor/prd-autopay-auditor.md
  - input/PRD AutoPay Auditor.md
---

# AutoPay Auditor MVP — Architecture Spine

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants) — PRD links, OKR bounds, INV list
- [Coupling radar](#coupling-radar) — cross-epic signals
- [Design paradigm and boundaries](#design-paradigm-and-boundaries) — two deployables, pipeline modules
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries) — what Claude may and may not do
- [Invariants and decisions](#invariants-and-decisions) — AD-1..AD-11
- [Consistency conventions](#consistency-conventions) — money, dates, naming, errors
- [Stack](#stack) — pinned versions
- [Structural seed and operations](#structural-seed-and-operations) — repo layout, deploy, cost caps, ERD
- [Contract index](#contract-index) — Transaction, Report JSON, golden labels
- [Capability map](#capability-map) — epic to module
- [Explicitly deferred decisions](#explicitly-deferred-decisions) — left to epics
- [Open questions](#open-questions) — consent retention period

## Context and inherited invariants

Builds on the [Initiative PRD](prd-autopay-auditor.md) and the [source PRD](../../input/PRD%20AutoPay%20Auditor.md). Greenfield monorepo; no parent enterprise architecture.

- **OKR bounds this spine must clear:** parsing accuracy (OKR-1) Passable 98% / Good 99%; recurring recall (OKR-2) 92% / 95%; recurring precision (OKR-3) 85% / 90%; channel accuracy (OKR-4) 85% / 90%; merchant naming (OKR-5) 80% / 85%; flag accuracy (OKR-6) 80% / 85%; explanation quality (OKR-7) 3.5 / 4.0.
- **Invariants inherited:** password stays on device (INV-1), no password on server (INV-2), code writes every number (INV-3), LLM writes no numbers (INV-4), masked LLM input (INV-5), masking scope (INV-6), consent first (INV-7), session deletion (INV-8), no training use (INV-9), ask don't guess (INV-10), release gate (INV-11), dispute is not legal advice (INV-12).
- **Shared nouns used verbatim:** Statement, Transaction, Narration, Recurring item, Channel, Flag, Action, Report, Savings summary, Consent record, Session, Golden statement.

## Coupling radar

| Signal | Epics | Settled by |
| --- | --- | --- |
| Transaction shape is consumed by detection and by the eval harness | E02, E01, E03 | AD-4, Contract index |
| Session lifecycle and deletion cut across upload, report and export | E02, E04, E05 | AD-3 |
| Per-item report JSON (source PRD output schema) feeds the web report and export | E03, E04, E05 | AD-11 |
| Golden labels must name the same Channel and Flag values detection emits | E01, E03 | Consistency conventions |
| Masking precedes every Claude API call, including the LLM fallback parser | E02, E03 | AD-6 |

## Design paradigm and boundaries

Two deployables and a linear, deterministic pipeline. The web app is a thin client: it unlocks, uploads, renders and records Actions. The Python service owns every number.

| Module | Location | Owns |
| --- | --- | --- |
| Web app | `apps/web` | Consent screen, browser unlock, upload, report view, Actions UI |
| API layer | `services/api/autopay/api` | HTTP endpoints, Session store, consent log |
| Ingest | `services/api/autopay/ingest` | Per-bank PDF and CSV parsers → Transaction |
| Detect | `services/api/autopay/detect` | Recurrence grouping, Channel, Flag, costs |
| Mask | `services/api/autopay/mask` | Narration masking before any Claude API call |
| Enrich | `services/api/autopay/enrich` | Claude API calls: merchant name, category, explanation |
| Report | `services/api/autopay/report` | Report JSON, savings summary numbers, PDF export |
| Eval | `eval/` | Golden statements, labels, pytest harness, thresholds |

```mermaid
flowchart LR
  W[apps/web] -->|HTTPS JSON + file| API[api]
  API --> ING[ingest] --> DET[detect] --> MSK[mask] --> ENR[enrich] --> REP[report]
  ENR -->|masked narrations only| C[(Claude API)]
  EVAL[eval harness] -.->|imports| ING
  EVAL -.->|imports| DET
  EVAL -.->|imports| ENR
```

Dependencies point one way: `api` calls the pipeline; pipeline modules never import `api`; `eval` imports pipeline modules directly, never over HTTP. Telemetry: the service logs per-session counts (transactions parsed, items found, LLM calls, latency) without narrations, which feeds OKR-9 and the counter-metric.

## AI and probabilistic boundaries

- **Deterministic:** parsing, recurrence detection, Channel, Flag, every amount, date and total (INV-3), masking, session deletion.
- **Probabilistic (Claude API):** merchant name, category, plain-language explanation, merchant confidence; and, as a stretch, the LLM fallback parser for unknown layouts.
- **Model routing:** model ID comes from config `ANTHROPIC_MODEL`, default `claude-haiku-5-5`. Escalate to a larger tier only when merchant naming (OKR-5) or explanation quality (OKR-7) misses Good on the golden set.
- **Fallbacks:** on timeout, API error or output that fails schema validation, the service shows the raw narration, sets merchant confidence to low and raises the "Is this yours?" prompt (INV-10). The report never blocks on the Claude API.
- **Fallback parser rows:** IF the LLM fallback parser returns rows, THEN the service shall check each row against the statement's running balance and drop rows that do not reconcile.
- **Eval gates:** OKR-5 and OKR-7 run in the golden-set harness under a separate `llm` marker; INV-11 blocks release on OKR-1 or OKR-2 below Passable.
- **Spend breakers:** at most 1 batched enrich call per 25 Recurring items, at most 5 Claude API calls per Session, 20 s timeout, 1 retry. Prompts and responses are not logged.

## Invariants and decisions

### AD-1 — Browser decrypts with qpdf-wasm
- **Binds:** E02
- **Prevents:** a password reaching the server (INV-1, INV-2), and a parser that cannot open encrypted files.
- **Rule:** The web app shall decrypt password-protected PDFs with qpdf-wasm in the browser and upload the unencrypted PDF. The API shall reject any request field named or containing `password`.
- **Why:** pdf.js reads encrypted PDFs but does not write a decrypted copy [ASSUMPTION: from memory of the pdf.js API]; qpdf-wasm is ISC-licensed, while MuPDF.js is AGPL. [ADOPTED: user decision 2026-12-08]

### AD-2 — Browser uploads straight to the Python service
- **Binds:** E02, E04, E05
- **Prevents:** statement bytes transiting Vercel functions (payload size limits, an extra hop holding sensitive data).
- **Rule:** The web app shall call the Python service directly over HTTPS with CORS restricted to the web app's origin.

### AD-3 — In-memory Session with three end triggers
- **Binds:** E02, E04, E05
- **Prevents:** statement data outliving the Session (INV-8).
- **Rule:** The API shall hold Session data only in process memory, keyed by a random UUIDv4. The API shall delete a Session on "Delete my data", after report export, or after 30 minutes idle. Statement bytes shall never touch disk; parsers read from memory buffers.
- **Why:** one container instance is enough for MVP load; a second instance requires sticky sessions or a shared store, which is a deferred decision. [ADOPTED]

### AD-4 — Money as Decimal, dates as ISO dates
- **Binds:** all
- **Prevents:** float rounding errors in amounts and costs, which would break parsing accuracy (OKR-1) and INV-3.
- **Rule:** The service shall hold every amount as `Decimal` in rupees with 2 decimal places. JSON shall carry amounts as strings (`"249.00"`) and dates as `YYYY-MM-DD`.

### AD-5 — One pipeline order
- **Binds:** E02, E03
- **Prevents:** unmasked data reaching the Claude API, or LLM output reaching numeric fields.
- **Rule:** The service shall run ingest → detect → mask → enrich → report in that order. Enrich shall accept only masked narrations and return only `merchant`, `category`, `explanation`, `merchant_confidence`.

### AD-6 — Deterministic masker
- **Binds:** E02, E03
- **Prevents:** account numbers, names, balances or UPI IDs reaching the Claude API (INV-5, INV-6).
- **Rule:** The mask module shall replace digit runs of 4 or more, UPI handles (`x@y`), and the account holder name from the statement header with placeholders. The mask module shall have its own unit tests, and the enrich module shall refuse any narration that the masker did not produce.

### AD-7 — LLM output is validated, numbers stripped
- **Binds:** E03
- **Prevents:** Claude-written amounts or dates in the report (INV-4).
- **Rule:** The enrich module shall validate Claude output with a Pydantic schema. IF a returned text field contains a currency amount or date, THEN the enrich module shall replace that field with a template explanation built from code values.

### AD-8 — Consent log as append-only JSONL
- **Binds:** E02
- **Prevents:** processing without recorded consent (INV-7), and personal data in the log.
- **Rule:** The API shall append one JSON line per consent with session UUID, purpose, retention period, consent text version and UTC timestamp. The line shall hold no name, account or file data. The API shall refuse upload for a Session without a consent line. [ADOPTED]

### AD-9 — Per-bank parser plugins
- **Binds:** E02, E01
- **Prevents:** one parser growing branches for every layout, and banks breaking each other's accuracy.
- **Rule:** Each launch bank shall have one module in `ingest/banks/` exposing `detect(pdf) -> bool` and `parse(pdf) -> list[Transaction]`. CSV parsing follows the same interface. The LLM fallback parser is the last plugin and runs only when no bank module matches.

### AD-10 — Golden-set harness owns the release gate
- **Binds:** E01, all
- **Prevents:** a parser, rule or prompt change that lowers accuracy reaching users (INV-11).
- **Rule:** `pytest eval/` shall read Passable and Good bands from `eval/thresholds.toml` and fail below Passable. The default run covers deterministic metrics (OKR-1..OKR-4, OKR-6); the `llm` marker covers OKR-5 and OKR-7.
- **Why:** Sprint 1 uses synthetic golden statements generated per launch-bank layout (reportlab, pikepdf for password-protected copies); real anonymised statements replace them later without harness changes. [ADOPTED]

### AD-11 — The API owns every number in the report and export
- **Binds:** E03, E04, E05
- **Prevents:** the web app computing totals or savings that disagree with the report (INV-3).
- **Rule:** The web app shall post Actions to the API and render the totals that the API returns. The web app shall not sum amounts.

## Consistency conventions

| Concern | Convention |
| --- | --- |
| Money | `Decimal`, rupees, 2 dp; JSON string `"249.00"` (AD-4) |
| Dates | `YYYY-MM-DD`; timestamps UTC ISO 8601 |
| IDs | Session: UUIDv4; Recurring item: stable hash of normalised merchant + channel |
| Enum values | Channel: `upi_autopay`, `card_si`, `nach_ecs`, `other`. Flag: `price_increase`, `duplicate`, `possibly_unused`, `unrecognised`, `charged_after_cancel`. Action: `keep`, `cancel`, `dispute`. Frequency: `weekly`, `monthly`, `quarterly`, `yearly` |
| Bank codes | `hdfc`, `sbi`, `icici`, `axis`, `union` |
| Python naming | snake_case modules; Pydantic models in `autopay/models.py` |
| Web naming | TypeScript types generated from the API's OpenAPI schema; no hand-copied types |
| Errors | JSON `{ "error": { "code": "<snake_case>", "message": "<plain text>" } }`; no narration or amounts in error text |
| Logging | Counts and timings only; never narrations, amounts, names or file names |
| Config | Environment variables; `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `ALLOWED_ORIGIN`, `SESSION_IDLE_MINUTES=30` |

## Stack

Versions checked against npm and PyPI on 2026-12-08.

| Name | Version |
| --- | --- |
| Python | 3.13 |
| FastAPI | 0.165.2 |
| Uvicorn | 0.56.0 |
| Pydantic | 2.14.4 |
| python-multipart | 0.0.34 |
| pdfplumber | 0.11.11 |
| camelot-py | 2.2.0 |
| pandas | 3.1.2 |
| anthropic (Python SDK) | 2.18.0 |
| pytest | 9.2.0 |
| reportlab (dev, synthetic statements) | 5.1.3 |
| pikepdf (dev, encrypted fixtures) | 10.18.4 |
| Next.js | 16.5.1 |
| React | 19.3.1 |
| TypeScript | 7.0.2 |
| pdfjs-dist (preview, password check) | 6.5.438 |
| @neslinesli93/qpdf-wasm (decrypt) | 0.3.1 |
| uv (Python package manager) | installed |

## Structural seed and operations

**Repo scaffold**

```text
apps/web/                 Next.js app (Vercel)
services/api/
  autopay/
    api/                  FastAPI app, session store, consent log
    ingest/banks/         hdfc.py sbi.py icici.py axis.py union.py csv.py
    detect/  mask/  enrich/  report/
    models.py             Transaction, RecurringItem, Report
  tests/                  unit tests per module
  pyproject.toml          uv-managed
eval/
  golden/<bank>/          statement files + labels.json
  generate_synthetic.py   synthetic golden statements
  thresholds.toml         Passable / Good bands
  test_golden.py          the harness
```

**Deploy.** Web app on Vercel; Python service as one container (any container host) with HTTPS. Environments: local and one demo environment. No database in MVP.

**Operational envelope.** Single container instance (AD-3). Upload limit 10 MB per file, 12 files per Session [ASSUMPTION]. Claude API spend capped per Session (AI section). The golden-set harness runs on every change; INV-11 blocks release.

```mermaid
erDiagram
  SESSION ||--|| CONSENT_RECORD : requires
  SESSION ||--|{ STATEMENT : holds
  STATEMENT ||--|{ TRANSACTION : yields
  RECURRING_ITEM }|--|{ TRANSACTION : groups
  RECURRING_ITEM ||--o{ FLAG : carries
  RECURRING_ITEM ||--o| ACTION : gets
  REPORT ||--|{ RECURRING_ITEM : lists
```

## Contract index

| Contract | Status | Owning epic | Canonical path |
| --- | --- | --- | --- |
| Transaction model | Sprint 1 | E02 | `services/api/autopay/models.py` |
| Golden label format | Sprint 1 | E01 | `eval/golden/README.md` |
| Recurring item and Report JSON (source PRD output schema) | Stubbed | E03 | `services/api/autopay/models.py` |
| HTTP API (OpenAPI) | Stubbed | E02 starts, E04 extends | generated by FastAPI at `/openapi.json` |

## Capability map

| Epic | Location | Governing decisions |
| --- | --- | --- |
| E01 Golden set and eval harness | `eval/` | AD-9, AD-10, conventions (enums, bank codes) |
| E02 Statement ingestion | `apps/web` (consent, unlock, upload), `autopay/api`, `autopay/ingest` | AD-1, AD-2, AD-3, AD-4, AD-8, AD-9 |
| E03 Recurring detection and naming | `autopay/detect`, `autopay/mask`, `autopay/enrich` | AD-4, AD-5, AD-6, AD-7 |
| E04 Report and guided actions | `apps/web`, `autopay/report` | AD-3, AD-11 |
| E05 Savings summary export | `autopay/report` | AD-3, AD-11 |

## Explicitly deferred decisions

| Decision | Owner | Revisit when |
| --- | --- | --- |
| Exact recurrence-detection tolerances (amount variance, interval jitter) | E03 | Golden set shows recall below Good |
| Enrich prompt and batching shape | E03 | First LLM eval run |
| Report endpoint payloads beyond the source PRD schema | E04 | E04 inception |
| Cancellation-step content file format | E04 | E04 inception |
| PDF export library | E05 | E05 inception |
| Shared Session store (Redis) for more than one instance | Winston | Load needs a second container |
| Postgres for opt-in saved reports | Winston | Post-launch opt-in save |

## Open questions

- **Consent retention period:** how long the consent log keeps a line (DPDP needs a stated period). User to decide before E02 ships.
