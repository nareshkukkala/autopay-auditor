"""Story 4.1: actions, savings, user-driven flags, events (E04-REQ-08, 09, 11, 13, 17)."""
import logging
import re
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autopay.api.app import create_app
from autopay.api.sessions import SessionStore
from autopay.detect import detect, item_id
from autopay.ingest import parse

GOLDEN = Path(__file__).resolve().parents[3] / "eval" / "golden" / "hdfc"


@pytest.fixture
def ctx(tmp_path):
    client = TestClient(create_app(SessionStore(30), tmp_path / "consent.jsonl"))
    sid = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid}/statements", files={"file": ("statement.csv", (GOLDEN / "statement.csv").read_bytes())})
    items = {i["merchant"]: i for i in client.get(f"/sessions/{sid}/recurring").json()["items"]}
    return client, sid, items


def post(client, sid, item, what, body):
    return client.post(f"/sessions/{sid}/items/{item['id']}/{what}", json=body)


def test_item_id_is_stable_and_ignores_claude_names(ctx):  # E04-REQ-17
    client, sid, items = ctx
    assert all(len(i["id"]) == 12 for i in items.values()) and len({i["id"] for i in items.values()}) == len(items)
    raw = detect(parse((GOLDEN / "statement.csv").read_bytes()))
    assert [i.id for i in raw] == [item_id(i.merchant, i.channel) for i in raw]  # from the extracted merchant, before any Claude name
    assert {i.id for i in raw} == {i["id"] for i in items.values()}  # enrichment does not change it
    assert item_id(" Cineflix Stream ", "upi_autopay") == item_id("Cineflix Stream", "upi_autopay") != item_id("Cineflix Stream", "card_si")
    assert item_id("NETFLIX", "upi_autopay") != item_id("Netflix", "upi_autopay")  # detect() groups them apart, so the ids differ


class Rename:
    """A Claude that names every item differently from its extracted merchant."""

    def complete(self, prompt, timeout):
        import json
        rows = json.loads(prompt[prompt.index("["):])
        return json.dumps([{"id": r["id"], "merchant": "Friendly Name", "category": "other", "explanation": "A plain note.", "merchant_confidence": "high"} for r in rows])


def test_item_id_survives_a_claude_rename(tmp_path):  # E04-REQ-17: with or without Claude names
    plain = TestClient(create_app(SessionStore(30), tmp_path / "a.jsonl"))
    named = TestClient(create_app(SessionStore(30), tmp_path / "b.jsonl", Rename()))
    ids = []
    for c in (plain, named):
        sid = c.post("/sessions").json()["session_id"]
        c.post(f"/sessions/{sid}/statements", files={"file": ("statement.csv", (GOLDEN / "statement.csv").read_bytes())})
        items = c.get(f"/sessions/{sid}/recurring").json()["items"]
        ids.append(sorted(i["id"] for i in items))
    assert ids[0] == ids[1] and any(i["merchant"] == "Friendly Name" for i in items)


class Counting:
    def __init__(self):
        self.calls = 0

    def complete(self, prompt, timeout):
        self.calls += 1
        raise TimeoutError


def test_a_post_never_calls_claude(tmp_path):  # Never: Claude calls for new work
    claude = Counting()
    client = TestClient(create_app(SessionStore(30), tmp_path / "c.jsonl", claude))
    sid = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid}/statements", files={"file": ("statement.csv", (GOLDEN / "statement.csv").read_bytes())})
    item = detect(parse((GOLDEN / "statement.csv").read_bytes()))[0]
    assert client.post(f"/sessions/{sid}/items/{item.id}/action", json={"action": "cancel"}).status_code == 200
    assert claude.calls == 0


def test_each_report_logs_one_line_when_its_session_ends(ctx, caplog):  # OKR-8, OKR-10 without any id
    client, sid, items = ctx
    item = next(iter(items.values()))  # ctx already fetched the report once
    post(client, sid, item, "action", {"action": "cancel"})
    post(client, sid, item, "action", {"action": "cancel"})  # a repeat tap does not make a second report
    with caplog.at_level(logging.INFO, logger="autopay"):
        assert client.delete(f"/sessions/{sid}").status_code == 204
    lines = [r.getMessage() for r in caplog.records if "event=report_ended" in r.getMessage()]
    assert len(lines) == 1 and re.fullmatch(r"event=report_ended marked=\d+ savings_band=(none|under_1000|1000_2499|2500_4199|4200_plus)", lines[0])
    assert sid not in lines[0] and "marked=1 " in lines[0]


