"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { ApiError, deleteOnLeave, getReport, type Report } from "@/lib/api";

export type Answer = "yes" | "no" | "not_sure";
type Ctx = {
  sessionId: string | null;
  setSessionId: (id: string | null) => void;
  report: Report | null;
  /** Report from a user action. It always wins over a slower background fetch. */
  setReport: (r: Report | null) => void;
  /** Report from a background fetch started when `rev` was `startedAt`; ignored once an action has landed since. */
  applyFetched: (r: Report, startedAt: number) => void;
  rev: { current: number };
  /** True the first time per Session, so report_viewed counts one view (OKR-9). */
  firstView: () => boolean;
  answers: Record<string, Answer>;
  answer: (itemId: string, a: Answer) => void;
  lastOpened: string | null;
  setLastOpened: (id: string | null) => void;
  /** Ends the screen's session on session_not_found or consent_required (E04-REQ-12). Returns true when it did. */
  endIfGone: (e: unknown) => boolean;
};

const SessionContext = createContext<Ctx | null>(null);

export function useSession(): Ctx {
  const c = useContext(SessionContext);
  if (!c) throw new Error("SessionProvider missing");
  return c;
}

/** Holds the live Session, the report and the Is this yours answers in memory only; a reload loses all of it (INV-8). */
export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [sessionId, setSession] = useState<string | null>(null);
  const [report, setReportRaw] = useState<Report | null>(null);
  const rev = useRef(0);
  const viewed = useRef(false);
  const setReport = useCallback((r: Report | null) => { rev.current++; setReportRaw(r); }, []);
  const applyFetched = useCallback((r: Report, startedAt: number) => { if (rev.current === startedAt) setReportRaw(r); }, []);
  const firstView = useCallback(() => (viewed.current ? false : (viewed.current = true)), []);
  const [answers, setAnswers] = useState<Record<string, Answer>>({});
  const [lastOpened, setLastOpened] = useState<string | null>(null);
  const live = useRef<string | null>(null);
  live.current = sessionId;

  useEffect(() => {
    const leave = () => live.current && deleteOnLeave(live.current);
    window.addEventListener("pagehide", leave);
    return () => window.removeEventListener("pagehide", leave);
  }, []);

  const setSessionId = useCallback((id: string | null) => {
    setSession(id);
    viewed.current = false;
    setReport(null);
    setAnswers({});
    setLastOpened(null);
  }, [setReport]);
  const endIfGone = useCallback(
    (e: unknown) => {
      if (e instanceof ApiError && (e.message === "session_not_found" || e.message === "consent_required")) {
        setSessionId(null);
        return true;
      }
      return false;
    },
    [setSessionId],
  );
  const answer = useCallback((id: string, a: Answer) => setAnswers((m) => ({ ...m, [id]: a })), []);

  return (
    <SessionContext.Provider value={{ sessionId, setSessionId, report, setReport, applyFetched, rev, firstView, answers, answer, lastOpened, setLastOpened, endIfGone }}>
      {children}
    </SessionContext.Provider>
  );
}

export type LoadState = "loading" | "slow" | "error" | "ready";

/** Loads the report once the Session exists. `fresh` refetches even when a cached report is shown. */
export function useReport(fresh: boolean) {
  const { sessionId, report, applyFetched, rev, endIfGone } = useSession();
  const [state, setState] = useState<LoadState>(report ? "ready" : "loading");
  const [attempt, setAttempt] = useState(0);
  const had = useRef(report !== null);

  useEffect(() => {
    if (!sessionId || (had.current && !fresh && attempt === 0)) return;
    let live = true;
    const startedAt = rev.current;
    if (!had.current) setState("loading");
    const slow = setTimeout(() => live && !had.current && setState("slow"), 30_000);
    getReport(sessionId)
      .then((r) => {
        if (!live) return;
        had.current = true;
        applyFetched(r, startedAt); // a newer action result is never overwritten by this older fetch
        setState("ready");
      })
      .catch((e) => {
        if (live && !endIfGone(e)) setState("error");
      })
      .finally(() => clearTimeout(slow));
    return () => {
      live = false;
      clearTimeout(slow);
    };
  }, [sessionId, fresh, attempt, applyFetched, rev, endIfGone]);

  return { report, state, retry: () => setAttempt((n) => n + 1) };
}
