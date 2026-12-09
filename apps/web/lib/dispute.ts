import type { Item } from "./api";
import { guidance } from "./guidance";

const ISO = /\d{4}-\d{2}-\d{2}/g;
const fill = (s: string, v: Record<string, string>) => s.replace(/\{(\w+)\}/g, (m, k) => v[k] ?? m);
const rs = (a: string) => `Rs ${a}`;

/** Draft message text. Dates and amounts are the API's own strings, inserted as given; nothing is added or rounded (INV-3). */
export function draft(item: Item, bank: string, flags: string[]): string {
  const g = guidance.dispute;
  const flag = ["charged_after_cancel", "duplicate", "price_increase", "unrecognised"].find((t) => flags.includes(t));
  const detail = item.flags.find((f) => f.type === flag)?.detail ?? "";
  const dates = (detail.match(ISO) ?? []).slice(flag === "charged_after_cancel" ? 1 : 0);
  let picked = item.amounts.filter((a) => dates.includes(a.date));
  if (flag === "price_increase" && picked.length) {
    const at = item.amounts.indexOf(picked[0]);
    if (at > 0) picked = [item.amounts[at - 1], ...picked]; // the old amount's debit sits beside the new one
  }
  const rows = picked.length ? picked : item.amounts.slice(-3);
  const money = flag === "price_increase" ? /([\d.]+) to ([\d.]+)/.exec(detail) : null;
  const paragraph = fill(g.paragraphs[flag ?? "default"] ?? g.paragraphs.default, {
    date: detail.match(ISO)?.[0] ?? "[date]",
    old: money?.[1] ?? "[old amount]",
    new: money?.[2] ?? "[new amount]",
  });
  return fill(g.template, {
    bank: bank || "[your bank]",
    count: String(rows.length),
    amount: rows[rows.length - 1]?.amount ?? "",
    merchant: item.merchant,
    raw_narration: item.raw_narration,
    debits: rows.map((a) => `${a.date} · ${rs(a.amount)}`).join("\n"),
    paragraph,
  });
}
