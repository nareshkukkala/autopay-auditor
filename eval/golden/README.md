# Golden statements

Labelled statements the eval harness grades parsers and detection against. Sprint 1 holds synthetic statements from `eval/generate_synthetic.py`; anonymised real statements go in new folders with the same files and are graded with no code change.

All data in the synthetic set is invented: people, account numbers, merchants and UPI IDs. Each PDF says so in its header.

## Layout

```text
eval/golden/<folder>/
  statement.pdf          the statement as the bank lays it out
  statement-locked.pdf   the same PDF, password-protected (password in labels.json)
  statement.csv          the bank's CSV export layout
  labels.json            ground truth
```

`<folder>` is a bank code (`hdfc`, `sbi`, `icici`, `axis`, `union`) for synthetic sets; real statements use `<bank>-<n>`, and `labels.json` `bank` names the bank.

Regenerate: `uv run eval/generate_synthetic.py [--seed 2026] [--out eval/golden]`. The same seed writes the same labels.

## labels.json

| Key | Type | Meaning |
| --- | --- | --- |
| `bank` | string | Bank code |
| `account_holder` | string | Name in the statement header (needed to mask it, spine AD-6) |
| `account_number` | string | Masked account number as printed |
| `password` | string | Password of `statement-locked.pdf` |
| `period` | `{from, to}` | Statement period, `YYYY-MM-DD` |
| `opening_balance` | string | 2-dp rupees |
| `transactions` | list | Every row in statement order |
| `transactions[].date` | string | `YYYY-MM-DD` |
| `transactions[].description` | string | Narration exactly as printed |
| `transactions[].debit` / `credit` / `balance` | string | 2-dp rupees; `"0.00"` when empty |
| `recurring` | list | Every recurring item a correct detector must find |
| `recurring[].merchant` | string | Merchant as it appears in the narration |
| `recurring[].channel` | string | `upi_autopay`, `card_si`, `nach_ecs` or `other` |
| `recurring[].frequency` | string | `weekly`, `monthly`, `quarterly` or `yearly` |
| `recurring[].flags` | list | `{type, detail}`; type is `price_increase`, `duplicate`, `possibly_unused`, `unrecognised` or `charged_after_cancel` |
| `recurring[].dates` | list | Dates of the debits the item groups; each matches a transaction of that merchant |

A transaction is parsed correctly (OKR-1) when its date and amount both equal the label.

## Hard cases in the synthetic set

| Case | Merchant |
| --- | --- |
| Price increase 199 → 249 | CINEFLIX STREAM |
| One-off payment to a recurring merchant (not recurring) | CINEFLIX STREAM, 15 July |
| Duplicate within one cycle | TUNEWAVE MUSIC, August |
| Gap of 3 cycles, then a debit | IRONPEAK GYM |
| Yearly, seen once | WEBHARBOR DOMAINS |
| Varying amount | CITYGRID POWER |
| EMI | GRIHA HOME FINANCE EMI |
| Quarterly | SURAKSHA LIFE INSURANCE |
| Unrecognised narration | XYZPAY 0042 |
