"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { setUnused } from "@/lib/api";
import { CHANNEL, FLAG, FREQUENCY, rupees } from "@/lib/format";
import { useOnline } from "@/lib/useOnline";
import { suggestion, view } from "@/lib/report";
import { ActionControl } from "@/components/ActionControl";
import { FlagChips } from "@/components/Chips";
import { Ended } from "@/components/Ended";
import { CancelGuide } from "@/components/CancelGuide";
import { DisputeDraft } from "@/components/DisputeDraft";
import { IsThisYours } from "@/components/IsThisYours";
import { useReport, useSession } from "../../session";

export default function ItemPage() {
  const { id } = useParams<{ id: string }>();
  const { sessionId, setReport, answers, setLastOpened, endIfGone } = useSession();
  const { report } = useReport(false);
  const [all, setAll] = useState(false);
  const [error, setError] = useState("");
  const online = useOnline();
  if (!sessionId) return <Ended />;
  const item = report?.items.find((i) => i.id === id);
  if (!report) return <main className="report"><p className="meta" role="status">Reading your statements…</p></main>;
  if (!item)
    return (
      <main className="report">
        <p>We could not find that payment.</p>
        <Link className="button" href="/report">Back to your list</Link>
      </main>
    );
  const v = view(item, answers);
  const history = [...item.amounts].reverse();

  async function mark(on: boolean) {
    setError("");
    try {
      setReport(await setUnused(sessionId!, item!.id, on));
    } catch (e) {
      if (!endIfGone(e)) setError("Could not save. Try again.");
    }
  }

  return (
    <main className="report">
      {!online && <div className="note error" role="alert">You are offline. Your choices will not save.</div>}
      <Link className="lnk" href="/report" onClick={() => setLastOpened(item.id)}>← Back to list</Link>
      <h1>{v.name}</h1>
      <div className="meta">Bank wrote: {item.raw_narration}</div>
      <IsThisYours item={item} />
      <h2>What this is</h2>
      <p>{item.explanation ?? "We have no plain-language note for this one."}</p>
      <dl className="facts">
        <dt>Channel</dt><dd>{CHANNEL[item.channel] ?? item.channel}</dd>
        <dt>How often</dt><dd>{FREQUENCY[item.frequency] ?? item.frequency}</dd>
        <dt>Monthly cost</dt><dd>{rupees(item.monthly_cost)}</dd>
        <dt>Yearly cost</dt><dd>{rupees(item.yearly_cost)}</dd>
      </dl>
      <h2>Debit history</h2>
      <ul>
        {(all ? history : history.slice(0, 6)).map((a) => <li key={a.date + a.amount}>{a.date} · {rupees(a.amount)}</li>)}
      </ul>
      {history.length > 6 && !all && <button type="button" className="lnk" onClick={() => setAll(true)}>Show all {history.length}</button>}
      {v.flags.length > 0 && (
        <>
          <h2>Flags</h2>
          <FlagChips flags={v.flags} />
          {v.flags.map((f, i) => FLAG[f.type] && <p key={i} className="meta">{FLAG[f.type].line(f.detail)}</p>)}
        </>
      )}
      <h2>What do you want to do?</h2>
      <div className="meta">{suggestion(v) ? `Suggested: ${suggestion(v)}` : "Choose what to do with this one."}</div>
      <ActionControl item={item} display={v.name} />
      <label className="check"><input type="checkbox" checked={item.unused} disabled={!online} aria-describedby="unused-help" onChange={(e) => mark(e.target.checked)} /> I don&apos;t use this</label>
      <p id="unused-help" className="meta">We will flag it as maybe unused.</p>
      {error && <p className="error" role="alert">{error}</p>}
      {item.action === "cancel" && <CancelGuide item={item} display={v.name} />}
      {item.action === "dispute" && <DisputeDraft item={item} flags={v.flags.map((f) => f.type)} />}
    </main>
  );
}
