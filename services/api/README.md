# AutoPay Auditor API

Run: `uv run uvicorn autopay.api.app:app --port 8000` from this folder.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `CONSENT_LOG_PATH` | `consent.jsonl` | Append-only consent record, one line per Session: id, purpose, retention days, version, time. No names or statement data. |
| `CONSENT_RETENTION_DAYS` | `30` | Retention shown to the user and written to each consent line. |
| `SESSION_IDLE_MINUTES` | `30` | Idle time before a Session and its data are deleted. |
| `ALLOWED_ORIGIN` | none | Web origin allowed by CORS. |
| `ANTHROPIC_API_KEY` | none | Enables Claude naming; without it items use the raw-narration fallback. |

## Deploying: the consent file must live on durable storage

`consent.jsonl` is the only thing the service writes to disk. On a host that resets its disk on each deploy or restart (most container and serverless platforms), point `CONSENT_LOG_PATH` at a mounted persistent volume, for example `/data/consent.jsonl`. Without one, consent records are lost on restart.

The service fails closed: if the file cannot be written, `POST /sessions` returns 503 `consent_not_recorded` and no Session starts, so nobody uploads a statement without a recorded consent. Each line is flushed to disk before the Session exists.

A database is the alternative once the product keeps saved reports (the spine defers Postgres past the MVP).
