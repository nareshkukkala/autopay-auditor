"""Append-only consent log (AD-8). A line holds no name, account or file data."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

CONSENT_VERSION = "2026-12-v1"
PURPOSE = "find recurring payments in uploaded statements"


def append(path: Path, session_id: str, retention_days: int) -> None:
    line = {
        "session_id": session_id,
        "purpose": PURPOSE,
        "retention_days": retention_days,
        "consent_version": CONSENT_VERSION,
        "at": datetime.now(timezone.utc).isoformat(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
        f.flush()
        os.fsync(f.fileno())  # consent is evidence: it is on disk before the Session exists
