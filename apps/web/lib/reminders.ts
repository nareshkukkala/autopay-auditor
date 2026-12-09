/** On-device 7-day reminder (E04-REQ-07, 16). Only item key, merchant name, channel and dates are kept; never amounts or narrations (INV-8). */
export type Reminder = { key: string; merchant: string; channel: string; marked: string; cancelled?: string; snoozed?: string };

const KEY = "autopay.reminders";

export const today = (d = new Date()) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

/** Whole days from one ISO date to another; dates only, no money. */
export const daysBetween = (from: string, to: string) => Math.trunc((Date.parse(to) - Date.parse(from)) / 86_400_000);
export const addDays = (iso: string, n: number) => {
  const [y, m, d] = iso.split("-").map(Number);
  return today(new Date(y, m - 1, d + n)); // local calendar days, so zone and DST never shift it
};
/** DD MMM YYYY for people; the stored value stays ISO. */
export const nice = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });

export function storageOk(): boolean {
  try {
    localStorage.setItem("autopay.probe", "1");
    localStorage.removeItem("autopay.probe");
    return true;
  } catch {
    return false;
  }
}

export function load(): Reminder[] {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}

function save(list: Reminder[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    /* blocked or full: the cancel flow goes on without a reminder */
  }
}

/** Per item: Cancel starts a reminder unless the user switched this item's off. */
const OPT_OUT = "autopay.reminders.off";
const optedOut = (): string[] => { try { const v = JSON.parse(localStorage.getItem(OPT_OUT) ?? "[]"); return Array.isArray(v) ? v : []; } catch { return []; } };
export const remindersOn = (key: string) => storageOk() && !optedOut().includes(key);
export function setRemindersOn(key: string, on: boolean) {
  try { localStorage.setItem(OPT_OUT, JSON.stringify(on ? optedOut().filter((k) => k !== key) : [...new Set([...optedOut(), key])])); } catch { /* ignore */ }
}

export function put(r: Reminder) {
  save([...load().filter((x) => x.key !== r.key), r]);
}
export function patch(key: string, change: Partial<Reminder>) {
  save(load().map((x) => (x.key === key ? { ...x, ...change } : x)));
}
export function remove(key: string) {
  save(load().filter((x) => x.key !== key));
}
export function clearAll() {
  save([]);
  try { localStorage.removeItem(OPT_OUT); } catch { /* ignore */ }
}
export const find = (key: string) => load().find((x) => x.key === key);

/** Due when 7 or more days have passed since the cancellation date (else the marked date) and any snooze is over. */
export function due(list: Reminder[], now = today()): Reminder[] {
  return list.filter((r) => daysBetween(r.cancelled ?? r.marked, now) >= 7 && (!r.snoozed || r.snoozed <= now));
}
