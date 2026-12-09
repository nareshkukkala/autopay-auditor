"""AXIS BANK statement parsers (PDF and CSV)."""
from autopay.ingest.banks._table import BankSpec, build

SPEC = BankSpec(
    title="AXIS BANK",
    header=("Tran Date", "CHQNO", "PARTICULARS", "DR", "CR", "BAL"),
    date_fmt="%d-%m-%Y",
    date_col=0, desc_col=2, debit_col=3, credit_col=4, balance_col=5,
)
detect_pdf, parse_pdf, detect_csv, parse_csv = build(SPEC)
