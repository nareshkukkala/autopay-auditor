"""Golden-set grading. Imports the parsers directly, never over HTTP (spine AD-10)."""
import json
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "services" / "api"))

from autopay.ingest import UnreadableStatement, UnsupportedFormat, parse  # noqa: E402

GOLDEN = ROOT / "golden"
FILES = ("statement.pdf", "statement.csv")
PENDING = {  # metrics that need a detector or Claude; printed as pending until E03
    "okr2": "detector", "okr3": "detector", "okr4": "detector",
    "okr5": "detector + llm", "okr6": "detector", "okr7": "detector + llm",
}


def load_thresholds(path: Path = ROOT / "thresholds.toml") -> dict:
    return tomllib.loads(path.read_text())


@dataclass
class Score:
    folder: str
    correct: int = 0
    total: int = 0
    graded: bool = False  # False when no parser reads the folder yet
    bank: str = ""
    unread: int = 0  # files no plugin matched

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0


def _same(txn, label: dict) -> bool:
    """Correct only when date and amount both equal the label (OKR-1)."""
    return (
        txn.date.isoformat() == label["date"]
        and txn.debit == Decimal(label["debit"])
        and txn.credit == Decimal(label["credit"])
    )


def grade_folder(folder: Path, parser: Callable[[bytes], list] = parse) -> Score:
    labels = json.loads((folder / "labels.json").read_text())["transactions"]
    score = Score(folder.name, bank=json.loads((folder / "labels.json").read_text())["bank"])
    for name in FILES:
        path = folder / name
        if not path.exists():
            continue
        try:
            got = parser(path.read_bytes())
        except UnsupportedFormat:
            score.unread += 1  # no plugin matched: pending, or a failure for a required bank
            continue
        except UnreadableStatement:
            got = []  # matched a layout but could not read it: every row counts wrong
        score.graded = True
        score.total += max(len(labels), len(got))  # invented extra rows count wrong
        score.correct += sum(1 for t, l in zip(got, labels) if _same(t, l))
    return score


def grade_all(golden: Path = GOLDEN, parser: Callable[[bytes], list] = parse) -> list[Score]:
    return [grade_folder(f, parser) for f in sorted(golden.iterdir()) if (f / "labels.json").exists()]


def overall(scores: list[Score]) -> Score:
    graded = [s for s in scores if s.graded]
    return Score("overall", sum(s.correct for s in graded), sum(s.total for s in graded), bool(graded))


def gate(scores: list[Score], thresholds: dict) -> list[str]:
    """Release gate (INV-11). Returns failure messages; empty means pass."""
    fails = []
    required = thresholds.get("gate", {}).get("require_parser", [])
    for s in scores:
        if s.bank in required and (not s.graded or s.unread):
            fails.append(f"{s.folder}: parser for required bank {s.bank} no longer reads its statements")
        elif s.graded and band(s.accuracy, thresholds["okr1"]) == "fail":
            fails.append(f"OKR-1 below Passable for {s.folder}: {s.accuracy:.2%} < {thresholds['okr1']['passable']:.0%}")
    o = overall(scores)
    if o.graded and band(o.accuracy, thresholds["okr1"]) == "fail":
        fails.append(f"OKR-1 overall below Passable: {o.accuracy:.2%}")
    return fails


def band(value: float, bands: dict) -> str:
    return "fail" if value < bands["passable"] else "warn" if value < bands["good"] else "ok"


def table(scores: list[Score], thresholds: dict) -> list[str]:
    lines = ["OKR-1 parsing accuracy (date and amount)", f"{'folder':<10}{'correct':>14}{'accuracy':>10}  band"]
    for s in [*scores, overall(scores)]:
        if not s.graded:
            lines.append(f"{s.folder:<10}{'pending (no parser)':>24}")
            continue
        lines.append(f"{s.folder + (' (graded folders)' if s.folder == 'overall' else ''):<10}{f'{s.correct}/{s.total}':>14}{s.accuracy:>10.2%}  {band(s.accuracy, thresholds['okr1'])}")
    lines += [f"{k.upper().replace('OKR', 'OKR-')}: pending ({why})" for k, why in PENDING.items()]
    return lines
