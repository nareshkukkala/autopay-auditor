"use client";

import { useState } from "react";
import { sendEvent, setAction, type Item } from "@/lib/api";
import { FREQUENCY, rupees } from "@/lib/format";
import { useSession, type Answer } from "@/app/session";

/** INV-10: ask before guessing. Shown while the API says is_this_yours and the user has not settled it. */
export function IsThisYours({ item, compact }: { item: Item; compact?: boolean }) {
  const { sessionId, setReport, answers, answer, endIfGone } = useSession();
  const [error, setError] = useState("");
  const given = answers[item.id];
  if (!item.is_this_yours || given === "yes" || given === "no") return null;
  const last = item.amounts[item.amounts.length - 1];

  async function reply(a: Answer) {
    setError("");
    if (a === "no" && sessionId) {
      try {
        setReport(await setAction(sessionId, item.id, "dispute")); // No selects Dispute (EXPERIENCE: Is this yours)
      } catch (e) {
        if (!endIfGone(e)) setError("Could not save. Try again."); // the prompt stays until Dispute is saved
        return;
      }
    }
    answer(item.id, a);
    sendEvent("is_this_yours", { answer: a });
  }

  if (given === "not_sure")
    return <p className="meta" role="status">Still not sure? Check the date and amount against your UPI app or card statement.</p>;
  return (
    <div className="note info" role="group" aria-label="Is this yours?">
      <strong>Is this yours?</strong>
      <p className="meta">
        We could not name this with confidence. The bank wrote: {item.raw_narration}. It debits {rupees(last.amount)} {FREQUENCY[item.frequency] ?? item.frequency}.
      </p>
      {!compact && <p className="meta">Answer below, or ask the account owner.</p>}
      <div className="act">
        <button type="button" className="pill" onClick={() => reply("yes")}>Yes, it&apos;s mine</button>
        <button type="button" className="pill" onClick={() => reply("no")}>No, I don&apos;t know it</button>
        <button type="button" className="pill" onClick={() => reply("not_sure")}>Not sure</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}
