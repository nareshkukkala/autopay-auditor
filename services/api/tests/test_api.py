import json
import logging
import os
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autopay.api.app import MAX_BYTES, create_app
from autopay.api.sessions import SessionStore

GOLDEN = Path(__file__).resolve().parents[3] / "eval" / "golden" / "hdfc"


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


@pytest.fixture
def ctx(tmp_path):
    clock = Clock()
    store = SessionStore(30, clock)
    log = tmp_path / "consent.jsonl"
    return TestClient(create_app(store, log)), clock, log


def new_session(client):
    r = client.post("/sessions")
    assert r.status_code == 201
    return r.json()["session_id"]


def upload(client, sid, name, data=None, **extra):
    data = data if data is not None else (GOLDEN / name).read_bytes()
    return client.post(f"/sessions/{sid}/statements", files={"file": (name, data)}, data=extra)


def expected():
    return [
        {k: t[k] for k in ("date", "description", "debit", "credit", "balance")}
        for t in json.loads((GOLDEN / "labels.json").read_text())["transactions"]
    ]


def test_consent_creates_session_and_one_clean_log_line(ctx):  # E02-REQ-01
    client, _, log = ctx
    sid = new_session(client)
    lines = log.read_text().splitlines()
    assert len(lines) == 1
    line = json.loads(lines[0])
    assert set(line) == {"session_id", "purpose", "retention_days", "consent_version", "at"}
    assert line["session_id"] == sid and len(sid) == 36


def test_consent_that_cannot_be_recorded_starts_no_session(tmp_path):  # AD-8: no record, no Session
    client = TestClient(create_app(SessionStore(30), tmp_path))  # a directory, so the log cannot be written
    r = client.post("/sessions")
    assert r.status_code == 503 and r.json()["error"]["code"] == "consent_not_recorded"
    assert "session_id" not in r.text


def test_upload_to_unknown_session_needs_consent(ctx):  # E02-REQ-02
    r = upload(ctx[0], "00000000-0000-4000-8000-000000000000", "statement.csv")
    assert r.status_code == 403 and r.json()["error"]["code"] == "consent_required"


def test_password_field_refused(ctx):  # E02-REQ-05, INV-2
    client = ctx[0]
    sid = new_session(client)
    r = upload(client, sid, "statement.csv", pdf_password="x")
    assert r.status_code == 400 and r.json()["error"]["code"] == "password_not_accepted"


@pytest.mark.parametrize("name", ["statement.pdf", "statement.csv"])
def test_hdfc_transactions_equal_labels(ctx, name):  # E02-REQ-06, E02-REQ-07, OKR-1
    client = ctx[0]
    sid = new_session(client)
    r = upload(client, sid, name)
    assert r.status_code == 200
    assert r.json()["transactions"] == expected()


def test_limits(ctx):  # E02-REQ-09
    client = ctx[0]
    sid = new_session(client)
    r = upload(client, sid, "big.csv", b"x" * (MAX_BYTES + 1))
    assert r.json()["error"]["code"] == "upload_limit"
    csv = (GOLDEN / "statement.csv").read_bytes()
    for _ in range(12):
        assert upload(client, sid, "statement.csv", csv).status_code == 200
    r = upload(client, sid, "statement.csv", csv)
    assert r.status_code == 413 and r.json()["error"]["code"] == "upload_limit"


def test_delete_and_idle(ctx):  # E02-REQ-11, E02-REQ-12, INV-8
    client, clock, _ = ctx
    sid = new_session(client)
    assert client.delete(f"/sessions/{sid}").status_code == 204
    assert client.get(f"/sessions/{sid}").json()["error"]["code"] == "session_not_found"
    sid = new_session(client)
    clock.t += 31 * 60
    assert client.get(f"/sessions/{sid}").status_code == 404


def test_idle_timer_resets_on_activity(ctx):  # E02-REQ-12
    client, clock, _ = ctx
    sid = new_session(client)
    clock.t += 20 * 60
    assert client.get(f"/sessions/{sid}").status_code == 200
    clock.t += 20 * 60
    assert client.get(f"/sessions/{sid}").status_code == 200