def test_an_expired_session_logs_its_report_and_a_session_without_a_report_logs_nothing(tmp_path, caplog):
    clock = [0.0]
    store = SessionStore(30, clock=lambda: clock[0])
    client = TestClient(create_app(store, tmp_path / "c.jsonl"))
    a = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{a}/statements", files={"file": ("s.csv", (GOLDEN / "statement.csv").read_bytes())})
    client.get(f"/sessions/{a}/recurring")
    b = client.post("/sessions").json()["session_id"]  # never reaches a report
    clock[0] = 31 * 60
    with caplog.at_level(logging.INFO, logger="autopay"):
        assert client.get(f"/sessions/{b}").status_code == 404  # any request sweeps the expired ones
    lines = [r.getMessage() for r in caplog.records if "event=report_ended" in r.getMessage()]
    assert lines == ["event=report_ended marked=0 savings_band=none"]


def test_savings_sums_cancel_and_dispute_only(ctx):  # E04-REQ-13
    client, sid, items = ctx
    a, b, c = list(items.values())[:3]
    assert client.get(f"/sessions/{sid}/recurring").json()["savings_yearly"] == "0.00"
    post(client, sid, a, "action", {"action": "cancel"})
    post(client, sid, b, "action", {"action": "dispute"})
    r = post(client, sid, c, "action", {"action": "keep"}).json()
    assert Decimal(r["savings_yearly"]) == Decimal(a["yearly_cost"]) + Decimal(b["yearly_cost"])
    assert {i["id"]: i["action"] for i in r["items"] if i["action"]} == {a["id"]: "cancel", b["id"]: "dispute", c["id"]: "keep"}
    r = post(client, sid, a, "action", {"action": None}).json()  # clearing removes the choice and its savings
    assert Decimal(r["savings_yearly"]) == Decimal(b["yearly_cost"])


def test_bad_action_and_unknown_item_and_session(ctx):
    client, sid, items = ctx
    item = next(iter(items.values()))
    assert post(client, sid, item, "action", {"action": "delete"}).status_code == 422
    assert client.post(f"/sessions/{sid}/items/nope/action", json={"action": "keep"}).json()["error"]["code"] == "item_not_found"
    assert client.post(f"/sessions/missing/items/{item['id']}/action", json={"action": "keep"}).json()["error"]["code"] == "session_not_found"


def test_unused_mark_raises_and_clears_possibly_unused(ctx):  # E04-REQ-08
    client, sid, items = ctx
    item = items["CLOUDNEST STORAGE"]  # no flag from code; without Claude every item falls back, so match by extracted name
    flags = lambda r: [f["type"] for i in r["items"] if i["id"] == item["id"] for f in i["flags"]]
    assert "possibly_unused" in flags(post(client, sid, item, "unused", {"unused": True}).json())
    assert "possibly_unused" not in flags(post(client, sid, item, "unused", {"unused": False}).json())


def test_unused_mark_adds_no_second_flag(ctx):  # the gym item already carries code's possibly_unused and keeps just one
    client, sid, items = ctx
    flagged = items["IRONPEAK GYM"]
    r = post(client, sid, flagged, "unused", {"unused": True}).json()
    assert [f["type"] for i in r["items"] if i["id"] == flagged["id"] for f in i["flags"]].count("possibly_unused") == 1


def test_cancellation_date_names_later_debits_from_parsed_rows(ctx):  # E04-REQ-09, INV-3
    client, sid, items = ctx
    item = next(i for i in items.values() if len(i["amounts"]) > 2)
    early, last = item["amounts"][0]["date"], item["amounts"][-1]["date"]
    r = post(client, sid, item, "cancelled", {"date": early}).json()
    flag = next(f for i in r["items"] if i["id"] == item["id"] for f in i["flags"] if f["type"] == "charged_after_cancel")
    later = [a for a in item["amounts"] if a["date"] > early]
    assert all(a["date"] in flag["detail"] and a["amount"] in flag["detail"] for a in later) and f"{len(later)} debit(s)" in flag["detail"]
    r = post(client, sid, item, "cancelled", {"date": last}).json()  # nothing after the last debit
    assert not any(f["type"] == "charged_after_cancel" for i in r["items"] for f in i["flags"])
    assert post(client, sid, item, "cancelled", {"date": "not a date"}).status_code == 422


