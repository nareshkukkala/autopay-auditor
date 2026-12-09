/** Indian digit grouping on the API's own string; no arithmetic, so no money is computed in the browser (AD-11). */
export function rupees(v: string): string {
  const [whole, frac] = v.split(".");
  const last3 = whole.slice(-3);
  const rest = whole.slice(0, -3);
  const grouped = rest ? `${rest.replace(/\B(?=(\d{2})+(?!\d))/g, ",")},${last3}` : last3;
  return `₹${grouped}${frac ? `.${frac}` : ""}`;
}

export const CHANNEL: Record<string, string> = {
  upi_autopay: "UPI AutoPay",
  card_si: "Card standing instruction",
  nach_ecs: "Bank mandate (NACH/ECS)",
  other: "Other",
};
export const FREQUENCY: Record<string, string> = { weekly: "weekly", monthly: "monthly", quarterly: "quarterly", yearly: "yearly" };

type FlagCopy = { label: string; tone: "warn" | "danger"; suggest: "Cancel" | "Dispute"; line: (detail: string) => string };
/** Chip label, suggested action and plain line per API flag type (EXPERIENCE.md Flag copy). */
export const FLAG: Record<string, FlagCopy> = {
  price_increase: { label: "Price went up", tone: "warn", suggest: "Cancel", line: (d) => `The amount rose. ${d}. Check if you changed plans.` },
  duplicate: { label: "Charged twice", tone: "danger", suggest: "Dispute", line: (d) => `Two debits landed in one cycle. ${d}. One may be a mistake.` },
  possibly_unused: { label: "Maybe unused", tone: "warn", suggest: "Cancel", line: (d) => `${d}. If you do not use this, cancel it.` },
  unrecognised: { label: "We don't recognise this", tone: "warn", suggest: "Dispute", line: () => "We could not name this with confidence." },
  charged_after_cancel: { label: "Charged after you cancelled", tone: "danger", suggest: "Dispute", line: (d) => `${d}.` },
};
