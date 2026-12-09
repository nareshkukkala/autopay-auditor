"""UNION BANK OF INDIA statement parsers (PDF and CSV)."""
from autopay.ingest.banks._table import BankSpec, build

SPEC = BankSpec(
    title="UNION BANK OF INDIA",
    header=("Date", "Tran Id", "Remarks", "Amount(Rs.)", "Balance"),
    date_fmt="%d-%m-%Y",
    date_col=0, desc_col=2, amount_col=3, balance_col=4,
)
detect_pdf, parse_pdf, detect_csv, parse_csv = build(SPEC)
