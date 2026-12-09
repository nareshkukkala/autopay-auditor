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
    assert totals(items) == {"savings_yearly": "0.00", "total_monthly_cost": "249.00", "total_yearly_cost": "2988.00"}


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
    assert first["category"] is None and first["merchant_confidence"] == "low"  # no Claude client in tests: raw-narration fallback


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
    assert client.get(f"/sessions/{sid}/recurring").json() == {"items": [], "savings_yearly": "0.00", "total_monthly_cost": "0.00", "total_yearly_cost": "0.00"}


def stream(*rows):
    return detect(hdfc_stream(*rows))[0]


def types(item):
    return [f["type"] for f in item.flags]


def test_price_increase_names_both_amounts():  # E03-REQ-10
    (f,) = stream(("2026-09-05", "199.00"), ("2026-10-05", "199.00"), ("2026-11-05", "249.00")).flags
    assert f["type"] == "price_increase" and "199.00" in f["detail"] and "249.00" in f["detail"]


def test_exactly_five_percent_is_not_a_price_increase():  # E03-REQ-10
    assert stream(("2026-09-05", "200.00"), ("2026-10-05", "200.00"), ("2026-11-05", "210.00")).flags == []
    assert types(stream(("2026-09-05", "200.00"), ("2026-10-05", "200.00"), ("2026-11-05", "210.01"))) == ["price_increase"]


def test_varying_bills_raise_no_price_increase():  # E03-REQ-10
    assert stream(("2026-08-05", "1297.33"), ("2026-09-05", "2400.10"), ("2026-10-05", "3100.00")).flags == []


def test_duplicate_names_both_dates_and_does_not_double_flag_price():  # E03-REQ-11
    item = stream(("2026-07-12", "129.00"), ("2026-08-12", "129.00"), ("2026-08-14", "129.00"), ("2026-09-12", "129.00"))
    (f,) = item.flags
    assert f["type"] == "duplicate" and "2026-08-12" in f["detail"] and "2026-08-14" in f["detail"]


def test_a_long_gap_after_only_two_or_three_debits_still_flags():  # was deferred: the median gap read it as quarterly
    item = stream(("2026-01-02", "99.00"), ("2026-02-02", "99.00"), ("2026-06-02", "99.00"))
    assert types(item) == ["possibly_unused"]


def test_gap_of_three_cycles_is_possibly_unused_but_one_skipped_cycle_is_not():  # E03-REQ-12
    gap = stream(("2026-01-02", "1499.00"), ("2026-02-02", "1499.00"), ("2026-06-02", "1499.00"), ("2026-07-02", "1499.00"))
    assert types(gap) == ["possibly_unused"] and "2026-02-02" in gap.flags[0]["detail"] and "2026-06-02" in gap.flags[0]["detail"]
    assert stream(("2026-01-02", "99.00"), ("2026-02-02", "99.00"), ("2026-04-02", "99.00"), ("2026-05-02", "99.00")).flags == []
    # 31-day months make one skipped cycle 61 and 62 days; neither may flag
    assert stream(("2026-01-02", "99.00"), ("2026-02-02", "99.00"), ("2026-03-02", "99.00"), ("2026-05-02", "99.00"), ("2026-06-02", "99.00")).flags == []
    assert stream(("2026-05-02", "99.00"), ("2026-06-02", "99.00"), ("2026-07-02", "99.00"), ("2026-09-02", "99.00"), ("2026-10-02", "99.00")).flags == []


def test_labelled_flags_on_every_bank():  # E03-REQ-10..12
    from autopay.ingest import parse
    for bank in ("hdfc", "sbi", "icici", "axis", "union"):
        want = {r["merchant"]: {f["type"] for f in r["flags"]} - {"unrecognised"} for r in json.loads((GOLDEN / bank / "labels.json").read_text())["recurring"]}
        for name in ("statement.pdf", "statement.csv"):
            got = {i.merchant: {f["type"] for f in i.flags} for i in detect(parse((GOLDEN / bank / name).read_bytes()))}
            assert got == want, (bank, name)


def test_price_increase_stays_flagged_after_the_new_price_repeats():  # golden label: rise in November, latest cycle equal
    item = stream(("2026-10-05", "199.00"), ("2026-11-05", "249.00"), ("2026-12-05", "249.00"))
    assert types(item) == ["price_increase"] and "2026-11-05" in item.flags[0]["detail"]
