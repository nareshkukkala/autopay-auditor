import raw from "@/content/guidance.json";

/** Every step, paragraph and grievance link comes from this one editable file (E04-REQ-15). */
export type Channel = { where: string; apps?: Record<string, string[]>; generic: string[]; tell_merchant: string | null };
export type Guidance = {
  after_cancel: string;
  cancel: Record<string, Channel>;
  dispute: {
    notice: string;
    fill_in: string;
    template: string;
    paragraphs: Record<string, string>;
    banks: Record<string, { name: string; grievance_url: string | null }>;
  };
};
export const guidance = raw as Guidance;
