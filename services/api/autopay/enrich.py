"""Claude enrich step (AD-5, AD-7): masked narrations in; name, category, explanation, confidence out.

Nothing here logs prompts or replies. Any failure falls back to the raw narration with low confidence (INV-10),
so the report never blocks on the Claude API.
"""
import json
import os
import re
import subprocess
import tempfile
from typing import Literal, Protocol

from pydantic import BaseModel, ValidationError

from autopay.mask import Masked, mask
from autopay.models import RecurringItem

BATCH = 25
MAX_CALLS = 5
TIMEOUT = 20
RETRIES = 1
PERIOD_TEXT = {"weekly": "every week", "monthly": "every month", "quarterly": "every three months", "yearly": "every year"}
PROMPT = (
    "Each item is a masked bank-statement narration of a recurring debit. Placeholders like <NUM>, <UPI> and <NAME> hide private values. "
    "Reply with JSON only: an array with one object per item, {\"id\": int, \"merchant\": readable merchant name, \"category\": one lowercase word, "
    "\"explanation\": one plain sentence for a non-expert, \"merchant_confidence\": \"high\" | \"medium\" | \"low\"}. "
    "Never write amounts, dates, numbers or currency in any field. Use low confidence when the narration does not name the merchant.\n"
)


class Client(Protocol):
    def complete(self, prompt: str, timeout: float) -> str: ...


class AnthropicClient:
    """Real client. The model comes from ANTHROPIC_MODEL (spine: default claude-haiku-5-5)."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        import anthropic
        self._c = anthropic.Anthropic(api_key=api_key or os.environ["ANTHROPIC_API_KEY"], max_retries=0)
        self._model = model or os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")

    def complete(self, prompt: str, timeout: float) -> str:
        r = self._c.messages.create(model=self._model, max_tokens=4096, timeout=timeout, messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in r.content if b.type == "text")


class ClaudeCliClient:
    """Uses the user's claude.ai subscription through the Claude Code CLI (`claude -p`), for local runs and the eval.

    Not for a deployed app: a subscription belongs to one person, so a service for other users needs an API key.
    Log in first with `claude auth login`. The call loads no settings, tools, skills, MCP servers or project files,
    and gets only the masked prompt on stdin."""

    def __init__(self, model: str | None = None):
        self._model = model or os.environ.get("CLAUDE_CLI_MODEL", "haiku")

    def complete(self, prompt: str, timeout: float) -> str:
        r = subprocess.run(
            ["claude", "-p", "--tools", "", "--no-session-persistence", "--setting-sources", "", "--disable-slash-commands",
             "--strict-mcp-config", "--model", self._model, "--output-format", "text"],
            input=prompt, capture_output=True, text=True, cwd=tempfile.gettempdir(),
            timeout=max(timeout, 90),  # shortcut: the CLI starts slowly, so it gets a longer limit than the API; revisit if it is ever served
        )
        if r.returncode != 0 or not r.stdout.strip():
            raise RuntimeError("claude CLI failed")  # no output is logged: it could echo the prompt
        return r.stdout


class Entry(BaseModel):
    id: int
    merchant: str
    category: str
    explanation: str
    merchant_confidence: Literal["high", "medium", "low"]


# A digit or currency marker in prose is an amount or date (INV-4). Names and categories may hold digits ("XYZPAY 0042") but not dated or priced text.
_PROSE_BAD = re.compile(r"\d|₹|\brs\b|\brupee|\binr\b", re.IGNORECASE)
_NAME_BAD = re.compile(r"(₹|\brs\.?|\binr)\s*\d|\d{1,4}[-/]\d{1,2}[-/]\d{1,4}|\d\s*(rs|rupee)", re.IGNORECASE)
_WORDS = re.compile(r"\b(hundred|thousand|lakh|crore|january|february|march|april|june|july|august|september|october|november|december)\b", re.IGNORECASE)


def _bad_name(text: str, known: str) -> bool:
    """A name may hold digits only if the code already saw them in the narration ("XYZPAY 0042"); a dated or priced name is out."""
    return bool(_NAME_BAD.search(text) or _WORDS.search(text) or any(d not in known for d in re.findall(r"\d+", text)))


def template(item: RecurringItem, name: str) -> str:
    """Explanation built from code values only (AD-7)."""
    return f"{name} is charged {PERIOD_TEXT[item.frequency]}. It costs Rs {item.yearly_cost:.2f} a year."


def _request(batch: list[tuple[int, Masked, RecurringItem]]) -> str:
    for _, narration, _ in batch:
        if not isinstance(narration, Masked):  # AD-6: refuse anything the masker did not produce
            raise TypeError("enrich accepts only masked narrations")
    rows = [{"id": i, "narration": str(n), "channel": it.channel, "frequency": it.frequency} for i, n, it in batch]
    return PROMPT + json.dumps(rows)


def _ask(client: Client, batch, budget: list[int]) -> dict[int, Entry] | None:
    prompt = _request(batch)  # outside the try: an unmasked narration is a bug and must raise, not retry
    for _ in range(1 + RETRIES):
        if budget[0] <= 0:
            return None
        budget[0] -= 1
        try:
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", client.complete(prompt, TIMEOUT).strip())  # tolerate a fenced reply
            entries = [Entry.model_validate(e) for e in json.loads(raw)]
            return {e.id: e for e in entries}
        except (ValidationError, ValueError, TypeError, KeyError):
            continue  # invalid reply: retry once
        except Exception:  # timeout or API error
            continue
    return None


def apply(item: RecurringItem, entry: Entry | None) -> RecurringItem:
    """Fill name, category, explanation and confidence; strip any number Claude wrote (INV-4)."""
    if entry is None:
        name, category, explanation, conf = item.merchant, None, template(item, item.merchant), "low"
    else:
        name = entry.merchant if entry.merchant.strip() and not _bad_name(entry.merchant, item.merchant) else item.merchant
        category = entry.category if re.fullmatch(r"[A-Za-z][A-Za-z &/-]*", entry.category.strip()) else None
        explanation = template(item, name) if _PROSE_BAD.search(entry.explanation) or _WORDS.search(entry.explanation) else entry.explanation
        conf = entry.merchant_confidence
    flags = list(item.flags)
    if conf == "low":  # INV-10: ask, don't guess
        flags.append({"type": "unrecognised", "detail": "the merchant could not be named with confidence"})
    return item.model_copy(update={"merchant": name, "category": category, "explanation": explanation,
                                   "merchant_confidence": conf, "flags": flags, "is_this_yours": conf == "low", "enriched": entry is not None})


def enrich(items: list[RecurringItem], client: Client | None, names: tuple[str, ...] = (), budget: list[int] | None = None) -> list[RecurringItem]:
    """`budget` is a one-element list counting requests left in the Session; it is shared across calls."""
    budget = budget if budget is not None else [MAX_CALLS]
    out: list[RecurringItem] = []
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        got = None
        if client is not None:
            got = _ask(client, [(i, mask(it.raw_narration, names), it) for i, it in enumerate(chunk)], budget)
        out += [apply(it, got.get(i) if got else None) for i, it in enumerate(chunk)]
    return out
