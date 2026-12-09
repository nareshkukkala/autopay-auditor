"use client";

import { useId, useState } from "react";
import { setAction, type ActionName, type Item } from "@/lib/api";
import { useOnline } from "@/lib/useOnline";
import { find, put, remove, remindersOn, today } from "@/lib/reminders";
import { useSession } from "@/app/session";

const ACTIONS: ActionName[] = ["keep", "cancel", "dispute"];
const LABEL: Record<ActionName, string> = { keep: "Keep", cancel: "Cancel", dispute: "Dispute" };

/** Native radio group: one choice at most, none preselected, arrow keys move between them; tapping the chosen one clears it.
 *  The card changes only after the API replies, and a second tap is ignored while one is saving. */
export function ActionControl({ item, display }: { item: Item; display: string }) {
  const { sessionId, setReport, endIfGone } = useSession();
  const [pending, setPending] = useState<ActionName | null>(null);
  const [error, setError] = useState("");
  const online = useOnline();
  const name = useId();

  async function choose(a: ActionName) {
    if (!sessionId || pending) return;
    setError("");
    setPending(a);
    document.body.dataset.saving = "1"; // dims the savings bar until the API replies
    try {
      const next = item.action === a ? null : a;
      setReport(await setAction(sessionId, item.id, next));
      if (next === "cancel") {
        if (remindersOn(item.id) && !find(item.id)) put({ key: item.id, merchant: display.replace(/^Possibly /, ""), channel: item.channel, marked: today() });
      } else remove(item.id); // clearing Cancel, or choosing Keep or Dispute, ends the reminder
    } catch (e) {
      if (!endIfGone(e)) setError("Could not save. Try again.");
    } finally {
      delete document.body.dataset.saving;
      setPending(null);
    }
  }

  return (
    <div>
      <div className="act" role="radiogroup" aria-label={`Action for ${display}`}>
        {ACTIONS.map((a) => (
          <label key={a} className="choice">
            <input type="radio" name={name} checked={item.action === a || pending === a} disabled={!online} aria-busy={pending === a}
                   onChange={() => {}} onClick={() => choose(a)} />
            <span>{LABEL[a]}{pending === a && <span aria-hidden="true"> …</span>}</span>
          </label>
        ))}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}
