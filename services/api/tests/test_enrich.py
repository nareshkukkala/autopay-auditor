import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autopay.api.app import create_app
from autopay.api.sessions import SessionStore
from autopay.detect import detect
from autopay.enrich import BATCH, enrich, template, _request
from autopay.ingest import holder_name, parse
from autopay.mask import Masked, mask
from autopay.models import Transaction

GOLDEN = Path(__file__).resolve().parents[3] / "eval" / "golden" / "hdfc"
LABELS = json.loads((GOLDEN / "labels.json").read_text())


class Fake:
    """Records every request; answers from a function of the parsed prompt rows."""

    def __init__(self, answer=None, fail=0):
        self.prompts, self.fail, self.answer = [], fail, answer or self.good

    @staticmethod
    def good(rows):
        return [{"id": r["id"], "merchant": r["narration"].split("-")[-1].title()[:20] or "Shop", "category": "entertainment",
                 "explanation": "This charges you on a schedule.", "merchant_confidence": "high"} for r in rows]

    def complete(self, prompt, timeout):
        self.prompts.append(prompt)
        if self.fail > 0:
            self.fail -= 1
            raise TimeoutError
        rows = json.loads(prompt[prompt.index("["):])
        return json.dumps(self.answer(rows))


def items(n=3):
    return [i for i in detect(parse((GOLDEN / "statement.pdf").read_bytes()))][:n]


def many(n):
    out = []
    for k in range(n):
        out += detect([Transaction(date=date(2026, 1, 5), description=f"UPI-AUTOPAY-SHOP{k}-s{k}@ybl-{100000 + k}", debit=Decimal("10"), credit=Decimal(0), balance=Decimal(1))])
    return out


def test_mask_replaces_digit_runs_handles_and_names():  # E03-REQ-14
    m = mask("UPI-AUTOPAY-CINEFLIX-cineflix@okaxis-189557990659 ASHA VERMANI XX1399 id 123", ("Asha Vermani",))
    assert isinstance(m, Masked) and m == "UPI-AUTOPAY-CINEFLIX<UPI>-<NUM> <NAME> XX<NUM> id 123"
    assert mask("BY TRANSFER-UPI/DR/770182494644/CINEFLIX STREAM/cineflix@okaxis") == "BY TRANSFER-UPI/DR/<NUM>/CINEFLIX STREAM/<UPI>"
    assert mask("UPI/074489677023/AUTOPAY/CINEFLIX STREAM/cineflix@okaxis") == "UPI/<NUM>/AUTOPAY/CINEFLIX STREAM/<UPI>"


def test_enrich_refuses_unmasked_text():  # E03-REQ-14, AD-6
    with pytest.raises(TypeError):
        _request([(0, "UPI-AUTOPAY-X-x@ybl-123456", items(1)[0])])


def test_requests_hold_only_masked_narrations():  # E03-REQ-14, 15 (INV-5, INV-6)
    fake = Fake()
    enrich(items(9), fake, (LABELS["account_holder"],))
    text = " ".join(fake.prompts)
    assert not re.search(r"\d{4,}", text.split("Reply with JSON only")[1].split("\n", 1)[1])  # no digit run in the rows
    assert "@" not in text.split("\n", 1)[1] and LABELS["account_holder"] not in text and LABELS["account_number"][-4:] not in text
    assert "<UPI>" in text


def test_reply_sets_name_category_explanation_confidence():  # E03-REQ-15
    out = enrich(items(2), Fake(), ())
    assert all(i.category == "entertainment" and i.merchant_confidence == "high" and not i.is_this_yours for i in out)


@pytest.mark.parametrize("bad", ["It costs Rs 249 a month.", "Charged on 5 Nov.", "Costs ₹199.", "Costs 249 rupees"])
def test_numbers_in_a_reply_are_replaced_by_a_template(bad):  # E03-REQ-16 (INV-4)
    fake = Fake(lambda rows: [{**r0, "explanation": bad} for r0 in Fake.good(rows)])
    (item,) = enrich(items(1), fake, ())
    assert item.explanation == template(item, item.merchant) and not re.search(r"\d{3}", item.explanation.split("Rs")[0])


