"""Recurring detection: pure code, no Claude (INV-3). Mandate debits group by merchant (E03-REQ-01..08)."""
import hashlib
import re
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

from autopay.models import Amount, RecurringItem, Transaction

# (channel, regex with a `m` group for the merchant) per bank layout, in the golden-set order hdfc, sbi, icici, axis, union.
MANDATE = [
    ("upi_autopay", r"^UPI-AUTOPAY-(?P<m>.+?)-\S+@\S+-\d+$"),
    ("upi_autopay", r"^BY TRANSFER-UPI/DR/\d+/(?P<m>.+?)/MANDATE$"),
    ("upi_autopay", r"^UPI/\d+/AUTOPAY/(?P<m>.+?)/\S+@\S+$"),
    ("upi_autopay", r"^UPI/MANDATE/\d+/(?P<m>.+?)/\S+@\S+$"),
    ("upi_autopay", r"^UPIAR/\d+/DR/(?P<m>.+?)/\S+@\S+$"),
    ("card_si", r"^SI-CARD XX\d+ (?P<m>.+)$"),
    ("card_si", r"^SI DEBIT CARD \d+ (?P<m>.+)$"),
    ("card_si", r"^SI/CC XX\d+/(?P<m>.+)$"),
    ("card_si", r"^CARD SI/\d+/(?P<m>.+)$"),
    ("card_si", r"^SI:\d+:(?P<m>.+)$"),
    ("nach_ecs", r"^ACH D- (?P<m>.+?)-UMRN\d+$"),
    ("nach_ecs", r"^NACH DR UMRN\d+ (?P<m>.+)$"),
    ("nach_ecs", r"^ACH/(?P<m>.+?)/UMRN\d+$"),
    ("nach_ecs", r"^NACH-DR-(?P<m>.+?)-UMRN\d+$"),
    ("nach_ecs", r"^NACH:UMRN\d+:(?P<m>.+)$"),
]
# Other debits (card, UPI to a payee). They never join a mandate item (E03-REQ-04) but may repeat as an "other" item.
PLAIN = [
    r"^POS XX\d+ (?P<m>.+)$", r"^UPI-(?P<m>.+?)-\S+@\S+-\d+-PAYMENT$",
    r"^POS ATM PURCH (?P<m>.+?) XX\d+$", r"^TO TRANSFER-UPI/DR/\d+/(?P<m>.+?)/\S+@\S+$",
    r"^POS/XX\d+/(?P<m>.+)$", r"^UPI/\d+/(?P<m>.+?)/\S+@\S+/PAYMENT$",
    r"^POS/(?P<m>.+?)/XX\d+$", r"^UPI/P2M/\d+/(?P<m>.+?)/\S+@\S+$",
    r"^POS:\d+:(?P<m>.+)$", r"^UPIAB/\d+/DR/(?P<m>.+?)/\S+@\S+$",
]
PERIODS = {"weekly": 7, "monthly": 30, "quarterly": 91, "yearly": 365}
PER_YEAR = {"weekly": 52, "monthly": 12, "quarterly": 4, "yearly": 1}
MIN_OTHER = 3  # shortcut: a repeating non-mandate payee needs 3 debits at a regular interval, tune on real statements
TOL = 0.2  # shortcut: gaps within 20% of the period count as regular


