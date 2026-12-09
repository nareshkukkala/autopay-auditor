# /// script
# requires-python = ">=3.13"
# dependencies = ["reportlab==5.1.3", "pikepdf==10.18.4"]
# ///
"""Write synthetic golden statements for the five launch banks.

Every person, account, merchant and UPI ID here is invented. Each bank gets
statement.pdf, statement-locked.pdf, statement.csv and labels.json under
eval/golden/<bank>/. Layouts follow public descriptions of each bank's
statement, not real statements. Format contract: eval/golden/README.md.
"""

import argparse
import csv
import json
import random
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

BANKS = ["hdfc", "sbi", "icici", "axis", "union"]
BANK_TITLES = {
    "hdfc": "HDFC BANK",
    "sbi": "STATE BANK OF INDIA",
    "icici": "ICICI BANK",
    "axis": "AXIS BANK",
    "union": "UNION BANK OF INDIA",
}
HOLDERS = ["ASHA VERMANI", "ROHIT KELKARIA", "MEERA PATHAKOT", "ARJUN SENGUPTE", "KAVYA NIRMALAN"]
FRIENDS = ["NIKHIL DESHVAR", "PRIYA RAMANATHI", "SAMEER QURESHAN"]
GROCERS = ["FRESHBASKET MART", "DAILYNEED STORES", "GREENLEAF GROCERS"]
YEAR = 2026
CENT = Decimal("0.01")
SYNTHETIC_NOTE = "Synthetic test data generated for AutoPay Auditor. Not a real bank statement."

LAYOUTS = {
    "hdfc": ["Date", "Narration", "Chq./Ref.No.", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"],
    "sbi": ["Txn Date", "Value Date", "Description", "Ref No./Cheque No.", "Debit", "Credit", "Balance"],
    "icici": ["S No.", "Value Date", "Transaction Date", "Cheque Number", "Transaction Remarks",
              "Withdrawal Amount (INR)", "Deposit Amount (INR)", "Balance (INR)"],
    "axis": ["Tran Date", "CHQNO", "PARTICULARS", "DR", "CR", "BAL"],
    "union": ["Date", "Tran Id", "Remarks", "Amount(Rs.)", "Balance"],
}
DATE_FORMATS = {"hdfc": "%d/%m/%y", "sbi": "%d %b %Y", "icici": "%d/%m/%Y", "axis": "%d-%m-%Y", "union": "%d-%m-%Y"}

# Narration per bank and kind; {m} merchant, {v} UPI ID, {r} reference, {c} card tail, {u} mandate ref.
NARRATIONS = {
    "hdfc": {
        "upi_autopay": "UPI-AUTOPAY-{m}-{v}-{r}", "card_si": "SI-CARD XX{c} {m}", "nach_ecs": "ACH D- {m}-{u}",
        "upi": "UPI-{m}-{v}-{r}-PAYMENT", "salary": "NEFT CR-{m}-SALARY", "pos": "POS XX{c} {m}",
    },
    "sbi": {
        "upi_autopay": "BY TRANSFER-UPI/DR/{r}/{m}/MANDATE", "card_si": "SI DEBIT CARD {c} {m}",
        "nach_ecs": "NACH DR {u} {m}", "upi": "TO TRANSFER-UPI/DR/{r}/{m}/{v}",
        "salary": "BY TRANSFER-NEFT*{m}*SALARY", "pos": "POS ATM PURCH {m} XX{c}",
    },
    "icici": {
        "upi_autopay": "UPI/{r}/AUTOPAY/{m}/{v}", "card_si": "SI/CC XX{c}/{m}", "nach_ecs": "ACH/{m}/{u}",
        "upi": "UPI/{r}/{m}/{v}/PAYMENT", "salary": "NEFT-{m}-SALARY CREDIT", "pos": "POS/XX{c}/{m}",
    },
    "axis": {
        "upi_autopay": "UPI/MANDATE/{r}/{m}/{v}", "card_si": "CARD SI/{c}/{m}", "nach_ecs": "NACH-DR-{m}-{u}",
        "upi": "UPI/P2M/{r}/{m}/{v}", "salary": "NEFT/{m}/SALARY", "pos": "POS/{m}/XX{c}",
    },
    "union": {
        "upi_autopay": "UPIAR/{r}/DR/{m}/{v}", "card_si": "SI:{c}:{m}", "nach_ecs": "NACH:{u}:{m}",
        "upi": "UPIAB/{r}/DR/{m}/{v}", "salary": "NEFT:{m}:SALARY", "pos": "POS:{c}:{m}",
    },
}


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT)


def indian(amount: Decimal) -> str:
    """1234567.5 -> 12,34,567.50 (Indian digit grouping)."""
    whole, frac = f"{amount:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return f"{whole}.{frac}"


@dataclass
class Txn:
    day: date
    description: str
    debit: Decimal
    credit: Decimal
    ref: str
    balance: Decimal = Decimal("0.00")


