"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { sendEvent } from "@/lib/api";
import { addDays, clearAll, due, load, nice, patch, remove, today, type Reminder } from "@/lib/reminders";

type Result = { text: string; link?: { href: string; label: string } };

/** Asks whether a cancellation worked, 7 or more days after it. Shows on the upload page and the report; never blocks either. */
export function FollowUp() {
  const [list, setList] = useState<Reminder[]>([]);
  const [all, setAll] = useState(false);
  const [done, setDone] = useState<Record<string, Result>>({});
  const [cleared, setCleared] = useState(false);
  const [confirming, setConfirming] = useState(false);

  useEffect(() => { setList(due(load())); }, []);

  if (cleared) return <p className="meta" role="status">Reminders cleared.</p>;
  if (!list.length) return null;
  const shown = all ? list : list.slice(0, 3);

  function answer(r: Reminder, a: "yes" | "no" | "later") {
    if (a === "yes") {
      remove(r.key);
      sendEvent("cancellation_confirmed");
      setDone((d) => ({ ...d, [r.key]: { text: "Good. We have removed this reminder." } }));
    } else if (a === "no") {
      sendEvent("cancellation_failed"); // the record stays until the user answers Yes or clears it
      patch(r.key, { snoozed: addDays(today(), 3) }); // asked once per visit window, so one answer is one count
      setDone((d) => ({ ...d, [r.key]: { text: `Upload a fresh statement. We will check for debits after ${nice(r.cancelled ?? r.marked)}.`, link: { href: "/", label: "Upload statement" } } }));
    } else {
      patch(r.key, { snoozed: addDays(today(), 3) });
      setDone((d) => ({ ...d, [r.key]: { text: "No problem. We will ask again in 3 days.", link: { href: "/", label: "Show me the steps" } } }));
    }
  }

  return (
    <section aria-label="Follow-up">
      {shown.map((r) => (
        <article key={r.key} className="card" aria-labelledby={`fu-${r.key}`}>
          {done[r.key] ? (
            <div role="status">
              <p>{done[r.key].text}</p>
              {done[r.key].link && <Link className="button" href={done[r.key].link!.href}>{done[r.key].link!.label}</Link>}
            </div>
          ) : (
            <>
              <h2 id={`fu-${r.key}`}>Did cancelling {r.merchant} work?</h2>
              <p>You marked it to stop on {nice(r.marked)}.</p>
              <div className="act two">
                <button type="button" aria-label={`Yes, it stopped: ${r.merchant}`} onClick={() => answer(r, "yes")}>Yes, it stopped</button>
                <button type="button" className="alt" aria-label={`No, I was charged again: ${r.merchant}`} onClick={() => answer(r, "no")}>No, I was charged again</button>
                <button type="button" className="alt" aria-label={`I haven't cancelled yet: ${r.merchant}`} onClick={() => answer(r, "later")}>I haven&apos;t cancelled yet</button>
              </div>
            </>
          )}
        </article>
      ))}
      {!all && list.length > 3 && <button type="button" className="lnk" onClick={() => setAll(true)}>{list.length - 3} more</button>}
      <p className="meta">Kept on this device only. We never see it.{" "}
        {confirming ? (
          <>Clear all reminders? <button type="button" className="lnk" onClick={() => { clearAll(); setCleared(true); }}>Yes, clear</button>{" "}
            <button type="button" className="lnk" onClick={() => setConfirming(false)}>Keep them</button></>
        ) : (
          <button type="button" className="lnk" onClick={() => setConfirming(true)}>Clear all reminders</button>
        )}
      </p>
    </section>
  );
}
