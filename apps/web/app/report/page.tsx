"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, deleteSession, getSummary, sendEvent } from "@/lib/api";
import { CHANNEL, FREQUENCY, rupees } from "@/lib/format";
import { useOnline } from "@/lib/useOnline";
import { sorted, suggestion, view, type View } from "@/lib/report";
import { ActionControl } from "@/components/ActionControl";
import { AnythingMissing } from "@/components/AnythingMissing";
import { FlagChips } from "@/components/Chips";
import { Ended } from "@/components/Ended";
import { FollowUp } from "@/components/FollowUp";
import { IsThisYours } from "@/components/IsThisYours";
import { useReport, useSession } from "../session";

const FILTERS = ["All", "Needs a look", "Decided"] as const;
let kept: { id: string | null; filter: (typeof FILTERS)[number] } = { id: null, filter: "All" };

export default function ReportPage() {
  const { sessionId, setSessionId, answers, lastOpened, setLastOpened, firstView, endIfGone } = useSession();
  const { report, state, retry } = useReport(true);
  const [filter, setFilterNow] = useState<(typeof FILTERS)[number]>(kept.id === sessionId ? kept.filter : "All"); // survives Item detail and back
  const setFilter = (f: (typeof FILTERS)[number]) => { kept = { id: sessionId, filter: f }; setFilterNow(f); };
  const [leaving, setLeaving] = useState(false);
  const [wipeError, setWipeError] = useState("");
  const [summaryError, setSummaryError] = useState("");
  const [saving, setSaving] = useState(false);
  const [reveal, setReveal] = useState<string | null>(null);
  const online = useOnline();
  const router = useRouter();

  useEffect(() => {
    if (report && state === "ready" && firstView()) sendEvent("report_viewed"); // once per Session, after the load finishes
  }, [report, state, firstView]);
  useEffect(() => {
    if (!reveal) return;
    const el = document.getElementById(`card-${reveal}`); // the card exists once the filter has switched to All
    if (el) {
      el.scrollIntoView({ block: "center" });
      el.focus();
      setReveal(null);
    }
  }, [reveal, filter]);
  useEffect(() => {
    if (report && lastOpened) {
      const el = document.getElementById(`card-${lastOpened}`); // Back returns to the card just left
      el?.scrollIntoView({ block: "center" });
      el?.focus({ preventScroll: true });
      setLastOpened(null);
    }
  }, [report, lastOpened, setLastOpened]);

  if (leaving) return null;
  if (!sessionId) return <Ended />;

  async function download() {
    if (!sessionId || saving) return;
    setSummaryError("");
    setSaving(true);
    try {
      const url = URL.createObjectURL(await getSummary(sessionId, Object.keys(answers).filter((id) => answers[id] === "yes")));
      const a = document.createElement("a");
      a.href = url;
      a.download = "savings-summary.pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10_000); // some phones finish the download after click returns
    } catch (e) {
      if (!endIfGone(e)) setSummaryError(e instanceof ApiError && e.message === "nothing_marked" ? "Mark an item Cancel or Dispute first." : "Could not download. Try again.");
    } finally {
      setSaving(false);
    }
  }

  async function wipe() {
    if (!sessionId) return;
    setWipeError("");
    try {
      await deleteSession(sessionId);
    } catch {
      setWipeError("Could not delete. Try again.");
      return;
    }
    setLeaving(true); // no Session ended flash on the way out
    setSessionId(null);
    router.push("/");
  }

  if (!report)
    return (
      <main className="report">
        <h1>Your recurring payments</h1>
        {state === "error" ? (
          <div className="note error" role="alert">
            <p>We could not build your report. Your statements are still safe in this session.</p>
            <button type="button" onClick={retry}>Try again</button>
          </div>
        ) : (
          <>
            <p className="meta" role="status">{state === "slow" ? "Still working. Naming your payments." : "Reading your statements… this can take up to 30 seconds."}</p>
            {[1, 2, 3].map((n) => <div key={n} className="skel" />)}
          </>
        )}
      </main>
    );

  const views = sorted(report.items.map((i) => view(i, answers)));
  const look = views.filter((v) => v.needsLook).length;
  const shown = views.filter((v) => filter === "All" || (filter === "Needs a look" ? v.needsLook : !!v.item.action));
  const marked = report.items.filter((i) => i.action === "cancel" || i.action === "dispute");

  return (
    <main className="report">
      {!online && <div className="note error" role="alert">You are offline. Your choices will not save.</div>}
      <h1>Your recurring payments</h1>
      <FollowUp />
      {report.items.length === 0 ? (
        <>
          <h2>We found no recurring payments.</h2>
          <p>That can mean none exist, or that the statement covers too few months.</p>
          <p><Link className="button" href="/">Upload another statement</Link></p>
        </>
      ) : (
        <>
          <div className="total">{rupees(report.total_yearly_cost)} a year</div>
          <div className="meta">{rupees(report.total_monthly_cost)} a month · {report.items.length} {report.items.length === 1 ? "payment" : "payments"} · {look} need a look</div>
          <div className="fil" role="group" aria-label="Filter">
            {FILTERS.map((f) => (
              <button key={f} type="button" className={`pill${filter === f ? " on" : ""}`} aria-pressed={filter === f} onClick={() => setFilter(f)}>{f}</button>
            ))}
          </div>
          {look > 0 && <p className="meta">{look === 1 ? "1 payment needs" : `${look} payments need`} a look. Start with the top one.</p>}
          {shown.map((v) => <Card key={v.item.id} v={v} onOpen={() => setLastOpened(v.item.id)} />)}
          {shown.length === 0 && <p className="meta">Nothing here yet.</p>}
        </>
      )}
      <AnythingMissing />
      <div className="card">
        <h2>Savings summary</h2>
        <button type="button" onClick={download} disabled={!online || marked.length === 0 || saving}>{saving ? "Preparing…" : "Download savings summary"}</button>
        {marked.length === 0 && <p className="meta">Mark an item Cancel or Dispute to get a summary.</p>}
        <p className="error" role="alert">{summaryError}</p>
      </div>
      <p className="meta">
        Nothing is saved after this session. Your Keep, Cancel and Dispute choices are lost if you reload this page.{" "}
        <button type="button" className="lnk" onClick={wipe}>Delete my data</button>
      </p>
      <p className="error" role="alert">{wipeError}</p>
      <p className="sr" role="status" aria-live="polite">{marked.length > 0 ? `You marked ${marked.length} to stop: ${rupees(report.savings_yearly)} a year` : ""}</p>
      {marked.length > 0 && (
        <div className="sav" role="region" aria-label="Savings">
          <div>
            <span>You marked {marked.length} to stop: <strong>{rupees(report.savings_yearly)}</strong> a year</span>
            <button type="button" onClick={() => { setFilter("All"); setReveal(shownFirstMarked(views, marked[0].id)); }}>Review</button>
          </div>
        </div>
      )}
    </main>
  );
}