class Account:
    """One invented 12-month account: transactions plus recurring-item labels."""

    def __init__(self, bank: str, seed: int):
        self.bank = bank
        self.rng = random.Random(seed)
        self.holder = HOLDERS[BANKS.index(bank)]
        self.account_no = "XXXXXXXX" + "".join(self.rng.choice("0123456789") for _ in range(4))
        self.card = "".join(self.rng.choice("0123456789") for _ in range(4))
        self.password = self.holder.split()[0][:4] + self.rng.choice(["0104", "1508", "2211", "0903"])
        self.txns: list[Txn] = []
        self.recurring: list[dict] = []
        self.umrns: dict[str, str] = {}

    def ref(self) -> str:
        return "".join(self.rng.choice("0123456789") for _ in range(12))

    def narration(self, kind: str, merchant: str, vpa: str = "") -> str:
        # a real mandate keeps one UMRN for life, so draw it once per merchant
        if merchant not in self.umrns:
            self.umrns[merchant] = "UMRN" + "".join(self.rng.choice("0123456789") for _ in range(8))
        umrn = self.umrns[merchant]
        return NARRATIONS[self.bank][kind].format(m=merchant, v=vpa, r=self.ref(), c=self.card, u=umrn)

    def add(self, day: date, kind: str, merchant: str, amount, credit=False, vpa: str = "") -> None:
        amt = money(amount)
        self.txns.append(Txn(day, self.narration(kind, merchant, vpa), Decimal("0.00") if credit else amt,
                             amt if credit else Decimal("0.00"), self.ref()))

    def series(self, merchant: str, channel: str, frequency: str, debits: list[tuple[date, Decimal]],
               flags: list[dict] | None = None, vpa: str = "") -> None:
        for day, amt in debits:
            self.add(day, channel, merchant, amt, vpa=vpa)
        self.recurring.append({
            "merchant": merchant, "channel": channel, "frequency": frequency,
            "flags": flags or [], "dates": [d.isoformat() for d, _ in debits],
        })

    def build(self) -> None:
        r = self.rng
        months = range(1, 13)
        salary = money(r.randrange(95000, 140000, 500))
        opening = money(r.randrange(40000, 90000, 250))
        for m in months:
            self.add(date(YEAR, m, 1), "salary", "ACME SOFTWORKS PVT LTD", salary, credit=True)

        stream = [(date(YEAR, m, 5), money(249 if m >= 11 else 199)) for m in months]
        self.series("CINEFLIX STREAM", "upi_autopay", "monthly", stream,
                    [{"type": "price_increase", "detail": "199.00 to 249.00 in November 2026"}], vpa="cineflix@okaxis")
        self.add(date(YEAR, 7, 15), "upi", "CINEFLIX STREAM", 49, vpa="cineflix@okaxis")  # one-off rental

        music_amt = money(r.choice([99, 119, 129]))
        music = [(date(YEAR, m, 12), music_amt) for m in months]
        music.insert(8, (date(YEAR, 8, 14), music_amt))
        self.series("TUNEWAVE MUSIC", "upi_autopay", "monthly", music,
                    [{"type": "duplicate", "detail": "two debits in August 2026"}], vpa="tunewave@ybl")

        cloud_amt = money(r.choice([75, 130, 210]))
        self.series("CLOUDNEST STORAGE", "card_si", "monthly", [(date(YEAR, m, 3), cloud_amt) for m in months])

        gym_amt = money(r.choice([1499, 1799, 2199]))
        self.series("IRONPEAK GYM", "card_si", "monthly",
                    [(date(YEAR, m, 2), gym_amt) for m in months if m not in (3, 4, 5)],
                    [{"type": "possibly_unused", "detail": "no debit March to May 2026, then debit in June 2026"}])

        ins_amt = money(r.choice([6250, 7400]))
        self.series("SURAKSHA LIFE INSURANCE", "nach_ecs", "quarterly",
                    [(date(YEAR, m, 20), ins_amt) for m in (1, 4, 7, 10)])

        emi_amt = money(r.choice([18450, 22990, 27500]))
        self.series("GRIHA HOME FINANCE EMI", "nach_ecs", "monthly", [(date(YEAR, m, 10), emi_amt) for m in months])

        self.series("CITYGRID POWER", "upi_autopay", "monthly",
                    [(date(YEAR, m, 18), money(Decimal(r.randrange(90000, 320000)) / 100)) for m in months],
                    vpa="citygrid@hdfcbank")

        self.series("WEBHARBOR DOMAINS", "card_si", "yearly", [(date(YEAR, 9, 22), money(r.choice([899, 1299])))])

        xyz_amt = money(r.choice([299, 499]))
        self.series("XYZPAY 0042", "nach_ecs", "monthly", [(date(YEAR, m, 25), xyz_amt) for m in months],
                    [{"type": "unrecognised", "detail": "narration does not name a merchant"}])

        for m in months:  # noise: groceries and transfers to friends
            for _ in range(r.randint(2, 4)):
                self.add(date(YEAR, m, r.randint(1, 28)), "pos", r.choice(GROCERS), money(r.randrange(25000, 450000) / 100))
            friend = r.choice(FRIENDS)
            self.add(date(YEAR, m, r.randint(1, 28)), "upi", friend, money(r.randrange(500, 5000, 50)),
                     vpa=friend.split()[0].lower() + "@oksbi")

        self.txns.sort(key=lambda t: (t.day, t.credit == 0))  # credits first within a day
        balance = opening
        for t in self.txns:
            balance = balance - t.debit + t.credit
            t.balance = balance
        self.opening = opening

    def labels(self) -> dict:
        return {
            "bank": self.bank,
            "account_holder": self.holder,
            "account_number": self.account_no,
            "password": self.password,
            "period": {"from": f"{YEAR}-01-01", "to": f"{YEAR}-12-31"},
            "opening_balance": f"{self.opening:.2f}",
            "transactions": [
                {"date": t.day.isoformat(), "description": t.description, "debit": f"{t.debit:.2f}",
                 "credit": f"{t.credit:.2f}", "balance": f"{t.balance:.2f}"}
                for t in self.txns
            ],
            "recurring": self.recurring,
        }

    def rows(self, pretty: bool) -> list[list[str]]:
        fmt = DATE_FORMATS[self.bank]
        amt = (lambda d: indian(d) if d else "") if pretty else (lambda d: f"{d:.2f}" if d else "")
        out = []
        for i, t in enumerate(self.txns, 1):
            d = t.day.strftime(fmt)
            bal = indian(t.balance) if pretty else f"{t.balance:.2f}"
            match self.bank:
                case "hdfc":
                    out.append([d, t.description, t.ref, d, amt(t.debit), amt(t.credit), bal])
                case "sbi":
                    out.append([d, d, t.description, t.ref, amt(t.debit), amt(t.credit), bal])
                case "icici":
                    out.append([str(i), d, d, "", t.description, amt(t.debit), amt(t.credit), bal])
                case "axis":
                    out.append([d, "", t.description, amt(t.debit), amt(t.credit), bal])
                case "union":
                    signed = f"{amt(t.debit)} Dr" if t.debit else f"{amt(t.credit)} Cr"
                    out.append([d, "S" + t.ref[:8], t.description, signed, bal])
        return out


