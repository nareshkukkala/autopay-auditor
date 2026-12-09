"""ICICI BANK statement parsers (PDF and CSV)."""
from autopay.ingest.banks._table import BankSpec, build

SPEC = BankSpec(
    title="ICICI BANK",
    header=("S No.", "Value Date", "Transaction Date", "Cheque Number", "Transaction Remarks", "Withdrawal Amount (INR)", "Deposit Amount (INR)", "Balance (INR)"),
    date_fmt="%d/%m/%Y",
    date_col=2, desc_col=4, debit_col=5, credit_col=6, balance_col=7,
)
detect_pdf, parse_pdf, detect_csv, parse_csv = build(SPEC)
