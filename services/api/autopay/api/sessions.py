"""In-memory session store (AD-3). Nothing here touches disk."""
import threading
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
    reported: bool = False  # a report was built for this Session, so its end is one measurable report (OKR-8, OKR-10)
    enriched: dict = field(default_factory=dict)  # (merchant, channel) -> item; cleared when transactions change


class SessionStore:
    def __init__(self, idle_minutes: int = 30, clock: Callable[[], float] = time.monotonic):
        self._items: dict[str, Session] = {}
        self._idle = idle_minutes * 60
        self.clock = clock
        self._lock = threading.RLock()  # sync routes run in a threadpool, and a sweep thread shares this dict
        self.on_end: Callable[[Session], None] = lambda s: None  # called once as a Session ends, however it ends

    def create(self) -> Session:
        s = Session(id=str(uuid.uuid4()), last_seen=self.clock())
        with self._lock:
            self._items[s.id] = s
        return s

    def get(self, session_id: str) -> Session | None:
        """Return the live session and refresh its idle timer; sweep expired ones (E02-REQ-12)."""
        with self._lock:
            self.sweep()
            s = self._items.get(session_id)
            if s:
                s.last_seen = self.clock()
            return s

    def sweep(self) -> None:
        """Delete every idle Session now, so data does not wait for the next request (INV-8)."""
        with self._lock:
            now = self.clock()
            for sid in [k for k, v in self._items.items() if now - v.last_seen > self._idle]:
                self._end(self._items.pop(sid))

    def delete(self, session_id: str) -> bool:
        with self._lock:
            s = self._items.pop(session_id, None)
        if s is not None:
            self._end(s)
        return s is not None

    def _end(self, s: Session) -> None:
        try:
            self.on_end(s)
        except Exception:  # a logging problem must never stop a Session from ending
            pass