def write_pdf(acct: Account, path: Path) -> None:
    from reportlab import rl_config
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    rl_config.invariant = 1  # stable bytes for the same seed
    styles = getSampleStyleSheet()
    cell = styles["BodyText"].clone("cell", fontSize=6.5, leading=8)
    head = [
        Paragraph(BANK_TITLES[acct.bank], styles["Title"]),
        Paragraph(f"Account Holder: {acct.holder}", styles["Normal"]),
        Paragraph(f"Account No: {acct.account_no}", styles["Normal"]),
        Paragraph(f"Statement Period: 01-01-{YEAR} to 31-12-{YEAR}", styles["Normal"]),
        Paragraph(f"Opening Balance: {indian(acct.opening)}", styles["Normal"]),
        Paragraph(SYNTHETIC_NOTE, styles["Italic"]),
        Spacer(1, 8),
    ]
    header = LAYOUTS[acct.bank]
    data = [header] + [[Paragraph(c, cell) if len(c) > 18 else c for c in row] for row in acct.rows(pretty=True)]
    narration_col = next(i for i, h in enumerate(header) if h in ("Narration", "Description", "Transaction Remarks", "PARTICULARS", "Remarks"))
    width = landscape(A4)[0] - 60
    other = (width - 260) / (len(header) - 1)
    widths = [260 if i == narration_col else other for i in range(len(header))]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 6.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=30, rightMargin=30, topMargin=30,
                            bottomMargin=30, title=f"{BANK_TITLES[acct.bank]} statement (synthetic)")
    doc.build(head + [table])


def write_locked(src: Path, dst: Path, password: str) -> None:
    import pikepdf

    with pikepdf.open(src) as pdf:
        pdf.save(dst, encryption=pikepdf.Encryption(user=password, owner=password + "-owner", R=6))


def write_csv(acct: Account, path: Path) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(LAYOUTS[acct.bank])
        w.writerows(acct.rows(pretty=False))


def generate(out: Path, seed: int, write_files: bool = True) -> dict[str, dict]:
    all_labels = {}
    for i, bank in enumerate(BANKS):
        acct = Account(bank, seed + i)
        acct.build()
        labels = acct.labels()
        all_labels[bank] = labels
        d = out / bank
        d.mkdir(parents=True, exist_ok=True)
        if write_files:
            write_pdf(acct, d / "statement.pdf")
            write_locked(d / "statement.pdf", d / "statement-locked.pdf", acct.password)
            write_csv(acct, d / "statement.csv")
        (d / "labels.json").write_text(json.dumps(labels, indent=2) + "\n")
    return all_labels


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seed", type=int, default=YEAR)
    p.add_argument("--out", type=Path, default=Path(__file__).parent / "golden")
    args = p.parse_args()
    generate(args.out, args.seed)
    print(f"Wrote {len(BANKS)} banks to {args.out}")


if __name__ == "__main__":
    main()
