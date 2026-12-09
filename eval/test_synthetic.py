"""Checks for the synthetic golden set (story 1.1, E01-REQ-01..05, INV-9)."""

import csv
import importlib.util
import json
import re
from decimal import Decimal
from pathlib import Path

import pdfplumber
import pikepdf
import pytest

EVAL = Path(__file__).parent
GOLDEN = EVAL / "golden"
spec = importlib.util.spec_from_file_location("generate_synthetic", EVAL / "generate_synthetic.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

BANKS = gen.BANKS


def labels(bank: str) -> dict:
    return json.loads((GOLDEN / bank / "labels.json").read_text())


@pytest.mark.parametrize("bank", BANKS)
def test_files_exist(bank):  # E01-REQ-01
    for name in ("statement.pdf", "statement-locked.pdf", "statement.csv", "labels.json"):
        assert (GOLDEN / bank / name).stat().st_size > 0


@pytest.mark.parametrize("bank", BANKS)
def test_pdf_shows_bank_layout(bank):  # E01-REQ-01 acceptance: column headers in PDF text
    with pdfplumber.open(GOLDEN / bank / "statement.pdf") as pdf:
        text = pdf.pages[0].extract_text()
    assert gen.BANK_TITLES[bank] in text
    for header in gen.LAYOUTS[bank]:
        assert header in text, header


@pytest.mark.parametrize("bank", BANKS)
def test_csv_matches_labels(bank):  # E01-REQ-01
    with (GOLDEN / bank / "statement.csv").open() as f:
        rows = list(csv.reader(f))
    assert rows[0] == gen.LAYOUTS[bank]
    assert len(rows) - 1 == len(labels(bank)["transactions"])


@pytest.mark.parametrize("bank", BANKS)
def test_locked_pdf_needs_password(bank):  # E01-REQ-02
    path = GOLDEN / bank / "statement-locked.pdf"
    with pytest.raises(pikepdf.PasswordError):
        pikepdf.open(path)
    with pikepdf.open(path, password=labels(bank)["password"]) as pdf:
        assert len(pdf.pages) >= 1


@pytest.mark.parametrize("bank", BANKS)
def test_hard_cases_and_channels(bank):  # E01-REQ-03
    lab = labels(bank)
    rec = {r["merchant"]: r for r in lab["recurring"]}
    assert rec["WEBHARBOR DOMAINS"]["frequency"] == "yearly" and len(rec["WEBHARBOR DOMAINS"]["dates"]) == 1
    utility = [t["debit"] for t in lab["transactions"] if "CITYGRID POWER" in t["description"]]
    assert len(set(utility)) > 1  # varying amount
    assert "GRIHA HOME FINANCE EMI" in rec
    one_off = [t for t in lab["transactions"] if "CINEFLIX STREAM" in t["description"]]
    assert len(one_off) == len(rec["CINEFLIX STREAM"]["dates"]) + 1  # one payment outside the item
    stray = [t for t in one_off if t["date"] not in rec["CINEFLIX STREAM"]["dates"]]
    assert len(stray) == 1 and "UPI" in stray[0]["description"].upper() and "AUTOPAY" not in stray[0]["description"].upper()
    assert {"upi_autopay", "card_si", "nach_ecs"} <= {r["channel"] for r in lab["recurring"]}
    assert {f["type"] for r in lab["recurring"] for f in r["flags"]} == {
        "price_increase", "duplicate", "possibly_unused", "unrecognised"}


@pytest.mark.parametrize("bank", BANKS)
def test_balances_reconcile(bank):  # E01-REQ-04
    lab = labels(bank)
    balance = Decimal(lab["opening_balance"])
    for t in lab["transactions"]:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", t["date"])
        balance = balance - Decimal(t["debit"]) + Decimal(t["credit"])
        assert Decimal(t["balance"]) == balance, t


@pytest.mark.parametrize("bank", BANKS)
def test_recurring_dates_exist(bank):  # E01-REQ-04 acceptance
    lab = labels(bank)
    for item in lab["recurring"]:
        merchant_dates = [t["date"] for t in lab["transactions"] if item["merchant"] in t["description"]]
        for d in item["dates"]:
            assert d in merchant_dates, (item["merchant"], d)
        assert item["channel"] in {"upi_autopay", "card_si", "nach_ecs", "other"}
        assert item["frequency"] in {"weekly", "monthly", "quarterly", "yearly"}


def test_same_seed_same_labels(tmp_path):  # E01-REQ-05
    a = gen.generate(tmp_path / "a", 2026, write_files=False)
    b = gen.generate(tmp_path / "b", 2026, write_files=False)
    assert a == b
    assert a == {bank: labels(bank) for bank in BANKS}  # committed set matches the default seed


@pytest.mark.parametrize("bank", BANKS)
def test_only_invented_people(bank):  # INV-9
    lab = labels(bank)
    assert lab["account_holder"] in gen.HOLDERS
    assert re.fullmatch(r"X{8}\d{4}", lab["account_number"])
    for t in lab["transactions"]:
        for vpa in re.findall(r"[\w.]+@\w+", t["description"]):
            assert vpa.split("@")[0] in {"cineflix", "tunewave", "citygrid", "nikhil", "priya", "sameer"}, vpa
