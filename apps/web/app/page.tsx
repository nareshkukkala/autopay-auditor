"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { FollowUp } from "@/components/FollowUp";
import { ApiError, createSession, deleteSession, getTransactionCount, uploadStatement } from "@/lib/api";
import { useSession } from "./session";
import { decrypt, isEncrypted, WrongPassword } from "@/lib/unlock";

type Row = { id: number; name: string; status: "parsing" | "needs password" | "done" | "error"; detail?: string };
type Pending = { rowId: number; file: File; bytes: Uint8Array; gen: number };

export default function Page() {
  const { sessionId, setSessionId, report } = useSession();
  const [rows, setRows] = useState<Row[]>([]);
  const [pending, setPending] = useState<Pending | null>(null);
  const [passwordError, setPasswordError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const queue = useRef<{ id: number; file: File }[]>([]);
  const nextId = useRef(1);
  const gen = useRef(0); // bumped on delete so an old upload loop cannot touch a new session
  const total = useRef(0); // the API returns the session's running total; the per-file count is the difference

  const setRow = (id: number, row: Partial<Row>) => setRows((rs) => rs.map((r) => (r.id === id ? { ...r, ...row } : r)));

  useEffect(() => {
    // Coming back for another statement: start the per-file count from what the Session already holds.
    if (sessionId && total.current === 0) getTransactionCount(sessionId).then((n) => { total.current = n; }).catch(() => {});
  }, [sessionId]);

  async function accept() {
    setMessage("");
    try {
      total.current = 0;
      setSessionId(await createSession());
    } catch (e) {
      setMessage((e as Error).message === "consent_not_recorded" ? "We could not record your consent, so nothing was started. Please try again later." : `Could not start: ${(e as Error).message}`);
    }
  }

  function expired() {
    setSessionId(null);
    setPending(null);
    queue.current = [];
    setMessage("Your session ended. Please agree again to continue.");
  }

  async function send(id: string, rowId: number, name: string, bytes: Uint8Array, g: number) {
    try {
      const res = await uploadStatement(id, name, bytes);
      if (g !== gen.current) return;
      const count = res.transactions.length - total.current;
      total.current = res.transactions.length;
      setRow(rowId, { status: "done", detail: `${count} transactions` });
    } catch (e) {
      if (g !== gen.current) return;
      if (e instanceof ApiError && e.message === "consent_required") return expired();
      setRow(rowId, { status: "error", detail: (e as Error).message });
    }
  }

  async function next(id: string, g: number) {
    try {
      while (queue.current.length && g === gen.current) {
        const { id: rowId, file } = queue.current.shift()!;
        let bytes: Uint8Array;
        try {
          bytes = new Uint8Array(await file.arrayBuffer());
        } catch {
          setRow(rowId, { status: "error", detail: "could not read this file" });
          continue;
        }
        if (file.name.toLowerCase().endsWith(".pdf") && isEncrypted(bytes)) {
          try {
            bytes = await decrypt(bytes, ""); // owner-password-only files open with no password
          } catch {
            setRow(rowId, { status: "needs password" });
            setPending({ rowId, file, bytes, gen: g });
            return; // wait for the password; the queue resumes from unlock() or skip()
          }
        }
        await send(id, rowId, file.name, bytes, g);
      }
    } finally {
      if (!pendingRef.current) setBusy(false);
    }
  }
  const pendingRef = useRef<Pending | null>(null);
  pendingRef.current = pending;

  async function onFiles(e: React.ChangeEvent<HTMLInputElement>) {
    const files = e.target.files;
    if (!files?.length || !sessionId) return;
    const all = Array.from(files).map((file) => ({ id: nextId.current++, file }));
    e.target.value = ""; // allow picking the same file again
    let room = 12 - rows.filter((r) => r.status !== "error").length; // the API holds at most 12 files and 10 MB each; say so before sending
    const refused = new Map<number, string>();
    const added = all.filter(({ id, file }) => {
      if (file.size > 10 * 1024 * 1024) refused.set(id, "over 10 MB");
      else if (room-- <= 0) refused.set(id, "a session holds at most 12 files");
      return !refused.has(id);
    });
    queue.current = added;
    setRows((rs) => [...rs, ...all.map(({ id, file }): Row => (refused.has(id) ? { id, name: file.name, status: "error", detail: refused.get(id) } : { id, name: file.name, status: "parsing" }))]);
    if (!added.length) return;
    setBusy(true);
    await next(sessionId, gen.current);
  }

  async function unlock(form: FormData) {
    if (!pending || !sessionId) return;
    const password = String(form.get("statement-secret") ?? "");
    let plain: Uint8Array;
    try {
      plain = await decrypt(pending.bytes, password);
    } catch (e) {
      setPasswordError(e instanceof WrongPassword ? "That password did not open the PDF. Try again." : "Could not unlock this PDF.");
      return;
    }
    if (pending.gen !== gen.current) return;
    const { rowId, file, gen: g } = pending;
    setPending(null);
    pendingRef.current = null;
    setPasswordError("");
    setRow(rowId, { status: "parsing" });
    await send(sessionId, rowId, file.name, plain, g);
    await next(sessionId, g);
  }

  async function skip() {
    if (!pending || !sessionId) return;
    const { rowId, gen: g } = pending;
    setRow(rowId, { status: "error", detail: "skipped" });
    setPending(null);
    pendingRef.current = null;
    setPasswordError("");
    await next(sessionId, g);
  }

  async function wipe() {
    if (!sessionId) return;
    try {
      await deleteSession(sessionId);
    } catch (e) {
      setMessage(`Could not delete: ${(e as Error).message}. Try again.`);
      return;
    }
    gen.current++;
    setSessionId(null);
    setRows([]);
    setPending(null);
    setPasswordError("");
    queue.current = [];
    total.current = 0;
    setBusy(false);
    setMessage("Your data has been deleted.");
  }

  return (
    <main>
      <h1>AutoPay Auditor</h1>
      <FollowUp />
      {!sessionId ? (
        <section aria-label="Consent">
          <h2>Before you upload</h2>
          <p>
            Purpose: we read your bank statement to find recurring payments. Your statement is held in memory only and
            deleted when you choose, when you close this page, or after 30 minutes idle. Retention: 30 days for the
            consent record only. Your PDF password never leaves this device.
          </p>
          <button onClick={accept}>I agree</button>
          <p role="status" aria-live="polite">{message}</p>
        </section>
      ) : (
        <>
          <section aria-label="Upload">
            <label htmlFor="files">Choose statements (PDF or CSV)</label>
            <input id="files" type="file" multiple accept=".pdf,.csv" disabled={busy} onChange={onFiles} />
            {pending && <p>Enter the password below to continue.</p>}
          </section>
          {pending && (
            <section aria-label="Unlock">
              <form action={unlock} autoComplete="off">
                <label htmlFor="pw">Password for {pending.file.name}</label>
                <input id="pw" name="statement-secret" type="password" required autoFocus />
                {passwordError && <p className="error" role="alert">{passwordError}</p>}
                <button type="submit">Unlock</button>{" "}
                <button type="button" className="secondary" onClick={skip}>Skip this file</button>
              </form>
            </section>
          )}
          <section aria-label="Files">
            <ul aria-live="polite">
              {rows.map((r) => (
                <li key={r.id}>
                  {r.name}: {r.status === "parsing" ? "parsing…" : r.status === "needs password" ? "needs password" : r.detail}
                </li>
              ))}
            </ul>
          </section>
          {(rows.some((r) => r.status === "done") || report) && !busy && !pending && (
            <p><Link className="button" href="/report">See your report</Link></p>
          )}
          <button className="secondary" onClick={wipe}>Delete my data</button>
          <p role="status" aria-live="polite">{message}</p>
        </>
      )}
    </main>
  );
}
