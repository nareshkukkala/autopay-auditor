import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autopay.api.app import create_app
from autopay.api.sessions import SessionStore
from autopay.detect import detect, frequency, totals
from autopay.models import Transaction

GOLDEN = Path(__file__).resolve().parents[3] / "eval" / "golden"


def tx(d: str, desc: str, amount: str) -> Transaction:
    return Transaction(date=date.fromisoformat(d), description=desc, debit=Decimal(amount), credit=Decimal(0), balance=Decimal(1000))


def hdfc_stream(*rows):
    return [tx(d, f"UPI-AUTOPAY-CINEFLIX STREAM-cineflix@okaxis-1895{n:08d}", a) for n, (d, a) in enumerate(rows)]


def test_monthly_item_with_price_increase_costs():  # E03-REQ-01, 07
    items = detect(hdfc_stream(("2026-09-05", "199.00"), ("2026-10-05", "199.00"), ("2026-11-05", "249.00")))
    assert len(items) == 1 and items[0].frequency == "monthly" and items[0].channel == "upi_autopay"
    assert (items[0].yearly_cost, items[0].monthly_cost) == (Decimal("2988.00"), Decimal("249.00"))
    assert totals(items) == {"total_monthly_cost": "249.00", "total_yearly_cost": "2988.00"}


@pytest.mark.parametrize("gap,freq", [(7, "weekly"), (30, "monthly"), (91, "quarterly"), (365, "yearly")])
def test_intervals(gap, freq):  # E03-REQ-02
    from datetime import timedelta
    start = date(2025, 1, 1)
    assert frequency([start + timedelta(days=gap * n) for n in range(4)]) == freq


def test_varying_amounts_stay_one_item():  # E03-REQ-03
    items = detect([tx("2026-01-18", "UPI/1/AUTOPAY/CITYGRID POWER/c@x", "1297.33"), tx("2026-02-18", "UPI/2/AUTOPAY/CITYGRID POWER/c@x", "2400.10"), tx("2026-03-18", "UPI/3/AUTOPAY/CITYGRID POWER/c@x", "1800.00")])
    assert len(items) == 1 and len(items[0].amounts) == 3


def test_one_off_without_mandate_marker_is_left_out():  # E03-REQ-04
    rows = hdfc_stream(("2026-06-05", "199.00"), ("2026-07-05", "199.00")) + [tx("2026-07-15", "UPI-CINEFLIX STREAM-cineflix@okaxis-259967750031-PAYMENT", "49.00")]
    (item,) = detect(rows)
    assert [a.date.isoformat() for a in item.amounts] == ["2026-06-05", "2026-07-05"]


def test_standing_instruction_seen_once_is_yearly():  # E03-REQ-05
    (item,) = detect([tx("2026-09-22", "SI-CARD XX1399 WEBHARBOR DOMAINS", "1299.00")])
    assert (item.frequency, item.channel, item.yearly_cost) == ("yearly", "card_si", Decimal("1299.00"))


def test_unmatched_narration_is_not_an_item():  # E03-REQ-06
    assert detect([tx("2026-01-04", "POS XX1399 DAILYNEED STORES", "3264.93")]) == []


def test_credits_are_ignored():
    t = Transaction(date=date(2026, 1, 1), description="NEFT CR-ACME", debit=Decimal(0), credit=Decimal(100), balance=Decimal(100))
    assert detect([t]) == []


def test_regular_plain_payee_is_channel_other():  # E03-REQ-06
    rows = [tx(f"2026-0{m}-03", "POS XX1399 TIFFIN HUB", "900.00") for m in (1, 2, 3, 4)]
    (item,) = detect(rows)
    assert item.channel == "other" and item.frequency == "monthly"


def test_irregular_plain_payee_is_not_an_item():  # precision
    rows = [tx(d, "POS XX1399 GREENLEAF GROCERS", "500.00") for d in ("2026-01-04", "2026-01-30", "2026-04-17")]
    assert detect(rows) == []


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(SessionStore(30), tmp_path / "consent.jsonl"))


def test_recurring_endpoint_matches_labels(client):  # E03-REQ-08
    sid = client.post("/sessions").json()["session_id"]
    pdf = (GOLDEN / "hdfc" / "statement.pdf").read_bytes()
    r = client.post(f"/sessions/{sid}/statements", files={"file": ("statement.pdf", pdf, "application/pdf")})
    assert r.status_code == 200, r.text
    body = client.get(f"/sessions/{sid}/recurring").json()
    labels = json.loads((GOLDEN / "hdfc" / "labels.json").read_text())["recurring"]
    assert {i["merchant"] for i in body["items"]} == {r["merchant"] for r in labels}
    first = body["items"][0]
    assert isinstance(first["yearly_cost"], str) and first["yearly_cost"].count(".") == 1
    assert Decimal(body["total_yearly_cost"]) == sum(Decimal(i["yearly_cost"]) for i in body["items"])
    assert first["category"] is None and first["explanation"] is None


def test_recurring_unknown_session_404(client):  # E03-REQ-08
    r = client.get("/sessions/nope/recurring")
    assert r.status_code == 404 and r.json()["error"]["code"] == "session_not_found"


@pytest.mark.parametrize("bank", ["hdfc", "sbi", "icici", "axis", "union"])
def test_every_bank_matches_labels_exactly(bank):  # E03-REQ-01..06, one-off absent, frequency and channel right
    from autopay.ingest import parse
    want = {r["merchant"]: r for r in json.loads((GOLDEN / bank / "labels.json").read_text())["recurring"]}
    for name in ("statement.pdf", "statement.csv"):
        got = {i.merchant: i for i in detect(parse((GOLDEN / bank / name).read_bytes()))}
        assert set(got) == set(want)
        for m, i in got.items():
            assert [a.date.isoformat() for a in i.amounts] == want[m]["dates"]
            assert (i.channel, i.frequency) == (want[m]["channel"], want[m]["frequency"])


def test_empty_session_has_no_items_and_zero_totals(client):  # E03-REQ-08
    sid = client.post("/sessions").json()["session_id"]
    assert client.get(f"/sessions/{sid}/recurring").json() == {"items": [], "total_monthly_cost": "0.00", "total_yearly_cost": "0.00"}