/** The first marked card in the order the list shows, so Review lands where the user sees it. */
function shownFirstMarked(views: View[], fallback: string): string {
  return views.find((v) => v.item.action === "cancel" || v.item.action === "dispute")?.item.id ?? fallback;
}

function Card({ v, onOpen }: { v: View; onOpen: () => void }) {
  const { item } = v;
  const sug = suggestion(v);
  return (
    <article id={`card-${item.id}`} tabIndex={-1} className={`card${v.open ? " ask" : ""}`}>
      <div className="row">
        <strong><Link className="plain" href={`/report/${item.id}`} onClick={onOpen}>{v.name}</Link></strong>
        <span className="amount">{rupees(item.yearly_cost)}</span>
      </div>
      <div className="meta">Bank wrote: {item.raw_narration}</div>
      <div className="meta">{CHANNEL[item.channel] ?? item.channel} · {FREQUENCY[item.frequency] ?? item.frequency}</div>
      <FlagChips flags={v.flags} />
      <IsThisYours item={item} compact />
      <div className="meta">
        {item.action === "keep" ? "Marked to keep." : item.action ? <Link className="plain" href={`/report/${item.id}`} onClick={onOpen}>Marked to stop. See the steps.</Link> : sug ? `Suggested: ${sug}` : "Choose what to do with this one."}
      </div>
      <ActionControl item={item} display={v.name} />
      <Link className="lnk" href={`/report/${item.id}`} onClick={onOpen}>See details</Link>
    </article>
  );
}
