"use client";

import { useEffect, useRef, useState } from "react";
import { sendEvent, type Item } from "@/lib/api";
import { draft } from "@/lib/dispute";
import { guidance } from "@/lib/guidance";

/** INV-12: the bank-decides note is always visible; the message is editable and nothing is sent for the user. */
export function DisputeDraft({ item, flags }: { item: Item; flags: string[] }) {
  const g = guidance.dispute;
  const [bank, setBank] = useState("");
  const [text, setText] = useState("");
  const [edited, setEdited] = useState(false);
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const [stale, setStale] = useState(false);
  const seen = useRef(flags.join(","));
  const area = useRef<HTMLTextAreaElement>(null);
  const name = bank ? g.banks[bank].name : "";
  const key = flags.join(",");

  useEffect(() => {
    if (edited && seen.current !== key) setStale(true); // a flag arrived after the user edited: offer, never overwrite
    seen.current = key;
  }, [key, edited]);
  useEffect(() => {
    if (!edited) setText(draft(item, name, flags));
    else setText((t) => t.replace(/^To: .+? customer support/, `To: ${name || "[your bank]"} customer support`)); // edits stay; only the bank line follows the picker
  }, [item, name, key, edited]); // eslint-disable-line react-hooks/exhaustive-deps

  const url = bank ? g.banks[bank].grievance_url : null;
  const href = url ?? `https://www.google.com/search?q=${encodeURIComponent(`${name} customer grievance`)}`;

  async function copy() {
    setCopyError(false);
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      sendEvent("dispute_copied", { bank });
    } catch {
      area.current?.select();
      setCopyError(true);
    }
  }

  return (
    <section aria-labelledby="dispute-h">
      <h2 id="dispute-h">Dispute this payment</h2>
      <div className="note info" role="note"><strong>{g.notice}</strong></div>
      <p id="bank-q" className="meta">Which bank holds this account?</p>
      <div className="pick" role="group" aria-labelledby="bank-q">
        {Object.entries(g.banks).map(([code, b]) => (
          <button key={code} type="button" className={`pill${bank === code ? " on" : ""}`} aria-pressed={bank === code} onClick={() => { setBank(code); setCopied(false); }}>{b.name}</button>
        ))}
      </div>
      <label htmlFor="dispute-text" className="meta">Message to your bank</label>
      <textarea id="dispute-text" ref={area} rows={14} value={text} onChange={(e) => { setText(e.target.value); setEdited(true); setCopied(false); }} />
      <p className="meta">{g.fill_in}</p>
      <div className="act two">
        <button type="button" disabled={!bank} onClick={copy}>Copy message</button>
        {bank ? (
          <a className="button alt" href={href} target="_blank" rel="noopener noreferrer" onClick={() => sendEvent("grievance_opened", { bank })}>
            {url ? `Open ${name} grievance page` : "Find your bank's grievance page"} <span aria-hidden="true">↗</span><span className="sr"> ({name}, opens in a new tab)</span>
          </a>
        ) : (
          <button type="button" className="alt" disabled>Find your bank&apos;s grievance page</button>
        )}
      </div>
      {!bank && <p className="meta">Pick your bank to copy the message.</p>}
      <p className="meta" role="status">{copied ? "Copied. Next: paste it into your bank's complaint form or email." : ""}</p>
      <p className="error" role="alert">{copyError ? "The text is selected. Press and hold, then choose Copy." : ""}</p>
      {stale && (
        <p className="meta" role="status">New details arrived after you edited. <button type="button" className="lnk" onClick={() => { setEdited(false); setStale(false); }}>Rewrite the draft (your edits will be replaced)</button></p>
      )}
    </section>
  );
}
