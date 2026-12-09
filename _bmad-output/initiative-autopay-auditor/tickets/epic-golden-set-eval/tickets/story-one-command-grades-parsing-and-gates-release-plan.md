---
title: 'One command grades parsing and gates release'
type: feature
ticket: '2'
created: '2026-12-09'
status: built
baseline_revision: 'c779226'
route: full
route_source: auto
risk: medium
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

**Traces:** E01-REQ-06, E01-REQ-07, E01-REQ-08, E01-REQ-09, E01-REQ-10, INV-11, OKR-1, OKR-2, OKR-3, OKR-4, OKR-5, OKR-6, OKR-7

**Problem:** Nothing measures parser accuracy or blocks a release when it drops.

**Approach:** `pytest eval/` imports the parsers directly, grades every `eval/golden/<folder>` against its labels, prints an OKR table and fails below Passable; bands live in `eval/thresholds.toml`. Work on `main` only.

## Boundaries & Constraints

**Always:** INV-11 a metric below Passable fails the run for OKR-1 or OKR-2. A transaction is correct only when date and amount (debit and credit) equal the label. Bands come only from `eval/thresholds.toml`. The harness imports `autopay.ingest` and never calls HTTP.

**Never:** No parser changes (story 2.2 adds banks). No detector, enrich or Claude calls (E03). OKR-2..OKR-7 stay pending, not faked.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-06 | Run | `pytest eval/` on the synthetic set | Table of OKR-1 per folder and overall; OKR-2..OKR-7 `pending` | — |
| E01-REQ-06 | Accuracy rule | Row with right date, wrong amount | Counted wrong | — |
| E01-REQ-07 | Gate | Parser drops 3% of rows | Run fails naming OKR-1 and the folder | assertion message |
| E01-REQ-07 | Good warning | Score between Passable and Good | Warning printed, run passes | — |
| E01-REQ-08 | Thresholds | Passable raised to 100% | Run fails | — |
| E01-REQ-09 | Drop-in | Copy a golden folder under a new name | New folder in table, no code change | — |
| E01-REQ-10 | LLM marker | `pytest eval/` vs `pytest eval/ -m llm` | OKR-5, OKR-7 tests skipped vs selected | — |
| INV-11 | No parser yet | Folder whose layout no plugin reads | Shown `pending (no parser)`, not failed until story 2.2 | — |

</frozen-after-approval>

## Code Map

- `eval/thresholds.toml` -- new; `[okr1]`..`[okr7]` with `passable`, `good`.
- `eval/harness.py` -- new; `load_thresholds`, `grade_folder`, `score`, pure and testable.
- `eval/conftest.py` -- new; puts `services/api` on `sys.path`, registers `llm` marker, skips llm tests unless `-m llm`, prints the OKR table in the terminal summary.
- `eval/test_golden.py` -- new; one test per golden folder asserting Passable, warnings for Good; llm placeholders for OKR-5 and OKR-7.
- `eval/test_harness.py` -- new; negative tests (3% drop, strict thresholds, wrong amount, new folder).
- Reuse `autopay.ingest.parse` and `eval/golden/*/labels.json` (money and dates as strings).

## Tasks & Acceptance

**Execution:**
- [x] `eval/thresholds.toml` -- bands from PRD OKR-1..OKR-7 -- E01-REQ-08
- [x] `eval/harness.py` -- grading and scoring functions -- E01-REQ-06/07/09
- [x] `eval/conftest.py` -- path, marker, summary table -- E01-REQ-06/10
- [x] `eval/test_golden.py` -- gate tests -- INV-11
- [x] `eval/test_harness.py` -- tests for every matrix row -- coverage proof

**Acceptance Criteria:**
- OKR-1: The table shall show correct/total and percent per folder and overall.
- E01-REQ-10: WHEN `-m llm` is absent, the harness shall report OKR-5 and OKR-7 tests as skipped.

## Implementation Notes

- Folders no plugin reads (sbi, icici, axis, union until story 2.2) print `pending (no parser)` and are excluded from the gate.
- A plugin that matches but cannot read a file counts every row wrong, so a broken parser fails the gate.
- `[gate] require_parser` lists banks that must stay readable; story 2.2 adds the other four.
- Summary table recomputes scores in `pytest_terminal_summary` (fast, keeps tests independent).

## Plan Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Required parser that stops matching turns folder to pending, gate passes | high | patch | `[gate] require_parser` in thresholds.toml; `harness.gate` fails; test added |
| CSV dropped from score when its detector breaks | medium | patch | Same required-parser rule checks every file; `unread` counted |
| Extra parsed rows never counted | medium | patch | Denominator is max(labels, parsed); test added |
| Matrix rows only tested at helper level | medium | patch | Gate named-folder test, thresholds-file test, subprocess marker test |
| `llm` keyword substring match | low | patch | `get_closest_marker("llm")` |
| Overall figure covers graded folders only, unlabelled | low | patch | Row labelled `(graded folders)` |
| Summary recomputes scores; unvalidated thresholds file | low | rejected | Fast, fails loudly with KeyError; extra validation is complexity |
| conftest vs harness sys.path placement; eval collects story 1.1 tests | low | rejected | Harmless deviation |

## Design Notes

Both `statement.pdf` and `statement.csv` of a folder are graded when a plugin reads them. Alignment is by row position against `labels.json`; length mismatch counts missing rows wrong (denominator is label count).

## Verification

**Commands:**
- `uv run --project services/api pytest eval/ -q` -- expected: pass with OKR table
- `uv run --project services/api pytest services/api/tests -q` -- expected: pass