def test_dated_or_priced_name_is_replaced_by_the_narration_name():  # E03-REQ-16
    fake = Fake(lambda rows: [{**r0, "merchant": "Netflix Rs 199"} for r0 in Fake.good(rows)])
    base = items(1)[0]
    (item,) = enrich([base], fake, ())
    assert item.merchant == base.merchant


@pytest.mark.parametrize("mode", ["timeout", "garbage", "missing"])
def test_failures_fall_back_to_the_raw_narration_with_low_confidence(mode):  # E03-REQ-17
    fake = {"timeout": Fake(fail=9), "garbage": Fake(lambda rows: "not json"), "missing": Fake(lambda rows: [])}[mode]
    base = items(2)
    out = enrich(base, fake, ())
    assert [i.merchant for i in out] == [i.merchant for i in base]
    assert all(i.merchant_confidence == "low" and i.is_this_yours for i in out)
    assert len(fake.prompts) <= 2  # one request plus one retry


def test_one_retry_recovers():  # E03-REQ-17
    fake = Fake(fail=1)
    out = enrich(items(2), fake, ())
    assert len(fake.prompts) == 2 and all(i.merchant_confidence == "high" for i in out)


def test_no_client_means_fallback_for_every_item():  # offline use
    assert all(i.merchant_confidence == "low" for i in enrich(items(3), None, ()))


def test_low_confidence_raises_unrecognised_and_the_prompt_marker():  # E03-REQ-18 (INV-10)
    fake = Fake(lambda rows: [{**r0, "merchant_confidence": "low"} for r0 in Fake.good(rows)])
    (item,) = enrich(items(1), fake, ())
    assert item.is_this_yours and "unrecognised" in [f["type"] for f in item.flags]


def test_batches_of_25_and_at_most_five_requests():  # E03-REQ-15, 19
    fake, budget = Fake(), [5]
    out = enrich(many(130), fake, (), budget)
    assert len(fake.prompts) == 5 and budget == [0]
    assert sum(i.merchant_confidence == "high" for i in out) == 5 * BATCH
    assert all(len(json.loads(p[p.index("["):])) <= BATCH for p in fake.prompts)


@pytest.fixture
def api(tmp_path):
    fake = Fake(fail=99)
    return TestClient(create_app(SessionStore(30), tmp_path / "c.jsonl", fake)), fake


def test_api_report_never_blocks_and_requests_stay_under_the_cap(api):  # E03-REQ-17, 19
    client, fake = api
    sid = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid}/statements", files={"file": ("s.pdf", (GOLDEN / "statement.pdf").read_bytes())})
    for _ in range(6):
        r = client.get(f"/sessions/{sid}/recurring")
        assert r.status_code == 200 and r.json()["items"]
    assert len(fake.prompts) <= 5
    assert all(i["is_this_yours"] for i in r.json()["items"])


def test_api_name_flows_into_the_report(tmp_path):  # E03-REQ-15
    fake = Fake()
    client = TestClient(create_app(SessionStore(30), tmp_path / "c.jsonl", fake))
    sid = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid}/statements", files={"file": ("s.pdf", (GOLDEN / "statement.pdf").read_bytes())})
    body = client.get(f"/sessions/{sid}/recurring").json()
    assert {i["merchant_confidence"] for i in body["items"]} == {"high"} and len(fake.prompts) == 1
    client.get(f"/sessions/{sid}/recurring")
    assert len(fake.prompts) == 1  # cached


def test_holder_is_read_from_the_pdf_header_and_masked_in_production():  # E03-REQ-14, INV-6
    assert holder_name((GOLDEN / "statement.pdf").read_bytes()) == LABELS["account_holder"]
    assert holder_name((GOLDEN / "statement.csv").read_bytes()) is None


def test_masker_hides_hyphenated_handles_and_name_parts():  # INV-5, INV-6
    assert mask("UPI john-doe@ybl pay") == "UPI <UPI> pay"
    assert mask("UPI JOHN.DOE@YBL pay") == "UPI <UPI> pay"
    assert mask("to VERMANI ASHA", ("ASHA VERMANI",)) == "to <NAME> <NAME>"