def test_user_input_dies_with_the_session(ctx):  # INV-8
    client, sid, items = ctx
    item = next(iter(items.values()))
    post(client, sid, item, "action", {"action": "cancel"})
    assert client.delete(f"/sessions/{sid}").status_code == 204
    sid2 = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid2}/statements", files={"file": ("statement.csv", (GOLDEN / "statement.csv").read_bytes())})
    assert client.get(f"/sessions/{sid2}/recurring").json()["savings_yearly"] == "0.00"


def test_events_are_count_only(ctx, caplog):  # E04-REQ-11
    client, sid, items = ctx
    item = next(iter(items.values()))
    with caplog.at_level(logging.INFO, logger="autopay"):
        post(client, sid, item, "action", {"action": "cancel"})
        post(client, sid, item, "unused", {"unused": True})
        post(client, sid, item, "cancelled", {"date": "2025-01-01"})
        assert client.post("/events", json={"event": "step_feedback", "channel": "upi_autopay", "app": "Google Pay", "step": 2, "option": "step_wrong"}).status_code == 204
    text = " | ".join(r.getMessage() for r in caplog.records if r.name == "autopay" and "event=" in r.getMessage())
    for name in ("action_set", "unused_marked", "cancellation_date_given", "step_feedback"):
        assert f"event={name}" in text
    for secret in (item["merchant"], item["raw_narration"], item["amounts"][0]["amount"], sid, "2025-01-01"):
        assert secret not in text


