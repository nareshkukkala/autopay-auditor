"""Append-only consent log (AD-8). A line holds no name, account or file data."""
import json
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
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")


def has_consent(path: Path, session_id: str) -> bool:
    if not path.exists():
        return False
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            if json.loads(line)["session_id"] == session_id:
                return True
        except (ValueError, KeyError):  # a damaged line is not consent
            continue
    return False
