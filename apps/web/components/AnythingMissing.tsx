"use client";

import Link from "next/link";
import { useState } from "react";
import { sendEvent } from "@/lib/api";

const CHIPS = [
  { code: "other_account", label: "It's on another account or bank", result: "Add that account's statement. We will rebuild the list.", button: true },
  { code: "yearly", label: "It's a yearly payment", result: "A yearly payment shows up once in 12 months. Upload a statement from the month it is charged.", button: true },
  { code: "not_in_months", label: "I'm not sure it was in these months", result: "Try a longer period. We read up to 12 months.", button: true },
  { code: "nothing_missing", label: "Nothing is missing", result: "Great. Your list is complete as far as we can see.", button: false },
];

/** Never hides: a missed mandate costs the user money (E04-REQ-06). Chips send a count-only event, no text. */
export function AnythingMissing() {
  const [chip, setChip] = useState<(typeof CHIPS)[number] | null>(null);
  return (
    <div className="card">
      <h2>Anything missing?</h2>
      <p>We only see what is in the statements you uploaded. Is a recurring payment missing from this list?</p>
      <div className="pick">
        {CHIPS.map((c) => (
          <button key={c.code} type="button" className={`pill${chip?.code === c.code ? " on" : ""}`} aria-pressed={chip?.code === c.code} onClick={() => { setChip(c); sendEvent("anything_missing", { chip: c.code }); }}>
            {c.label}
          </button>
        ))}
      </div>
      {chip && (
        <div className="note info" role="status">
          <p>{chip.result}</p>
          {chip.button && <Link className="button" href="/">Upload another statement</Link>}
        </div>
      )}
    </div>
  );
}
