import type { Flag } from "@/lib/api";
import { FLAG } from "@/lib/format";

export function FlagChips({ flags }: { flags: Flag[] }) {
  return (
    <div>
      {flags.map((f, i) => {
        const c = FLAG[f.type];
        return c ? <span key={i} className={`chip ${c.tone}`}><span aria-hidden="true">{c.tone === "danger" ? "⚠" : "▲"}</span> {c.label}</span> : null;
      })}
    </div>
  );
}
