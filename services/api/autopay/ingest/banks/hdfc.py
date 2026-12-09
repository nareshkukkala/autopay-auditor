"""HDFC statement parsers (PDF and CSV). Both read from memory buffers (E02-REQ-13)."""
import csv
import io
from datetime import datetime
from decimal import Decimal

import pdfplumber

from autopay.models import Transaction

HEADER = ["Date", "Narration", "Chq./Ref.No.", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"]


def _money(text: str) -> Decimal:
    text = (text or "").replace(",", "").strip()
    return Decimal(text).quantize(Decimal("0.01")) if text else Decimal("0.00")


def _row(cells: list[str]) -> Transaction:
    return Transaction(
        date=datetime.strptime(cells[0].strip(), "%d/%m/%y").date(),
        description=" ".join((cells[1] or "").split()),
        debit=_money(cells[4]),
        credit=_money(cells[5]),
        balance=_money(cells[6]),
    )


def detect_pdf(data: bytes) -> bool:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        # title must lead the page: a narration naming HDFC must not claim another bank's PDF
        return (pdf.pages[0].extract_text() or "").lstrip().upper().startswith("HDFC BANK")


def parse_pdf(data: bytes) -> list[Transaction]:
    out: list[Transaction] = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for cells in table:
                    if cells and cells[0] != HEADER[0] and len(cells) == len(HEADER):
                        out.append(_row(cells))
    if not out:
        raise ValueError("no transaction rows found")
    return out


def detect_csv(data: bytes) -> bool:
    return data.decode("utf-8-sig", "replace").splitlines()[:1] == [",".join(HEADER)]


def parse_csv(data: bytes) -> list[Transaction]:
    rows = csv.reader(io.StringIO(data.decode("utf-8-sig")))
    next(rows)
    return [_row(r) for r in rows if r]
