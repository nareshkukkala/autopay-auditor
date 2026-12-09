"""Spec-driven PDF and CSV parsers for column-table bank layouts. Reads memory buffers only (E02-REQ-13)."""
import csv
import io
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import pdfplumber

from autopay.models import Transaction


@dataclass(frozen=True)
class BankSpec:
    title: str  # first line of the PDF
    header: tuple[str, ...]  # CSV header, also the PDF table header
    date_fmt: str
    date_col: int
    desc_col: int
    balance_col: int
    debit_col: int | None = None
    credit_col: int | None = None
    amount_col: int | None = None  # one column holding "1,000.00 Dr" or "1,000.00 Cr"


MONTHS = ('jan feb mar apr may jun jul aug sep oct nov dec').split()


def _date(text: str, fmt: str):
    """strptime, but month names are always English, whatever the server's locale."""
    if "%b" in fmt:
        parts = text.split()
        text = " ".join(str(MONTHS.index(p[:3].lower()) + 1).zfill(2) if p[:3].lower() in MONTHS and not p.isdigit() else p for p in parts)
        fmt = fmt.replace("%b", "%m")
    return datetime.strptime(text, fmt).date()


def _money(text: str) -> Decimal:
    text = (text or "").replace(",", "").strip()
    if not text:
        return Decimal("0.00")
    d = Decimal(text)
    if d != d.quantize(Decimal("0.01")):
        raise ValueError("amount has more than 2 decimals")  # never round money silently
    return d.quantize(Decimal("0.01"))


def _row(spec: BankSpec, cells: list[str]) -> Transaction:
    debit = credit = Decimal("0.00")
    if spec.amount_col is not None:
        m = re.fullmatch(r"\s*([\d,]+\.\d+)\s*(Dr|Cr)\.?\s*", cells[spec.amount_col], re.I)
        if not m:
            raise ValueError("amount has no Dr/Cr suffix")
        if m.group(2).lower() == "dr":
            debit = _money(m.group(1))
        else:
            credit = _money(m.group(1))
    else:
        debit, credit = _money(cells[spec.debit_col]), _money(cells[spec.credit_col])
        if debit == credit == 0:
            raise ValueError("row has no amount")
    return Transaction(
        date=_date(cells[spec.date_col].strip(), spec.date_fmt),
        description=" ".join((cells[spec.desc_col] or "").split()),
        debit=debit,
        credit=credit,
        balance=_money(cells[spec.balance_col]),
    )


def build(spec: BankSpec):
    """Return (detect_pdf, parse_pdf, detect_csv, parse_csv) for one bank."""

    def detect_pdf(data: bytes) -> bool:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return (pdf.pages[0].extract_text() or "").lstrip().upper().startswith(spec.title)

    def parse_pdf(data: bytes) -> list[Transaction]:
        out = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                for table in page.extract_tables():
                    for cells in table:
                        if cells and cells[0] != spec.header[0] and len(cells) == len(spec.header):
                            out.append(_row(spec, cells))
        if not out:
            raise ValueError("no transaction rows found")
        return out

    def detect_csv(data: bytes) -> bool:
        first = data.decode("utf-8-sig", "replace").splitlines()[:1]
        norm = lambda cols: [c.strip().lower() for c in cols]  # tolerate spacing and case in the header
        return bool(first) and norm(next(csv.reader(first))) == norm(spec.header)

    def parse_csv(data: bytes) -> list[Transaction]:
        rows = csv.reader(io.StringIO(data.decode("utf-8-sig")))
        next(rows)
        return [_row(spec, r) for r in rows if any(c.strip() for c in r)]  # blank lines are skipped; a short row fails loudly in _row

    return detect_pdf, parse_pdf, detect_csv, parse_csv
