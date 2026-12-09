---
title: 'Synthetic golden statements for five launch banks'
type: feature
ticket: '1'
created: '2026-12-08'
status: built
baseline_revision: 'e21adf1618df0b5074437e7d8e58e18b629a1d6b'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, INV-9, OKR-1

**Problem:** No consented real statements exist yet, so parsers (E02) and the eval harness (E01 story 2) have nothing to test against.

**Approach:** A seeded generator invents one 12-month account per launch bank, renders it in that bank's statement layout as PDF, password-protected PDF and CSV, and writes labels for every transaction and every recurring item.

## Boundaries & Constraints

**Always:** INV-9 — no statement data to any training dataset; all names, account numbers and UPI IDs invented. Amounts as 2-dp strings, dates `YYYY-MM-DD` in labels (spine AD-4). Bank codes `hdfc sbi icici axis union`; Channel and Flag values exactly as spine Consistency conventions.

**Never:** No parser, harness scoring or API code (story 2.1 and story 1.2). No real brand or person names. No network access in the generator.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E01-REQ-01 | Generate | `uv run eval/generate_synthetic.py` | `eval/golden/<bank>/statement.pdf`, `statement.csv`, `labels.json` for all 5 banks | Non-zero exit on write failure |
| E01-REQ-02 | Locked copy | Open `statement-locked.pdf` without, then with, labelled password | Fails, then opens | — |
| E01-REQ-03 | Hard cases | Read labels | Annual-once, varying utility, EMI, one-off to recurring merchant present | — |
| E01-REQ-03 | Channels | Read labels | `upi_autopay`, `card_si`, `nach_ecs` each present per bank | — |
| E01-REQ-04 | Reconcile | Walk labelled transactions | Each balance = previous balance − debit + credit | — |
| E01-REQ-05 | Determinism | Same seed twice | Identical `labels.json` | — |
| INV-9 | Invented data | Names, account numbers, UPI IDs | Only from the generator's invented lists | — |

</frozen-after-approval>

## Code Map

- Greenfield: no existing code. Spine `Structural seed and operations` fixes `eval/` and `services/api/` layout.
- `services/api/pyproject.toml` -- new, uv-managed; Python 3.13; dev group pytest, reportlab 5.1.3, pikepdf 10.18.4. Story 2.1 adds runtime deps here.
- `eval/generate_synthetic.py` -- new generator; PEP 723 inline deps so `uv run eval/generate_synthetic.py` works from repo root.
- `eval/golden/README.md` -- new, the label format contract story 1.2 and story 2.1 read.
- `eval/test_synthetic.py` -- new tests for the I/O matrix.

## Tasks & Acceptance

**Execution:**
- [x] `services/api/pyproject.toml` -- create project `autopay` with dev deps -- shared Python env for eval and the API
- [x] `eval/generate_synthetic.py` -- scenario builder (one seeded account, 2026-01..2026-12), per-bank layout renderers (PDF via reportlab with `invariant=1`, CSV), pikepdf encryption, labels writer -- single source of golden data
- [x] `eval/golden/` -- run the generator and commit outputs -- fixtures for parsers and harness
- [x] `eval/golden/README.md` -- document folder layout and `labels.json` schema -- contract for downstream stories
- [x] `eval/test_synthetic.py` -- tests for every I/O matrix row -- proves REQ coverage

**Acceptance Criteria:**
- E01-REQ-01: WHEN the generator finishes, each bank's PDF text shall show that bank's column headers.
- E01-REQ-04: Each `recurring` label shall name the transaction dates it groups, and each date shall exist in `transactions`.

## Implementation Notes

- Pinned `services/api/.python-version` to 3.13 (uv picked 3.14 otherwise).
- Added `pdfplumber` to the dev group so tests can read PDF text (spine already pins it for parsing).
- Labels carry `account_number` (masked) and VPA prefixes are drawn from invented lists only; tests assert both (INV-9).

## Plan Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| PDFs missing from diff | false | rejected | Review diff excluded PDFs on purpose; files exist and tests read them |
| Real bank titles / UPI handles vs INV-9 | low | rejected | Bank name is the layout identifier E02 detect() needs; INV-9 covers people and merchants. Flagged to human |
| PEP 723 versions unpinned | low | patch | Pinned `==` to spine versions |
| Locked PDF bytes not reproducible | low | rejected | E01-REQ-05 covers labels only; fix would add complexity |
| Wrong trace tag on invented-data test | low | patch | Now `INV-9` only |
| Cryptic narration differs from design note; UMRN new each txn | medium | patch | UMRN now fixed per merchant; per-bank narration forms kept (still unrecognised) |
| One-off CINEFLIX check weak | low | patch | Test now asserts stray payment is plain UPI, outside recurring dates |

## Design Notes

Scenario per account (amounts vary by seed): salary credit monthly; `upi_autopay` streaming 199 → 249 from November (`price_increase`); `upi_autopay` music app charged twice in one month (`duplicate`); `card_si` cloud storage monthly; `card_si` gym monthly with March–May missing then June debit (`possibly_unused`); `nach_ecs` insurance quarterly; `nach_ecs` home-loan EMI monthly; utility via `upi_autopay` monthly, varying amount; domain hosting yearly, seen once; cryptic `nach_ecs` debit `ACH D- XYZPAY 0042` monthly (`unrecognised`); one-off plain UPI payment to the streaming merchant (not in any recurring item); groceries and transfers as noise.

Layouts (from public descriptions, not real statements):

| Bank | Date format | Columns |
| --- | --- | --- |
| hdfc | dd/mm/yy | Date, Narration, Chq./Ref.No., Value Dt, Withdrawal Amt., Deposit Amt., Closing Balance |
| sbi | dd Mon yyyy | Txn Date, Value Date, Description, Ref No./Cheque No., Debit, Credit, Balance |
| icici | dd/mm/yyyy | S No., Value Date, Transaction Date, Cheque Number, Transaction Remarks, Withdrawal Amount (INR), Deposit Amount (INR), Balance (INR) |
| axis | dd-mm-yyyy | Tran Date, CHQNO, PARTICULARS, DR, CR, BAL |
| union | dd-mm-yyyy | Date, Tran Id, Remarks, Amount(Rs.) with Dr/Cr suffix, Balance |

`labels.json` shape: `{bank, account_holder, password, period:{from,to}, transactions:[{date, description, debit, credit, balance}], recurring:[{merchant, channel, frequency, flags:[{type, detail}], dates:[...]}]}`; empty debit/credit is `"0.00"`.

## Verification

**Commands:**
- `uv run eval/generate_synthetic.py` -- expected: 5 bank folders, 4 files each
- `uv run --project services/api pytest eval/test_synthetic.py -q` -- expected: all pass
