import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from autopay import ingest
from autopay.api.app import create_app
from autopay.api.sessions import SessionStore

GOLDEN = Path(__file__).resolve().parents[3] / "eval" / "golden"
BANKS = ["hdfc", "sbi", "icici", "axis", "union"]


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(SessionStore(30), tmp_path / "consent.jsonl"))


def labels(bank):
    return [
        {k: t[k] for k in ("date", "description", "debit", "credit", "balance")}
        for t in json.loads((GOLDEN / bank / "labels.json").read_text())["transactions"]
    ]


@pytest.mark.parametrize("name", ["statement.pdf", "statement.csv"])
@pytest.mark.parametrize("bank", BANKS)
def test_every_launch_bank_matches_labels(client, bank, name):  # E02-REQ-06
    sid = client.post("/sessions").json()["session_id"]
    r = client.post(f"/sessions/{sid}/statements", files={"file": (name, (GOLDEN / bank / name).read_bytes())})
    assert r.status_code == 200
    assert r.json()["transactions"] == labels(bank)


@pytest.mark.parametrize("name", ["statement.pdf", "statement.csv"])
@pytest.mark.parametrize("bank", BANKS)
def test_exactly_one_plugin_detects_each_file(bank, name):  # E02-REQ-06 detection
    data = (GOLDEN / bank / name).read_bytes()
    def hit(detect):
        try:
            return detect(data)
        except Exception:  # the registry treats an unreadable file as no match
            return False

    assert sum(1 for detect, _ in ingest.PLUGINS if hit(detect)) == 1


def test_unlisted_layout_names_the_five_banks(client):  # E02-REQ-08
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 750, "SOME OTHER BANK")
    c.save()
    sid = client.post("/sessions").json()["session_id"]
    r = client.post(f"/sessions/{sid}/statements", files={"file": ("x.pdf", buf.getvalue())})
    err = r.json()["error"]
    assert r.status_code == 422 and err["code"] == "unsupported_format"
    assert all(b in err["message"] for b in ["HDFC", "SBI", "ICICI", "Axis", "Union"])


def _pdf(lines):
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i, text in enumerate(lines):
        c.drawString(72, 750 - 20 * i, text)
    c.save()
    return buf.getvalue()


def test_narration_naming_another_bank_does_not_claim_the_pdf():  # E02-REQ-06 detection
    from autopay.ingest.banks import axis, hdfc

    data = _pdf(["AXIS BANK", "05-01-2026 POS/HDFC BANK CREDIT CARD 100.00"])
    assert axis.detect_pdf(data) and not hdfc.detect_pdf(data)


def test_matched_pdf_without_rows_fails_loudly(client):  # OKR-1: never silently empty
    sid = client.post("/sessions").json()["session_id"]
    r = client.post(f"/sessions/{sid}/statements", files={"file": ("x.pdf", _pdf(["AXIS BANK", "no table here"]))})
    assert r.status_code == 422 and r.json()["error"]["code"] == "unreadable_statement"


def test_union_amount_suffix_variants():
    from autopay.ingest.banks._table import _row
    from autopay.ingest.banks.union import SPEC

    for amount, side in [("1,000.00 Dr", "debit"), ("1,000.00Cr", "credit"), ("1,000.00 DR.", "debit")]:
        t = _row(SPEC, ["01-01-2026", "id", "x", amount, "5.00"])
        assert str(getattr(t, side)) == "1000.00"


def test_month_names_ignore_the_server_locale():
    import locale
    from autopay.ingest.banks._table import _date
    from datetime import date
    assert _date("05 Mar 2026", "%d %b %Y") == date(2026, 3, 5)
    try:
        locale.setlocale(locale.LC_TIME, "de_DE.UTF-8")  # would turn Mar into Mrz if the parser used strptime directly
    except locale.Error:
        pass
    assert _date("05 Dec 2026", "%d %b %Y") == date(2026, 12, 5)
    locale.setlocale(locale.LC_TIME, "C")


def test_parsers_refuse_to_round_or_guess():  # deferred hardening
    from autopay.ingest.banks import _table
    import pytest
    with pytest.raises(ValueError):
        _table._money("10.005")
    assert _table._money("1,250.50") == _table._money("1250.5")