def test_nothing_written_to_disk(ctx, monkeypatch):  # E02-REQ-13
    client = ctx[0]
    sid = new_session(client)
    tmp = Path(tempfile.gettempdir())
    before = set(os.listdir(tmp))
    upload(client, sid, "statement.pdf")
    assert set(os.listdir(tmp)) - before == set()


def test_oversized_body_is_refused_before_it_is_read(ctx):  # a 12 MB body never reaches the parser
    client = ctx[0]
    sid = new_session(client)
    r = client.post(f"/sessions/{sid}/statements", content=b"x" * 12_000_000, headers={"content-type": "multipart/form-data; boundary=b"})
    assert r.status_code == 413 and r.json()["error"]["code"] == "upload_limit"


def test_sweep_deletes_idle_sessions_without_a_request():  # INV-8
    clock = [0.0]
    store = SessionStore(30, clock=lambda: clock[0])
    s = store.create()
    clock[0] = 31 * 60
    store.sweep()
    assert store._items == {}


def test_a_large_upload_is_never_spooled_to_disk(ctx, monkeypatch):  # E02-REQ-13 with a 5 MB file, past the 1 MB spool threshold
    import autopay.api.app as appmod
    client = ctx[0]
    sid = new_session(client)
    tmp = Path(tempfile.gettempdir())
    before = {p for p in tmp.rglob("*")}
    during = []
    monkeypatch.setattr(appmod, "parse", lambda data: during.append({p for p in tmp.rglob("*")} - before) or [])
    assert upload(client, sid, "big.csv", b"x" * 5_000_000).status_code == 200
    assert during == [set()]


def test_unsupported_format(ctx):  # INV-9 / unsupported_format
    client = ctx[0]
    sid = new_session(client)
    r = upload(client, sid, "x.csv", b"not,a,statement\n1,2,3\n")
    assert r.status_code == 422 and r.json()["error"]["code"] == "unsupported_format"


def test_activation_log_is_count_only(ctx, caplog):  # E02-REQ-15, OKR-9
    client = ctx[0]
    sid = new_session(client)
    with caplog.at_level(logging.INFO, logger="autopay"):
        upload(client, sid, "statement.csv")
    msgs = [r.getMessage() for r in caplog.records if r.name == "autopay"]
    assert msgs == [f"parsed transactions={len(expected())}"]


def test_damaged_row_fails_loudly(ctx):  # OKR-1: no silently dropped rows
    client = ctx[0]
    sid = new_session(client)
    good = (GOLDEN / "statement.csv").read_bytes().decode().splitlines()
    bad = "\n".join([good[0], "31/02/26,BROKEN,1,31/02/26,10.00,,5.00"]).encode()
    r = upload(client, sid, "x.csv", bad)
    assert r.status_code == 422 and r.json()["error"]["code"] == "unreadable_statement"


def test_password_in_query_or_filename_refused(ctx):  # INV-2
    client = ctx[0]
    sid = new_session(client)
    r = client.post(f"/sessions/{sid}/statements?password=x", files={"file": ("a.csv", b"x")})
    assert r.json()["error"]["code"] == "password_not_accepted"
    r = client.post(f"/sessions/{sid}/statements", files={"file": ("my-password.pdf", b"x")})
    assert r.json()["error"]["code"] == "password_not_accepted"


def test_errors_use_one_envelope(ctx):
    assert ctx[0].get("/nope").json()["error"]["code"] == "not_found"


def test_request_log_hides_session_ids():  # INV-8: no line ties one user's calls together
    import logging
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d', ("1.2.3.4", "GET", "/sessions/4109cf7c-a1e9-466c-ac2d-55e333601c36/recurring", "1.1", 200), None)
    assert all(f.filter(rec) for f in logging.getLogger("uvicorn.access").filters)
    assert "4109cf7c" not in rec.getMessage() and "/sessions/<session>/recurring" in rec.getMessage()
