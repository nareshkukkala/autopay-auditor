"""Parser plugin registry (AD-9). Each plugin pairs detect(bytes) with parse(bytes)."""
from collections.abc import Callable

from autopay.ingest.banks import hdfc
from autopay.models import Transaction

PLUGINS: list[tuple[Callable[[bytes], bool], Callable[[bytes], list[Transaction]]]] = [
    (hdfc.detect_csv, hdfc.parse_csv),
    (hdfc.detect_pdf, hdfc.parse_pdf),
]


class UnsupportedFormat(Exception):
    pass


class UnreadableStatement(Exception):
    """A plugin matched the file but could not read every row."""


def parse(data: bytes) -> list[Transaction]:
    for detect, parse_fn in PLUGINS:
        try:
            matched = detect(data)
        except Exception:  # a plugin that cannot open the bytes does not match
            continue
        if matched:
            try:
                return parse_fn(data)
            except Exception as e:  # fail loudly: never drop rows silently (OKR-1)
                raise UnreadableStatement from e
    raise UnsupportedFormat