@pytest.mark.parametrize("name", ["Netflix 249", "Netflix 5 Nov", "Hundred Store", "Jan 12/2026"])
def test_bare_amounts_and_dates_in_a_name_are_replaced(name):  # INV-4
    fake = Fake(lambda rows: [{**r0, "merchant": name} for r0 in Fake.good(rows)])
    base = items(1)[0]
    assert enrich([base], fake, ())[0].merchant == base.merchant


def test_digits_the_code_already_saw_are_allowed_in_a_name():  # XYZPAY 0042
    base = [i for i in items(9) if "0042" in i.merchant][0]
    fake = Fake(lambda rows: [{**r0, "merchant": "XYZPAY 0042"} for r0 in Fake.good(rows)])
    assert enrich([base], fake, ())[0].merchant == "XYZPAY 0042"


def test_numeric_category_is_dropped():  # INV-4
    fake = Fake(lambda rows: [{**r0, "category": "249"} for r0 in Fake.good(rows)])
    assert enrich(items(1), fake, ())[0].category is None


def test_fenced_json_reply_is_accepted():
    fake = Fake()
    real = fake.complete
    fake.complete = lambda prompt, timeout: "```json\n" + real(prompt, timeout) + "\n```"
    assert enrich(items(1), fake, ())[0].merchant_confidence == "high" and len(fake.prompts) == 1


def test_a_failed_batch_is_retried_on_the_next_fetch_not_cached(tmp_path):  # E03-REQ-17, 19
    fake = Fake(fail=2)  # first fetch: request and retry fail
    client = TestClient(create_app(SessionStore(30), tmp_path / "c.jsonl", fake))
    sid = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid}/statements", files={"file": ("s.pdf", (GOLDEN / "statement.pdf").read_bytes())})
    assert all(i["is_this_yours"] for i in client.get(f"/sessions/{sid}/recurring").json()["items"])
    assert {i["merchant_confidence"] for i in client.get(f"/sessions/{sid}/recurring").json()["items"]} == {"high"}


def test_requests_in_production_path_hold_no_holder_or_handle(tmp_path):  # INV-5, INV-6
    fake = Fake()
    client = TestClient(create_app(SessionStore(30), tmp_path / "c.jsonl", fake))
    sid = client.post("/sessions").json()["session_id"]
    client.post(f"/sessions/{sid}/statements", files={"file": ("s.pdf", (GOLDEN / "statement.pdf").read_bytes())})
    client.get(f"/sessions/{sid}/recurring")
    text = " ".join(fake.prompts)
    handles = set(re.findall(r"[\w.]+@[A-Za-z]+", (GOLDEN / "statement.csv").read_text()))
    assert handles and not any(h in text for h in handles) and "@" not in text.split("\n", 1)[1]
    assert LABELS["account_holder"] not in text and LABELS["account_number"][-4:] not in text


def test_cli_client_sends_the_prompt_on_stdin_with_no_tools_and_no_settings(monkeypatch):  # subscription backend
    import subprocess
    from autopay.enrich import ClaudeCliClient
    seen = {}

    def run(cmd, **kw):
        seen.update(cmd=cmd, **kw)
        return subprocess.CompletedProcess(cmd, 0, stdout="[]", stderr="")

    monkeypatch.setattr(subprocess, "run", run)
    assert ClaudeCliClient().complete("masked prompt", 20) == "[]"
    assert seen["input"] == "masked prompt" and seen["cmd"][:2] == ["claude", "-p"]
    assert "--tools" in seen["cmd"] and seen["cmd"][seen["cmd"].index("--tools") + 1] == ""
    assert seen["cmd"][seen["cmd"].index("--setting-sources") + 1] == ""


def test_cli_failure_falls_back_to_the_raw_narration(monkeypatch):  # E03-REQ-17
    import subprocess
    from autopay.enrich import ClaudeCliClient
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, stdout="", stderr="Not logged in"))
    out = enrich(items(2), ClaudeCliClient(), ())
    assert all(i.merchant_confidence == "low" and i.is_this_yours for i in out)
