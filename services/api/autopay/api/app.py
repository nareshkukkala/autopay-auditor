"""FastAPI app: consent, upload, delete (AD-2, AD-3, AD-8)."""
import logging
import re
import os
import threading
import time
from collections import deque
from decimal import Decimal
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, StrictBool
from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartParser

from autopay.api import consent
from autopay.api.sessions import MAX_FILES, SessionStore
from autopay.detect import charged_after, detect, totals
from autopay.enrich import AnthropicClient, ClaudeCliClient, Client, enrich
from autopay.ingest import UnreadableStatement, UnsupportedFormat, holder_name, parse
from autopay.models import ActionName, Transaction
from autopay.report import summary_pdf

MAX_BYTES = 10 * 1024 * 1024
log = logging.getLogger("autopay")
# Starlette spools uploads above 1 MB to a temp file; keep every allowed file in memory (E02-REQ-13).
MultiPartParser.spool_max_size = MAX_BYTES + 1


# Web-side events and the fields each may carry. Values are short enum-like words, never text from a statement (E04-REQ-11).
CHANNELS = {"upi_autopay", "card_si", "nach_ecs", "other"}
BANKS = {"hdfc", "sbi", "icici", "axis", "union"}
# Every field has a fixed value set, so no statement text can reach the log (E04-REQ-11). shortcut: app names mirror guidance.json; add new apps here.
EVENTS = {
    "report_viewed": {}, "cancellation_confirmed": {}, "cancellation_failed": {},
    "cancel_guide_opened": {"channel": CHANNELS},
    "step_feedback": {"channel": CHANNELS, "app": {"Google Pay", "PhonePe", "Paytm", "Another app", "none"}, "step": set(range(1, 7)),
                      "option": {"app_differs", "option_missing", "step_wrong", "something_else"}},
    "dispute_copied": {"bank": BANKS}, "grievance_opened": {"bank": BANKS},
    "is_this_yours": {"answer": {"yes", "no", "not_sure"}},
    "anything_missing": {"chip": {"other_account", "yearly", "not_in_months", "nothing_missing"}},
}


def savings_band(yearly: str) -> str:
    """Coarse band of the savings total, on the OKR-8 thresholds, so the log never holds an exact rupee amount (E04-REQ-11)."""
    v = Decimal(yearly)
    return "none" if v == 0 else "under_1000" if v < 1000 else "1000_2499" if v < 2500 else "2500_4199" if v < 4200 else "4200_plus"


class ActionBody(BaseModel):
    action: ActionName | None  # null clears the choice


class UnusedBody(BaseModel):
    unused: StrictBool  # no "yes" or 1


class CancelledBody(BaseModel):
    date: str | None  # ISO YYYY-MM-DD only, parsed in the route; null clears the date


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


class _HideSessionIds(logging.Filter):
    """The server's request log would otherwise print /sessions/<id>/... and tie a user's calls together."""
    def filter(self, record):
        if isinstance(record.args, tuple):
            record.args = tuple(_UUID.sub("<session>", a) if isinstance(a, str) else a for a in record.args)
        return True


logging.getLogger("uvicorn.access").addFilter(_HideSessionIds())