def frequency(dates: list[date]) -> str:
    """Nearest period to the median gap; a single debit is yearly (E03-REQ-02, E03-REQ-05)."""
    if len(dates) < 2:
        return "yearly"
    gaps = sorted((b - a).days for a, b in zip(dates, dates[1:]))
    gaps = [g for g in gaps if g >= 5] or gaps  # same-week repeats are duplicates, not a cycle
    # the typical short gap is the cycle, so one long silence cannot turn a monthly bill into a quarterly one
    gap = median(gaps[: (len(gaps) + 1) // 2]) if len(gaps) >= 2 else gaps[0]
    return min(PERIODS, key=lambda f: abs(gap - PERIODS[f]))


def _regular(dates: list[date]) -> bool:
    if len(dates) < MIN_OTHER:
        return False
    f = PERIODS[frequency(dates)]
    return all(abs((b - a).days - f) <= f * TOL for a, b in zip(dates, dates[1:]))


def _money(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), ROUND_HALF_UP)


def flags_for(freq: str, rows: list[tuple[date, str, Decimal]]) -> list[dict]:
    """Price increase, duplicate, possibly unused: raised by code from the item's own debits (E03-REQ-10..12)."""
    cycle = PERIODS[freq]
    flags, kept = [], []
    for d, _, a in rows:  # rows are date-sorted
        if kept and (d - kept[-1][0]).days < cycle / 2:
            flags.append({"type": "duplicate", "detail": f"two debits on {kept[-1][0]} and {d}"})
        else:
            kept.append((d, a))
    for (d0, _), (d1, _) in zip(kept, kept[1:]):
        if (d1 - d0).days >= 2.5 * cycle:  # two missed cycles; one missed cycle is 59-62 days for monthly
            flags.append({"type": "possibly_unused", "detail": f"no debit between {d0} and {d1}, then a debit on {d1}"})
    # A rise stays a price increase after later cycles repeat the new price (the golden label names November, not the latest cycle).
    # shortcut: needs the two cycles before the rise to match, so varying bills (utilities) never flag; revisit on real data
    for i in range(1, len(kept)):
        prev, cur = kept[i - 1][1], kept[i][1]
        if cur > prev * Decimal("1.05") and (kept[i - 2][1] == prev if i > 1 else len(kept) == 2 or kept[2][1] == cur):
            flags.append({"type": "price_increase", "detail": f"{prev:.2f} to {cur:.2f} on {kept[i][0]}"})
    return flags


def item_id(merchant: str, channel: str) -> str:
    """Stable item id: hash of the extracted merchant (never Claude's name) and channel, the same pair detect() groups by (E04-REQ-17)."""
    key = f"{merchant.strip()}|{channel}"  # exactly detect()'s grouping key, so two items never share an id
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def charged_after(item: RecurringItem, cancelled: date) -> list[dict]:
    """Debits parsed after the date the user says they cancelled (E04-REQ-09). Code writes the dates and amounts (INV-3)."""
    later = [a for a in item.amounts if a.date > cancelled]
    if not later:
        return []
    listed = ", ".join(f"{a.date} for {a.amount:.2f}" for a in later)
    return [{"type": "charged_after_cancel", "detail": f"{len(later)} debit(s) after {cancelled}: {listed}"}]


def _item(merchant: str, channel: str, rows: list[tuple[date, str, Decimal]]) -> RecurringItem:
    rows.sort(key=lambda r: r[0])
    freq = frequency([r[0] for r in rows])
    yearly = _money(rows[-1][2] * PER_YEAR[freq])  # latest amount times debits per year
    return RecurringItem(
        id=item_id(merchant, channel), merchant=merchant, raw_narration=rows[0][1], channel=channel, frequency=freq,
        amounts=[Amount(date=d, amount=a) for d, _, a in rows],
        yearly_cost=yearly, monthly_cost=_money(yearly / 12), flags=flags_for(freq, rows),
    )


def detect(transactions: list[Transaction]) -> list[RecurringItem]:
    mandate: dict[tuple[str, str], list] = defaultdict(list)
    plain: dict[str, list] = defaultdict(list)
    for t in transactions:
        if t.debit <= 0:
            continue
        hit = next(((c, m) for c, rx in MANDATE if (m := re.match(rx, t.description))), None)
        if hit:
            mandate[(hit[1]["m"].strip(), hit[0])].append((t.date, t.description, t.debit))
            continue
        m = next((m for rx in PLAIN if (m := re.match(rx, t.description))), None)
        if m:
            plain[m["m"].strip()].append((t.date, t.description, t.debit))
    items = [_item(name, ch, rows) for (name, ch), rows in mandate.items()]
    taken = {name for name, _ in mandate}
    items += [_item(n, "other", r) for n, r in plain.items() if n not in taken and _regular(sorted(x[0] for x in r))]
    return sorted(items, key=lambda i: (i.amounts[0].date, i.merchant))


def totals(items: list[RecurringItem]) -> dict:
    marked = [i for i in items if i.action in ("cancel", "dispute")]  # E04-REQ-13: the API owns the savings number (AD-11)
    return {
        "savings_yearly": f"{sum((i.yearly_cost for i in marked), Decimal(0)):.2f}",
        "total_monthly_cost": f"{sum((i.monthly_cost for i in items), Decimal(0)):.2f}",
        "total_yearly_cost": f"{sum((i.yearly_cost for i in items), Decimal(0)):.2f}",
    }
