"use client";

import { useEffect, useRef, useState } from "react";
import { postEvent, sendEvent, setAction, setCancelled, type Item } from "@/lib/api";
import { guidance } from "@/lib/guidance";
import { FLAG } from "@/lib/format";
import { useOnline } from "@/lib/useOnline";
import { find, patch, put, remindersOn, remove, setRemindersOn, storageOk, today as todayIso } from "@/lib/reminders";
import { useSession } from "@/app/session";

const OPTIONS = [
  ["app_differs", "My app looks different"],
  ["option_missing", "I could not find this option"],
  ["step_wrong", "The step is wrong"],
  ["something_else", "Something else"],
] as const;

const today = todayIso;

export function CancelGuide({ item, display }: { item: Item; display: string }) {
  const { sessionId, setReport, endIfGone } = useSession();
  const online = useOnline();
  const ch = guidance.cancel[item.channel] ?? guidance.cancel.other;
  const channel = guidance.cancel[item.channel] ? item.channel : "other";
  const [app, setApp] = useState("");
  const [sheet, setSheet] = useState<number | null>(null);
  const [date, setDate] = useState("");
  const [remind, setRemind] = useState(false);
  const [blocked, setBlocked] = useState(false);
  const [checked, setChecked] = useState("");
  const [dateError, setDateError] = useState("");
  const [busy, setBusy] = useState(false);
  const steps = (app && ch.apps?.[app]) || ch.generic;
  const later = item.flags.find((f) => f.type === "charged_after_cancel");
  const earliest = item.amounts.map((a) => a.date).sort()[0];

  useEffect(() => { sendEvent("cancel_guide_opened", { channel }); }, [channel]);
  useEffect(() => {
    setBlocked(!storageOk());
    setRemind(remindersOn() && !!find(item.id));
    const r = find(item.id);
    if (r) setDate(r.cancelled ?? (r.marked < today() ? r.marked : "")); // only an older record prefills; a record made today has no date yet
  }, [item.id]);

  function toggle(on: boolean) {
    setRemindersOn(on);
    setRemind(on);
    if (on && find(item.id)) return; // keep the original marked date and any snooze
    if (on) put({ key: item.id, merchant: display.replace(/^Possibly /, ""), channel: item.channel, marked: today(), ...(checked ? { cancelled: checked } : {}) });
    else remove(item.id);
  }

  async function check() {
    setDateError("");
    if (!date) return setDateError("Pick the date you cancelled.");
    if (date > today()) return setDateError("Pick today or an earlier date.");
    if (!sessionId) return;
    try {
      setReport(await setCancelled(sessionId, item.id, date));
      setChecked(date);
      if (find(item.id)) patch(item.id, { cancelled: date, snoozed: undefined });
    } catch (e) {
      if (!endIfGone(e)) setDateError("Could not check. Try again.");
    }
  }

  async function dispute() {
    if (!sessionId || busy) return;
    setBusy(true);
    setDateError("");
    try {
      setReport(await setAction(sessionId, item.id, "dispute"));
    } catch (e) {
      if (!endIfGone(e)) setDateError("Could not save. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="guide-h">
      <h2 id="guide-h">How to stop {display}</h2>
      <p>{ch.where}</p>
      {ch.apps && (
        <>
          <p id="app-q" className="meta">Which app do you use?</p>
          <div className="pick" role="group" aria-labelledby="app-q">
            {[...Object.keys(ch.apps), "Another app"].map((a) => (
              <button key={a} type="button" className={`pill${app === a ? " on" : ""}`} aria-pressed={app === a} onClick={() => setApp(a)}>{a}</button>
            ))}
          </div>
        </>
      )}
      <ol className="steps">
        {steps.map((s, i) => (
          <li key={i}>
            {s}
            <button type="button" className="lnk" onClick={() => setSheet(i + 1)}>This step didn&apos;t match<span className="sr"> (step {i + 1})</span></button>
          </li>
        ))}
      </ol>
      {ch.tell_merchant && <p>{ch.tell_merchant}</p>}
      <p className="meta">{guidance.after_cancel}</p>

      <label className="check">
        <input type="checkbox" checked={remind} disabled={blocked} onChange={(e) => toggle(e.target.checked)} /> Remind me in 7 days
      </label>
      {blocked && <p className="meta">Your browser blocks reminders. Set a calendar reminder for 7 days.</p>}

      <h3>Already cancelled? Tell us the date.</h3>
      <label className="check">
        <span className="meta">Date you cancelled (day, month, year)</span>
        <input type="date" value={date} min={earliest} max={today()} onChange={(e) => setDate(e.target.value)} />
      </label>
      <button type="button" onClick={check} disabled={!online}>Check for later debits</button>
      <p className="error" role="alert">{dateError}</p>
      <div role="status">
      {checked && later && (
        <div className="note error">
          <span className="chip danger"><span aria-hidden="true">⚠</span> {FLAG.charged_after_cancel.label}</span>
          <p>{later.detail}</p>
          <button type="button" onClick={dispute} disabled={!online || busy}>Dispute these debits</button>
        </div>
      )}
      {checked && !later && <p className="meta">No debits after {checked} in your statements. Check again after the next billing date.</p>}
      </div>
      {sheet !== null && <FeedbackSheet channel={channel} app={app} step={sheet} onClose={() => setSheet(null)} />}
    </section>
  );
}

function FeedbackSheet({ channel, app, step, onClose }: { channel: string; app: string; step: number; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const opener = useRef<Element | null>(null);
  const [option, setOption] = useState("");
  const [state, setState] = useState<"idle" | "sent" | "error">("idle");

  useEffect(() => {
    opener.current = document.activeElement;
    ref.current?.showModal();
    return () => (opener.current as HTMLElement | null)?.focus();
  }, []);
  useEffect(() => {
    if (state !== "sent") return;
    const t = setTimeout(onClose, 2000);
    return () => clearTimeout(t);
  }, [state, onClose]);

  async function send() {
    setState((await postEvent("step_feedback", { channel, app: app || "none", step, option })) ? "sent" : "error");
  }

  return (
    <dialog ref={ref} className="sheet" aria-labelledby="fb-h" onClose={onClose}>
      <h2 id="fb-h">What went wrong with step {step}?</h2>
      <fieldset className="opts">
        <legend className="sr">What went wrong?</legend>
        {OPTIONS.map(([code, label]) => (
          <label key={code} className="row2"><input type="radio" name="fb" value={code} checked={option === code} onChange={() => setOption(code)} /> {label}</label>
        ))}
      </fieldset>
      <p role="status">{state === "sent" ? "Thanks. We use this to fix the steps." : ""}</p>
      <p className="error" role="alert">{state === "error" ? "Could not send. Try again." : ""}</p>
      <div className="act two">
        <button type="button" disabled={!option || state === "sent"} onClick={send}>Send</button>
        <button type="button" className="alt" onClick={onClose}>Close</button>
      </div>
    </dialog>
  );
}
