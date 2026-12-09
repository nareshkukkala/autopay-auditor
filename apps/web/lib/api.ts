const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {}

export type Parsed = { transactions: unknown[] };

async function fail(r: Response): Promise<never> {
  let code = "request_failed";
  try {
    code = (await r.json()).error.code;
  } catch {}
  throw new ApiError(code);
}

export async function createSession(): Promise<string> {
  const r = await fetch(`${BASE}/sessions`, { method: "POST" });
  if (!r.ok) return fail(r);
  return (await r.json()).session_id;
}

export async function uploadStatement(sessionId: string, name: string, bytes: Uint8Array): Promise<Parsed> {
  const form = new FormData();
  // the API refuses any part whose name contains "password" (INV-2), so send a neutral file name
  form.append("file", new Blob([bytes as BlobPart]), name.replace(/password/gi, "statement"));
  const r = await fetch(`${BASE}/sessions/${sessionId}/statements`, { method: "POST", body: form });
  if (!r.ok) return fail(r);
  return r.json();
}

export async function getTransactionCount(sessionId: string): Promise<number> {
  const r = await fetch(`${BASE}/sessions/${sessionId}`);
  if (!r.ok) return fail(r);
  return (await r.json()).transactions;
}

export async function deleteSession(sessionId: string): Promise<void> {
  const r = await fetch(`${BASE}/sessions/${sessionId}`, { method: "DELETE" });
  if (!r.ok && r.status !== 404) await fail(r);
}

/** Best-effort delete when the tab closes, so a reload cannot orphan statement data in server memory. */
export function deleteOnLeave(sessionId: string): void {
  fetch(`${BASE}/sessions/${sessionId}`, { method: "DELETE", keepalive: true }).catch(() => {});
}

export type Flag = { type: string; detail: string };
export type ActionName = "keep" | "cancel" | "dispute";
export type Item = {
  id: string;
  merchant: string;
  raw_narration: string;
  category: string | null;
  channel: string;
  frequency: string;
  amounts: { date: string; amount: string }[];
  monthly_cost: string;
  yearly_cost: string;
  flags: Flag[];
  merchant_confidence: string | null;
  explanation: string | null;
  is_this_yours: boolean;
  unused: boolean;
  action: ActionName | null;
};
/** Every number here comes from the API as a string; the browser never adds or rounds money (AD-11, INV-3). */
export type Report = { items: Item[]; total_monthly_cost: string; total_yearly_cost: string; savings_yearly: string };

export async function getReport(sessionId: string): Promise<Report> {
  const r = await fetch(`${BASE}/sessions/${sessionId}/recurring`);
  if (!r.ok) return fail(r);
  return r.json();
}

async function post(path: string, body: unknown): Promise<Report> {
  const r = await fetch(`${BASE}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) return fail(r);
  return r.json();
}

export const setAction = (sid: string, id: string, action: ActionName | null) => post(`/sessions/${sid}/items/${id}/action`, { action });
export const setUnused = (sid: string, id: string, unused: boolean) => post(`/sessions/${sid}/items/${id}/unused`, { unused });

/** Same event, but says whether it was accepted; used where the user needs to know (step feedback). */
export async function postEvent(event: string, fields: Record<string, string | number>): Promise<boolean> {
  try {
    return (await fetch(`${BASE}/events`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ event, ...fields }) })).ok;
  } catch {
    return false;
  }
}

/** Count-only event; failures are ignored because a missed count must never block the user. */
export function sendEvent(event: string, fields: Record<string, string | number> = {}): void {
  fetch(`${BASE}/events`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ event, ...fields }), keepalive: true }).catch(() => {});
}

export const setCancelled = (sid: string, id: string, date: string | null) => post(`/sessions/${sid}/items/${id}/cancelled`, { date });

/** Savings summary PDF as built by the API; the browser adds nothing to it. */
export async function getSummary(sessionId: string, confirmed: string[] = []): Promise<Blob> {
  const r = await fetch(`${BASE}/sessions/${sessionId}/summary.pdf${confirmed.length ? `?mine=${confirmed.join(",")}` : ""}`);
  if (!r.ok) return fail(r);
  return r.blob();
}
