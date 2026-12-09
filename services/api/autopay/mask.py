"""Deterministic masker (AD-6, INV-5, INV-6). Enrich accepts only what this module produced."""
import re


class Masked(str):
    """A narration that went through mask(). Enrich refuses any other string."""


def mask(text: str, names: tuple[str, ...] = ()) -> Masked:
    # Handles first, they can hold digits. Lowercase pass keeps hyphenated handles whole without eating an uppercase merchant word;
    # the second pass catches any handle written in capitals.
    out = re.sub(r"[a-z0-9._-]+@[a-z0-9.]+", "<UPI>", text)
    out = re.sub(r"[\w.]+@[A-Za-z0-9.]+", "<UPI>", out)
    words = {w for n in names for w in [n, *n.split()] if len(w) >= 3}  # the full name and each word of it, so "VERMANI ASHA" is masked too
    for w in sorted(words, key=len, reverse=True):
        out = re.sub(re.escape(w), "<NAME>", out, flags=re.IGNORECASE)
    return Masked(re.sub(r"\d{4,}", "<NUM>", out))
