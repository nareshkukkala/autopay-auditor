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

from autopay.detect import detect  # noqa: E402
from autopay.enrich import enrich  # noqa: E402
from autopay.ingest import UnreadableStatement, UnsupportedFormat, parse  # noqa: E402

GOLDEN = ROOT / "golden"
FILES = ("statement.pdf", "statement.csv")
PENDING = {  # metrics that need a detector or Claude; printed as pending until E03 stories land
    "okr5": "run with -m llm and ANTHROPIC_API_KEY", "okr7": "run with -m llm, then two reviewers rate",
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


@dataclass
class Detection:
    """OKR-2 recall, OKR-3 precision, OKR-4 channel accuracy for one folder (E03-REQ-09)."""
    folder: str
    bank: str = ""
    labelled: int = 0
    detected: int = 0
    found: int = 0  # labelled items detected with the right merchant and the full date set
    correct: int = 0  # detected items that match a labelled item the same way
    channel_ok: int = 0  # labelled items detected with the right channel
    flags_ok: int = 0  # labelled items detected with the right code-raised flag types
    graded: bool = False

    @property
    def recall(self) -> float:
        return self.found / self.labelled if self.labelled else 0.0

    @property
    def precision(self) -> float:
        return self.correct / self.detected if self.detected else 0.0

    @property
    def flag(self) -> float:
        return self.flags_ok / self.labelled if self.labelled else 0.0

    @property
    def channel(self) -> float:
        return self.channel_ok / self.labelled if self.labelled else 0.0


# Flag types code raises today; story 3.3 adds `unrecognised`, E04 adds the user-driven ones.
FLAG_TYPES = {"price_increase", "duplicate", "possibly_unused"}


def _flags(flags) -> set:
    return {(f["type"] if isinstance(f, dict) else f.type) for f in flags} & FLAG_TYPES


def grade_detection(folder: Path, parser: Callable[[bytes], list] = parse, detector: Callable = detect) -> Detection:
    labels = json.loads((folder / "labels.json").read_text())
    want = {r["merchant"]: r for r in labels["recurring"]}
    out = Detection(folder.name, bank=labels["bank"])
    for name in FILES:
        path = folder / name
        if not path.exists():
            continue
        try:
            items = detector(parser(path.read_bytes()))
        except (UnsupportedFormat, UnreadableStatement):
            continue  # OKR-1 and the gate report unreadable files
        got = {i.merchant: i for i in items}
        same = {m for m, i in got.items() if m in want and [a.date.isoformat() for a in i.amounts] == want[m]["dates"] and i.frequency == want[m]["frequency"]}
        out.graded = True
        out.labelled += len(want)
        out.detected += len(items)
        out.found += len(same)
        out.correct += len(same)
        out.channel_ok += sum(1 for m in same if got[m].channel == want[m]["channel"])
        out.flags_ok += sum(1 for m in same if _flags(got[m].flags) == _flags(want[m]["flags"]))
    return out


def grade_detection_all(golden: Path = GOLDEN, parser: Callable[[bytes], list] = parse, detector: Callable = detect) -> list[Detection]:
    return [grade_detection(f, parser, detector) for f in sorted(golden.iterdir()) if (f / "labels.json").exists()]


def overall_detection(ds: list[Detection]) -> Detection:
    g = [d for d in ds if d.graded]
    return Detection("overall", "", *(sum(getattr(d, k) for d in g) for k in ("labelled", "detected", "found", "correct", "channel_ok", "flags_ok")), bool(g))


METRICS = (("okr2", "recall", "OKR-2 recurring recall"), ("okr3", "precision", "OKR-3 recurring precision"), ("okr4", "channel", "OKR-4 channel accuracy"), ("okr6", "flag", "OKR-6 flag accuracy"))


def detection_gate(ds: list[Detection], thresholds: dict) -> list[str]:
    """Fail below Passable for OKR-2, 3, 4 and 6 (INV-11, AD-10)."""
    fails = []
    for d in [*ds, overall_detection(ds)]:
        for key, attr, label in METRICS:
            if d.graded and getattr(d, attr) < thresholds[key]["passable"]:
                fails.append(f"{label} below Passable for {d.folder}: {getattr(d, attr):.2%} < {thresholds[key]['passable']:.0%}")
    return fails


def overall(scores: list[Score]) -> Score:
    graded = [s for s in scores if s.graded]
    return Score("overall", sum(s.correct for s in graded), sum(s.total for s in graded), bool(graded))


def gate(scores: list[Score], thresholds: dict, detections: list["Detection"] | None = None) -> list[str]:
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
    return fails + (detection_gate(detections, thresholds) if detections else [])


def band(value: float, bands: dict) -> str:
    return "fail" if value < bands["passable"] else "warn" if value < bands["good"] else "ok"


@dataclass
class Naming:
    """OKR-5 merchant naming and the `unrecognised` part of OKR-6, from a Claude run (llm marker)."""
    folder: str
    named: int = 0
    items: int = 0
    unrecognised_ok: int = 0
    unrecognised: int = 0
    flag_ok: int = 0
    flag_total: int = 0
    explanations: list[str] | None = None

    @property
    def naming(self) -> float:
        return self.named / self.items if self.items else 0.0


def grade_naming(folder: Path, client, parser: Callable[[bytes], list] = parse) -> Naming:
    """Enrich the labelled items of one folder. Proxy for OKR-5: the labels hold no readable name, so a name counts when it
    contains the label merchant's first word; a label flagged `unrecognised` counts when the item comes back low confidence."""
    labels = json.loads((folder / "labels.json").read_text())
    want = {r["merchant"]: r for r in labels["recurring"]}
    raw = [i for i in detect(parser((folder / "statement.pdf").read_bytes())) if i.merchant in want]
    out = Naming(folder.name, explanations=[])
    for before, after in zip(raw, enrich(raw, client, (labels["account_holder"],))):
        flagged = any(f["type"] == "unrecognised" for f in want[before.merchant]["flags"])
        out.unrecognised += flagged
        out.flag_total += 1
        out.flag_ok += after.is_this_yours == flagged  # OKR-6: asked exactly when the label says so
        if flagged:
            out.unrecognised_ok += after.is_this_yours
        else:  # OKR-5 counts named items only, so the cryptic one cannot inflate it
            out.items += 1
            out.named += before.merchant.split()[0].lower() in after.merchant.lower() and not after.is_this_yours
        out.explanations.append(f"- {after.merchant} ({after.merchant_confidence}): {after.explanation}")
    return out


def write_explanations(results: list[Naming], path: Path) -> Path:
    """OKR-7: two reviewers rate these 1-5; the harness only collects them (E03-REQ-21)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(f"## {n.folder}\n" + "\n".join(n.explanations or []) + "\n" for n in results))
    return path


def table(scores: list[Score], thresholds: dict, detections: list[Detection] | None = None) -> list[str]:
    lines = ["OKR-1 parsing accuracy (date and amount)", f"{'folder':<10}{'correct':>14}{'accuracy':>10}  band"]
    for s in [*scores, overall(scores)]:
        if not s.graded:
            lines.append(f"{s.folder:<10}{'pending (no parser)':>24}")
            continue
        lines.append(f"{s.folder + (' (graded folders)' if s.folder == 'overall' else ''):<10}{f'{s.correct}/{s.total}':>14}{s.accuracy:>10.2%}  {band(s.accuracy, thresholds['okr1'])}")
    for key, attr, label in METRICS:
        if detections is None:
            lines.append(f"{key.upper().replace('OKR', 'OKR-')}: pending (detector)")
            continue
        lines += ["", f"{label}", f"{'folder':<10}{'score':>10}  band"]
        for d in [*detections, overall_detection(detections)]:
            lines.append(f"{d.folder:<10}{getattr(d, attr):>10.2%}  {band(getattr(d, attr), thresholds[key])}" if d.graded else f"{d.folder:<10}{'pending':>10}")
    lines += [f"{k.upper().replace('OKR', 'OKR-')}: pending ({why})" for k, why in PENDING.items()]
    return lines
