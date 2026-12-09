"""In-memory session store (AD-3). Nothing here touches disk."""
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from autopay.models import Transaction

MAX_FILES = 12
MAX_CLAUDE_CALLS = 5


@dataclass
class Session:
    id: str
    last_seen: float
    files: int = 0
    transactions: list[Transaction] = field(default_factory=list)
    holders: set[str] = field(default_factory=set)  # account holder names from PDF headers, for the masker
    claude_budget: list[int] = field(default_factory=lambda: [MAX_CLAUDE_CALLS])  # requests left (spine spend breaker)
    actions: dict[str, str] = field(default_factory=dict)  # item id -> keep | cancel | dispute (INV-8: dies with the Session)
    unused: set[str] = field(default_factory=set)  # item ids the user marked unused
    cancelled: dict[str, date] = field(default_factory=dict)  # item id -> date the user says they cancelled
    enriched: dict = field(default_factory=dict)  # (merchant, channel) -> item; cleared when transactions change


class SessionStore:
    def __init__(self, idle_minutes: int = 30, clock: Callable[[], float] = time.monotonic):
        self._items: dict[str, Session] = {}
        self._idle = idle_minutes * 60
        self.clock = clock

    def create(self) -> Session:
        s = Session(id=str(uuid.uuid4()), last_seen=self.clock())
        self._items[s.id] = s
        return s

    def get(self, session_id: str) -> Session | None:
        """Return the live session and refresh its idle timer; sweep expired ones (E02-REQ-12)."""
        now = self.clock()
        for sid in [k for k, v in self._items.items() if now - v.last_seen > self._idle]:
            del self._items[sid]
        s = self._items.get(session_id)
        if s:
            s.last_seen = now
        return s

    def delete(self, session_id: str) -> bool:
        return self._items.pop(session_id, None) is not None
