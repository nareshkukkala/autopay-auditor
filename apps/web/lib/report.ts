import type { Item } from "./api";
import type { Answer } from "@/app/session";
import { FLAG } from "./format";

export type View = { item: Item; flags: Item["flags"]; open: boolean; needsLook: boolean; group: number; name: string };

/** Display rules from EXPERIENCE.md: "Yes, it's mine" clears the unrecognised chip for this session; sorting only reads numbers, it never displays them. */
export function view(item: Item, answers: Record<string, Answer>): View {
  const a = answers[item.id];
  const flags = a === "yes" ? item.flags.filter((f) => f.type !== "unrecognised") : item.flags;
  const open = item.is_this_yours && a !== "yes" && a !== "no";
  const needsLook = !item.action && (open || flags.length > 0);
  const group = open && a !== "not_sure" ? 0 : a === "not_sure" && needsLook ? 2 : flags.length ? 1 : 3;
  const unsure = item.merchant_confidence === "low" || (item.is_this_yours && a !== "yes");
  return { item, flags, open, needsLook, group, name: unsure ? `Possibly ${item.merchant}` : item.merchant };
}

export function suggestion(v: View): string {
  const f = v.flags.find((x) => FLAG[x.type]);
  return f ? FLAG[f.type].suggest : "";
}

export function sorted(views: View[]): View[] {
  return [...views].sort((a, b) => a.group - b.group || Number(b.item.yearly_cost) - Number(a.item.yearly_cost));
}
