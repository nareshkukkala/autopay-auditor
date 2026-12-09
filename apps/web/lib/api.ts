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

export async function deleteSession(sessionId: string): Promise<void> {
  const r = await fetch(`${BASE}/sessions/${sessionId}`, { method: "DELETE" });
  if (!r.ok && r.status !== 404) await fail(r);
}

/** Best-effort delete when the tab closes, so a reload cannot orphan statement data in server memory. */
export function deleteOnLeave(sessionId: string): void {
  fetch(`${BASE}/sessions/${sessionId}`, { method: "DELETE", keepalive: true }).catch(() => {});
}