def create_app(store: SessionStore | None = None, consent_log: Path | None = None, claude: Client | None = None, events_per_minute: int = 600) -> FastAPI:
    app = FastAPI(title="AutoPay Auditor API")
    store = store or SessionStore(int(os.getenv("SESSION_IDLE_MINUTES", "30")))
    consent_log = consent_log or Path(os.getenv("CONSENT_LOG_PATH", "consent.jsonl"))
    retention = int(os.getenv("CONSENT_RETENTION_DAYS", "30"))
    app.state.store = store

    def report_ended(s):
        """One count-only line per report, written as its Session ends, so OKR-8 and OKR-10 count each report once with no id (E04-REQ-11)."""
        if not s.reported:
            return
        out = _recurring(s, ask=False)
        n = sum(1 for i in out["items"] if i["action"] in ("cancel", "dispute"))
        log.info("event=report_ended marked=%d savings_band=%s", n, savings_band(out["savings_yearly"]))

    store.on_end = report_ended

    @app.on_event("startup")
    def start_sweeper():  # real runs only; tests drive store.sweep() with their own clock
        def loop():
            while True:
                time.sleep(60)
                store.sweep()
        threading.Thread(target=loop, daemon=True).start()
    consented: set[str] = set()  # sessions that gave consent in this process; the log is append-only evidence, not read per request
    event_times: deque[float] = deque()  # one shared window: events carry no client identity, so the limit is global (shortcut: per-client limits need an identity we avoid)
    enrich_lock = threading.Lock()  # the route runs in a threadpool; the Claude request budget is shared state
    if claude is None and os.getenv("ANTHROPIC_API_KEY"):  # no key: items take the raw-narration fallback
        claude = AnthropicClient()
    elif claude is None and os.getenv("CLAUDE_BACKEND") == "cli":  # local use on a claude.ai subscription
        claude = ClaudeCliClient()
    if origin := os.getenv("ALLOWED_ORIGIN"):
        app.add_middleware(CORSMiddleware, allow_origins=[origin], allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(ApiError)
    async def _err(_: Request, e: ApiError):
        return JSONResponse({"error": {"code": e.code, "message": e.message}}, status_code=e.status)

    @app.exception_handler(HTTPException)
    async def _http(_: Request, e: HTTPException):
        return JSONResponse({"error": {"code": "not_found" if e.status_code == 404 else "http_error", "message": "Request not accepted."}}, status_code=e.status_code)

    @app.exception_handler(RequestValidationError)
    async def _invalid(_: Request, e: RequestValidationError):
        return JSONResponse({"error": {"code": "invalid_request", "message": "Request is malformed."}}, status_code=422)

    @app.post("/sessions", status_code=201)
    def create_session():
        s = store.create()
        try:
            consent.append(consent_log, s.id, retention)
        except OSError:  # no record, no consent: the Session is dropped and nothing can be uploaded (AD-8)
            store.delete(s.id)
            log.error("consent log not writable")
            raise ApiError(503, "consent_not_recorded", "We could not record your consent, so nothing was started. Please try again later.")
        consented.add(s.id)
        return {"session_id": s.id}

    @app.post("/sessions/{session_id}/statements")
    async def upload(session_id: str, request: Request):
        if int(request.headers.get("content-length") or 0) > MAX_BYTES + 1_000_000:  # refuse before any body is buffered (one file per request)
            raise ApiError(413, "upload_limit", "A file may be at most 10 MB.")
        form = await request.form()
        names = [*form.keys(), *request.query_params.keys(), *(getattr(v, "filename", "") or "" for v in form.values())]
        if any("password" in name.lower() for name in names):
            raise ApiError(400, "password_not_accepted", "Unlock the PDF in your browser before uploading.")
        s = store.get(session_id)
        if s is None or session_id not in consented:
            raise ApiError(403, "consent_required", "Give consent before uploading a statement.")
        files = [v for v in form.values() if hasattr(v, "read")]
        if s.files + len(files) > MAX_FILES:
            raise ApiError(413, "upload_limit", "A session holds at most 12 files.")
        added: list[Transaction] = []
        holders: set[str] = set()
        for f in files:
            data = await f.read()
            if len(data) > MAX_BYTES:
                raise ApiError(413, "upload_limit", "A file may be at most 10 MB.")
            if h := holder_name(data):
                holders.add(h)
            try:
                added += parse(data)
            except UnsupportedFormat:
                raise ApiError(422, "unsupported_format", "This statement layout is not supported. Supported banks: HDFC, SBI, ICICI, Axis, Union Bank.")
            except UnreadableStatement:
                raise ApiError(422, "unreadable_statement", "A row in this statement could not be read.")
        s.files += len(files)
        s.transactions += added
        s.holders |= holders
        s.enriched.clear()  # new rows can change the items
        log.info("parsed transactions=%d", len(s.transactions))  # counts only (OKR-9)
        return {"transactions": [t.model_dump(mode="json") for t in s.transactions]}

    @app.delete("/sessions/{session_id}", status_code=204)
    def delete_session(session_id: str):
        if not store.delete(session_id):
            raise ApiError(404, "session_not_found", "No such session.")
        return Response(status_code=204)

    @app.get("/sessions/{session_id}")
    def get_session(session_id: str):
        s = store.get(session_id)
        if s is None:
            raise ApiError(404, "session_not_found", "No such session.")
        return {"session_id": s.id, "files": s.files, "transactions": len(s.transactions)}

    @app.get("/sessions/{session_id}/summary.pdf")
    def summary(session_id: str, mine: str = ""):
        """One-page savings summary of items marked Cancel or Dispute; built in memory, the Session stays open (E05-REQ-01..07)."""
        s = store.get(session_id)
        if s is None:
            raise ApiError(404, "session_not_found", "No such session.")
        with enrich_lock:
            payload = _recurring(s, ask=False)
        marked = [i for i in payload["items"] if i["action"] in ("cancel", "dispute")]
        if not marked:
            raise ApiError(409, "nothing_marked", "Mark an item Cancel or Dispute first.")
        confirmed = frozenset(mine.split(",")) & {i["id"] for i in marked}  # item ids only, answered Yes on the report; nothing else is read from the query
        pdf = summary_pdf(marked, payload["savings_yearly"], date.today(), confirmed)
        log.info("event=savings_exported items=%d", len(marked))  # count only (OKR-8)
        return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="savings-summary.pdf"'})

    @app.get("/sessions/{session_id}/recurring")
    def recurring(session_id: str):
        s = store.get(session_id)
        if s is None:
            raise ApiError(404, "session_not_found", "No such session.")
        s.reported = True
        with enrich_lock:
            return _recurring(s)

    def _recurring(s, ask=True):
        """ask=False builds the payload from cache and fallbacks and never calls Claude, so a user-input post spends no request budget."""
        found = detect(s.transactions)
        keys = [(i.merchant, i.channel) for i in found]
        todo = [(k, i) for k, i in zip(keys, found) if k not in s.enriched]
        fresh = {}
        if todo:  # AD-5: detect -> mask -> enrich -> report; enrich masks inside and shares the Session's request budget
            fresh = {k: e for (k, _), e in zip(todo, enrich([i for _, i in todo], claude if ask else None, tuple(s.holders), s.claude_budget))}
            s.enriched.update({k: e for k, e in fresh.items() if e.enriched})  # fallbacks are never cached  # a failed request is retried next fetch while budget remains
            log.info("enrich claude_requests_left=%d", s.claude_budget[0])  # counts only
        items = [_with_user_input(s, s.enriched.get(k) or fresh[k]) for k in keys]
        return {"items": [i.model_dump(mode="json") for i in items], **totals(items)}

    def _with_user_input(s, item):
        """Overlay the user's action, unused mark and cancellation date; the cached item stays untouched (E04-REQ-08, 09)."""
        flags = list(item.flags)
        if item.id in s.unused and not any(f["type"] == "possibly_unused" for f in flags):
            flags.append({"type": "possibly_unused", "detail": "you marked this as not used"})
        if (d := s.cancelled.get(item.id)):
            flags += charged_after(item, d)
        return item.model_copy(update={"flags": flags, "action": s.actions.get(item.id), "unused": item.id in s.unused})

    def _known_item(session_id: str, item_id: str):
        s = store.get(session_id)
        if s is None:
            raise ApiError(404, "session_not_found", "No such session.")
        if item_id not in {i.id for i in detect(s.transactions)}:
            raise ApiError(404, "item_not_found", "No such item in this session.")
        return s

    @app.post("/sessions/{session_id}/items/{item_id}/action")
    def set_action(session_id: str, item_id: str, body: ActionBody):
        s = _known_item(session_id, item_id)
        s.actions.pop(item_id, None) if body.action is None else s.actions.__setitem__(item_id, body.action)
        out = _recurring(s, ask=False)
        log.info("event=action_set action=%s", body.action or "cleared")
        return out

    @app.post("/sessions/{session_id}/items/{item_id}/unused")
    def set_unused(session_id: str, item_id: str, body: UnusedBody):
        s = _known_item(session_id, item_id)
        (s.unused.add if body.unused else s.unused.discard)(item_id)
        out = _recurring(s, ask=False)
        log.info("event=unused_marked unused=%s", str(body.unused).lower())
        return out

    @app.post("/sessions/{session_id}/items/{item_id}/cancelled")
    def set_cancelled(session_id: str, item_id: str, body: CancelledBody):
        s = _known_item(session_id, item_id)
        try:
            when = None if body.date is None else date.fromisoformat(body.date)
        except ValueError:
            raise ApiError(422, "invalid_request", "Date must be YYYY-MM-DD.")
        s.cancelled.pop(item_id, None) if when is None else s.cancelled.__setitem__(item_id, when)
        out = _recurring(s, ask=False)
        log.info("event=cancellation_date_given given=%s", str(when is not None).lower())
        return out

    @app.post("/events", status_code=204)
    def event(body: dict):
        """Count-only web events (E04-REQ-11). Unknown names, fields or free text are refused, never logged."""
        now = time.monotonic()
        while event_times and now - event_times[0] > 60:
            event_times.popleft()
        if len(event_times) >= events_per_minute:
            raise ApiError(429, "rate_limited", "Too many events. Try again shortly.")
        event_times.append(now)
        name = body.get("event")
        fields = {k: v for k, v in body.items() if k != "event"}
        allowed = EVENTS.get(name) if isinstance(name, str) else None
        if allowed is None or set(fields) - set(allowed) or any(not isinstance(v, (str, int)) or isinstance(v, bool) or v not in allowed[k] for k, v in fields.items()):
            raise ApiError(422, "invalid_event", "Event not accepted.")
        log.info("event=%s %s", name, " ".join(f"{k}={str(v).replace(' ', '_')}" for k, v in sorted(fields.items())).strip())
        return Response(status_code=204)

    return app


app = create_app()
