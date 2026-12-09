"""One-page savings summary PDF (E05). Every amount comes from the API's own Decimal costs; the rest line adds them here, in the service, never in the browser (AD-11)."""
import io
from datetime import date
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MAX_ROWS = 12  # keeps the summary on one page (E05-REQ-05)
CHANNEL = {"upi_autopay": "UPI AutoPay", "card_si": "Card standing instruction", "nach_ecs": "Bank mandate", "other": "Other"}
ACTION = {"cancel": "Cancel", "dispute": "Dispute (bank decides)"}


def rupees(v: str | Decimal) -> str:
    """Indian digit grouping of a decimal string; formatting only."""
    whole, _, frac = str(v).partition(".")
    head, last3 = whole[:-3], whole[-3:]
    head = _group(head)
    return f"Rs {head + ',' if head else ''}{last3}.{frac or '00'}"


def _group(head: str) -> str:
    parts = []
    while head:
        parts.append(head[-2:])
        head = head[:-2]
    return ",".join(reversed(parts))


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]  # not strftime: it follows the server locale


def name(item: dict, confirmed: frozenset[str] = frozenset()) -> str:
    """confirmed: ids the user answered Yes to on the report, which clears is_this_yours but never low confidence (same as lib/report.ts)."""
    unsure = item.get("merchant_confidence") == "low" or (item.get("is_this_yours") and item.get("id") not in confirmed)
    return f"Possibly {item['merchant']}" if unsure else item["merchant"]  # same rule as the report; never the raw narration


def summary_pdf(items: list[dict], savings_yearly: str, generated: date, confirmed: frozenset[str] = frozenset()) -> bytes:
    """items: report items already holding Cancel or Dispute, as the API returns them."""
    ranked = sorted(items, key=lambda i: Decimal(i["yearly_cost"]), reverse=True)
    shown, rest = ranked[:MAX_ROWS], ranked[MAX_ROWS:]
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["BodyText"], fontSize=9, leading=11)
    right = ParagraphStyle("right", parent=cell, alignment=2)
    p = lambda text, st=cell: Paragraph(text.replace("&", "&amp;").replace("<", "&lt;"), st)  # every cell wraps, none spills over a neighbour
    rows = [[p("Payment"), p("How it is paid"), p("Action"), p("Monthly", right), p("Yearly", right)]]
    rows += [[p(name(i, confirmed)[:48]), p(CHANNEL.get(i["channel"], "Other")), p(ACTION[i["action"]]), p(rupees(i["monthly_cost"]), right), p(rupees(i["yearly_cost"]), right)] for i in shown]
    if rest:
        total = sum((Decimal(i["yearly_cost"]) for i in rest), Decimal(0))
        rows.append([p(f"and {len(rest)} more, yearly"), p(""), p(""), p(""), p(rupees(f"{total:.2f}"), right)])
    table = Table(rows, colWidths=[50 * mm, 34 * mm, 32 * mm, 32 * mm, 32 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf1ff")), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ALIGN", (3, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    out = io.BytesIO()
    SimpleDocTemplate(out, pagesize=A4, title="Savings summary", leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm).build([
        Paragraph("Savings summary", styles["Title"]),
        Paragraph(f"Prepared on {generated.day:02d} {MONTHS[generated.month - 1]} {generated.year}", styles["Normal"]),
        Spacer(1, 6 * mm),
        Paragraph(f"The items you marked add up to about <b>{rupees(savings_yearly)}</b> a year.", styles["Heading2"]),
        table,
        Spacer(1, 6 * mm),
        Paragraph("This is an estimate from the statements you uploaded. It is not financial advice. "
                  "For items marked Dispute, the bank decides the result.", styles["Italic"]),
    ])
    return out.getvalue()
