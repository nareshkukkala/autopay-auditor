"""STATE BANK OF INDIA statement parsers (PDF and CSV)."""
from autopay.ingest.banks._table import BankSpec, build

SPEC = BankSpec(
    title="STATE BANK OF INDIA",
    header=("Txn Date", "Value Date", "Description", "Ref No./Cheque No.", "Debit", "Credit", "Balance"),
    date_fmt="%d %b %Y",
    date_col=0, desc_col=2, debit_col=4, credit_col=5, balance_col=6,
)
detect_pdf, parse_pdf, detect_csv, parse_csv = build(SPEC)
