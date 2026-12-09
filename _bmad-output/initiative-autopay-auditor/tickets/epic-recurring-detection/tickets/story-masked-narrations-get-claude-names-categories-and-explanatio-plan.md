---
title: 'Masked narrations get Claude names, categories and explanations'
type: feature
ticket: '3'
created: '2026-12-09'
status: built
baseline_revision: '4f2b0d7'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
  - eval/golden/README.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E03-REQ-14..21; OKR-5, OKR-6, OKR-7; INV-3, INV-4, INV-5, INV-6, INV-9, INV-10

**Problem:** Recurring items show cryptic narrations. Claude can name them, but only masked text may reach it, its output must never carry numbers, and the report must not break when it fails.

**Approach:** A deterministic masker produces the only text enrich accepts. Enrich batches items to Claude, validates replies with a schema, replaces any text holding an amount or date with a code-built template, and falls back to the raw narration with low confidence. Low confidence raises `unrecognised` and an Is this yours marker. The harness gets `llm` tests for naming and explanation output.

## Boundaries & Constraints

**Always:** INV-5 and INV-6 only masked text goes to Claude; INV-4 and INV-3 no amount or date from Claude reaches a field; INV-10 low confidence asks the user; INV-9 nothing goes to training; at most 5 requests per Session, 25 items per request, 20 s timeout, 1 retry; prompts and replies are never logged; the report never blocks on Claude (AD spine AI boundaries).

**Never:** the Is this yours screen (E04); the LLM fallback parser; changing grouping, cost or the three code flags; sending amounts, dates or balances to Claude.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E03-REQ-14 | Mask | Digit runs of 4+, UPI handle, holder name | Placeholders in place of each | Unmasked input to enrich raises |
| E03-REQ-15 | Enrich | Fake client | One request per 25 items, only masked narrations; reply sets merchant, category, explanation, confidence | No error expected |
| E03-REQ-16 | Numbers in reply | Explanation holds an amount or date | Field replaced by a code-built template | Output fields never carry the Claude number |
| E03-REQ-17 | Failure | Timeout, API error, invalid JSON, missing item | Raw narration, low confidence, report still returned | One retry, then fallback |
| E03-REQ-18 | Low confidence | `XYZPAY 0042` | `unrecognised` flag and Is this yours marker | No error expected |
| E03-REQ-19 | Spend | 130 items | At most 5 requests per Session across calls | Items beyond the budget get the fallback |
| E03-REQ-20 | Naming gate | `pytest eval/ -m llm` with a key | OKR-5 scored against golden merchants | Skipped without a key |
| E03-REQ-21 | Explanations | `pytest eval/ -m llm` | Explanations written to a file for two reviewers | Skipped without a key |

</frozen-after-approval>

## Code Map

- `services/api/autopay/mask.py` -- new: `Masked` type and `mask()`
- `services/api/autopay/enrich.py` -- new: client protocol, Anthropic client, batching, validation, fallback
- `services/api/autopay/models.py` -- add `is_this_yours` to `RecurringItem`
- `services/api/autopay/api/{app,sessions}.py` -- enrich in the recurring route; per-Session cache and call count
- `eval/harness.py`, `eval/test_golden.py` -- naming score, `llm` tests, explanation file
- `services/api/pyproject.toml` -- `anthropic` dependency

## Tasks & Acceptance

**Execution:**
- [x] `mask.py` and its unit tests -- digit runs, UPI handles, names; `Masked` marker
- [x] `enrich.py` -- batch, schema, number stripping, fallback, spend limits
- [x] `app.py`, `sessions.py`, `models.py` -- wire enrich into recurring items, cache per Session
- [x] `test_enrich.py` -- one test per matrix row with a fake client, plus a scan of captured requests for the fixture's account number, holder name and UPI IDs
- [x] `harness.py`, `test_golden.py` -- OKR-5 score, `llm` tests, explanation file

**Acceptance Criteria:**
- E03-REQ-14 (INV-6): WHEN any request reaches the client, it shall hold no digit run of four or more, UPI handle or holder name.
- E03-REQ-16 (INV-4): WHEN a reply holds a digit or currency marker in an explanation, the API shall return the code-built template instead.
- E03-REQ-19: WHEN a Session fetches items repeatedly, the API shall make at most five Claude requests in total.

## Implementation Notes

Implemented directly. New: `mask.py`, `enrich.py`, `holder_name()` in ingest (reads the PDF header; CSV exports have none), `anthropic==2.18.0`. The default client reads `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` (default `claude-haiku-5-5`); with no key every item takes the fallback. Claude replies are accepted fenced or plain. Nothing ran against the real API: the three `llm` tests skip without a key.

## Plan Change Log

## Review Triage Log

Quick review, 11 findings: 0 high, 6 medium, 4 low, 1 rejected.

| Verdict | Route | Finding and evidence |
|---|---|---|
| medium | patch | The API passed no holder name to the masker. `holder_name()` now reads the PDF header, the Session keeps it, and a production-path test scans the requests. |
| medium | patch | The masker left parts of hyphenated or capitalised handles and ignored name parts. Two-pass handle masking and per-word name masking; tests added. |
| medium | patch | A bare amount, written date or number word passed in a name, category or explanation. Names may hold only digits the code saw in the narration; categories are letters only; number words and month names fall to the template. |
| medium | patch | The unmasked-input guard sat inside the retry `try`, so a `TypeError` was swallowed. The prompt is now built outside it. |
| medium | patch | A failed batch was cached for the whole Session. Only Claude-answered items are cached; failures retry on the next fetch while budget remains. |
| medium | patch | The request budget had no lock and the route runs in a threadpool. One lock now guards the enrich step. |
| low | patch | A fenced JSON reply failed parsing and spent two requests. Fences are stripped. |
| low | patch | OKR-5 counted the cryptic item as named. It now counts only items not labelled unrecognised; OKR-6 asks-when-labelled accuracy is scored separately and checked in the `llm` test. |
| low | patch | The request scan skipped UPI ids and ran with a name the API never passed. The production-path test scans for handles and the holder. |
| low | patch | No Claude request log. One count-only log line per enrich. |
| low | reject | The fallback shows the extracted merchant name instead of the raw narration. `raw_narration` stays in the item beside it; the extracted name is the narration's merchant part. |

## Design Notes

- The holder name comes from the PDF header (`holder_name`) and is masked as the full name and each word of it. CSV-only sessions have no holder name, recorded in deferred work.
- Claude receives id, masked narration, channel and frequency only: no amounts, dates or balances.
- Template: "{name} is charged {every month}. It costs Rs {yearly} a year." built from code values.
- Without `ANTHROPIC_API_KEY` every item takes the fallback, so the app works offline.
- OKR-5 proxy: the enriched name must contain the golden merchant's first word; labels hold no separate readable name.

## Verification

**Commands:**
- `uv run --project services/api pytest eval/ services/api/tests -q` -- expected: all pass; `llm` tests skipped without a key
