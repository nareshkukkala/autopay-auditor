"""FastAPI app: consent, upload, delete (AD-2, AD-3, AD-8)."""
import logging
import os
import threading
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartParser

from autopay.api import consent
from autopay.api.sessions import MAX_FILES, SessionStore
from autopay.detect import detect, totals
from autopay.enrich import AnthropicClient, ClaudeCliClient, Client, enrich
from autopay.ingest import UnreadableStatement, UnsupportedFormat, holder_name, parse
from autopay.models import Transaction

MAX_BYTES = 10 * 1024 * 1024
log = logging.getLogger("autopay")
# Starlette spools uploads above 1 MB to a temp file; keep every allowed file in memory (E02-REQ-13).
MultiPartParser.spool_max_size = MAX_BYTES + 1


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def create_app(store: SessionStore | None = None, consent_log: Path | None = None, claude: Client | None = None) -> FastAPI:
    app = FastAPI(title="AutoPay Auditor API")
    store = store or SessionStore(int(os.getenv("SESSION_IDLE_MINUTES", "30")))
    consent_log = consent_log or Path(os.getenv("CONSENT_LOG_PATH", "consent.jsonl"))
    retention = int(os.getenv("CONSENT_RETENTION_DAYS", "30"))
    app.state.store = store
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
        consent.append(consent_log, s.id, retention)
        return {"session_id": s.id}

    @app.post("/sessions/{session_id}/statements")
    async def upload(session_id: str, request: Request):
        form = await request.form()
        names = [*form.keys(), *request.query_params.keys(), *(getattr(v, "filename", "") or "" for v in form.values())]
        if any("password" in name.lower() for name in names):
            raise ApiError(400, "password_not_accepted", "Unlock the PDF in your browser before uploading.")
        s = store.get(session_id)
        if s is None or not consent.has_consent(consent_log, session_id):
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
        log.info("parsed session=%s transactions=%d", s.id, len(s.transactions))  # counts only (OKR-9)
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

    @app.get("/sessions/{session_id}/recurring")
    def recurring(session_id: str):
        s = store.get(session_id)
        if s is None:
            raise ApiError(404, "session_not_found", "No such session.")
        with enrich_lock:
            return _recurring(s)

    def _recurring(s):
        found = detect(s.transactions)
        keys = [(i.merchant, i.channel) for i in found]
        todo = [(k, i) for k, i in zip(keys, found) if k not in s.enriched]
        fresh = {}
        if todo:  # AD-5: detect -> mask -> enrich -> report; enrich masks inside and shares the Session's request budget
            fresh = {k: e for (k, _), e in zip(todo, enrich([i for _, i in todo], claude, tuple(s.holders), s.claude_budget))}
            s.enriched.update({k: e for k, e in fresh.items() if e.enriched})  # a failed request is retried next fetch while budget remains
            log.info("enrich session=%s claude_requests_left=%d", s.id, s.claude_budget[0])  # counts only
        items = [s.enriched.get(k) or fresh[k] for k in keys]
        return {"items": [i.model_dump(mode="json") for i in items], **totals(items)}

    return app


app = create_app()