@pytest.mark.parametrize("body", [
    {"event": "unknown"}, {"event": "dispute_copied", "bank": "hdfc", "merchant": "Netflix"}, {"event": "dispute_copied", "bank": "my account 1234-5678!"},
    {"event": "is_this_yours", "answer": {"x": 1}}, {"event": "dispute_copied", "bank": "x" * 40}, {},
    {"event": "dispute_copied", "bank": "NETFLIX 199"}, {"event": "dispute_copied", "bank": "netflix"}, {"event": ["x"]}, {"event": {}}, {"event": 5},
    {"event": "step_feedback", "channel": "upi_autopay", "app": "Google Pay", "step": 99, "option": "step_wrong"},
    {"event": "step_feedback", "channel": "upi_autopay", "app": "Google Pay", "step": True, "option": "step_wrong"},
])
def test_events_refuse_unknown_names_fields_and_free_text(ctx, caplog, body):
    client = ctx[0]
    with caplog.at_level(logging.INFO, logger="autopay"):
        r = client.post("/events", json=body)
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_event"
    assert not any("event=" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("what,body", [("cancelled", {"date": 0}), ("cancelled", {"date": "2025-13-40"}), ("cancelled", {"date": "2025-01-01T10:00:00"}),
                                       ("unused", {"unused": "yes"}), ("unused", {"unused": 1}), ("action", {"action": "KEEP"})])
def test_bodies_are_strict(ctx, what, body):  # matrix: bad date 422
    client, sid, items = ctx
    assert post(client, sid, next(iter(items.values())), what, body).status_code == 422


def test_items_report_the_users_own_unused_mark(ctx):  # the web checkbox follows this, not the flag
    client, sid, items = ctx
    gym = items["IRONPEAK GYM"]  # code already flags it possibly_unused
    assert gym["unused"] is False
    r = post(client, sid, gym, "unused", {"unused": True}).json()
    assert next(i for i in r["items"] if i["id"] == gym["id"])["unused"] is True
    r = post(client, sid, gym, "unused", {"unused": False}).json()
    assert next(i for i in r["items"] if i["id"] == gym["id"])["unused"] is False


# ---- Story 5.1: savings summary PDF (E05-REQ-01..07) ----
import io
import re

import pdfplumber


def pdf_text(resp):
    with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
        assert len(pdf.pages) == 1  # E05-REQ-05 one page
        return " ".join(pdf.pages[0].extract_text().split())  # wrapped cells join with spaces


def mark(client, sid, items, names, action):
    for n in names:
        assert post(client, sid, items[n], "action", {"action": action}).status_code == 200


def test_summary_lists_marked_items_and_matches_the_report_total(ctx, caplog):  # E05-REQ-01, 02, 04, 06, 07
    client, sid, items = ctx
    mark(client, sid, items, ["IRONPEAK GYM", "CINEFLIX STREAM"], "cancel")
    mark(client, sid, items, ["TUNEWAVE MUSIC"], "dispute")
    total = client.get(f"/sessions/{sid}/recurring").json()["savings_yearly"]
    with caplog.at_level(logging.INFO, logger="autopay"):
        r = client.get(f"/sessions/{sid}/summary.pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    text = pdf_text(r)
    for n in ("IRONPEAK GYM", "CINEFLIX STREAM", "TUNEWAVE MUSIC"):
        assert n in text or f"Possibly {n}" in text
    assert {"Dispute", "decides)"} <= set(text.split()) and "not financial advice" in text  # the Action cell wraps, so check its words
    stated = re.search(r"add up to about Rs ([\d,]+\.\d\d)", text).group(1)
    assert stated.replace(",", "") == total  # E05-REQ-02
    assert not any(i["raw_narration"] in text for i in items.values())  # no raw narration
    assert "event=savings_exported items=3" in caplog.text and "IRONPEAK" not in caplog.text
    after = client.get(f"/sessions/{sid}/recurring")
    assert after.status_code == 200 and after.json()["savings_yearly"] == total  # E05-REQ-04 the Session stays open


def test_summary_refuses_when_nothing_is_marked(ctx):  # E05-REQ-03
    client, sid, _ = ctx
    r = client.get(f"/sessions/{sid}/summary.pdf")
    assert r.status_code == 409 and r.json()["error"]["code"] == "nothing_marked"
    assert client.get("/sessions/nope/summary.pdf").status_code == 404


def test_summary_caps_at_twelve_rows_with_a_rest_line():  # E05-REQ-05
    from datetime import date
    from autopay.report import summary_pdf
    items = [{"merchant": f"MERCHANT{n}", "channel": "other", "action": "cancel", "monthly_cost": "10.00", "yearly_cost": f"{100 + n}.00", "merchant_confidence": "high", "is_this_yours": False} for n in range(14)]
    with pdfplumber.open(io.BytesIO(summary_pdf(items, "1500.00", date(2026, 12, 9)))) as pdf:
        assert len(pdf.pages) == 1
        text = " ".join(pdf.pages[0].extract_text().split())
    assert "MERCHANT13" in text and "MERCHANT0 " not in text and "MERCHANT1 " not in text  # the two cheapest are folded into the rest line
    assert "and 2 more" in text and "Rs 201.00" in text  # 100 + 101 for the two cheapest


def test_long_names_and_big_amounts_still_fit_one_page():  # E05-REQ-05
    from datetime import date
    from autopay.report import summary_pdf
    items = [{"merchant": ("VERYLONGMERCHANTNAME" * 5) + str(n), "channel": "card_si", "action": "dispute", "monthly_cost": "1234567.00", "yearly_cost": f"{14814804 + n}.00", "merchant_confidence": "low", "is_this_yours": True} for n in range(15)]
    with pdfplumber.open(io.BytesIO(summary_pdf(items, "999999999.00", date(2026, 12, 9)))) as pdf:
        assert len(pdf.pages) == 1
        text = " ".join(pdf.pages[0].extract_text().split())
    assert "Rs 12,34,567.00" in text and "and 3 more" in text


def test_indian_grouping():
    from autopay.report import rupees
    assert rupees("221400.00") == "Rs 2,21,400.00" and rupees("75.00") == "Rs 75.00" and rupees("1499.00") == "Rs 1,499.00"


def test_a_yes_answer_drops_possibly_from_the_pdf_but_low_confidence_keeps_it():
    from autopay.report import name
    unsure = {"id": "a", "merchant": "Netflix", "merchant_confidence": "high", "is_this_yours": True}
    assert name(unsure) == "Possibly Netflix"
    assert name(unsure, frozenset({"a"})) == "Netflix"
    assert name({**unsure, "merchant_confidence": "low"}, frozenset({"a"})) == "Possibly Netflix"
