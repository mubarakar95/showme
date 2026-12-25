import { answer } from "@/shared/answer";
import data from "@/shared/library.json";
import { pictures } from "@/shared/pictures";

export type Step = { id: string; say: string; action?: string; tip?: string; uses: string[]; target?: string; wait_s?: number; words?: boolean };       // words: it couldn't be drawn
export type Thing = { id: string; name: string };
export type Tutorial = {
  title: string; kind: "cooking" | "repair" | "craft" | "other"; intro: string; safety: string[]; objects: Thing[]; steps: Step[]; tags?: string[]; not_for?: string[];
  source?: "model"; plain?: boolean; slug?: string; picture?: string;           // written by a language model (written.ts); plain: too little of it could be drawn
};
export type Library = { items: Tutorial[]; hazards: string[]; stop: string[]; plain: string[]; replies: Record<"empty" | "refusal" | "unknown", string>; writer: string };

export const GROUPS = [
  { key: "all", label: "Everything" },
  { key: "cooking", label: "Kitchen" },
  { key: "repair", label: "Repairs" },
  { key: "other", label: "Knots and craft" },
] as const;
export type Group = (typeof GROUPS)[number]["key"];

const library = data as unknown as Library;
export const WRITER = library.writer;           // where the language model is asked
export const slugOf = (title: string) => title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
export const tutorials = library.items;
const bySlug = new Map(tutorials.map((t) => [slugOf(t.title), t]));

export const find = (slug: string) => bySlug.get(slug);
export const addressOf = (t: Tutorial) => t.slug ?? slugOf(t.title);
export const picture = (t: Tutorial) => (t.slug ? t.picture : pictures[slugOf(t.title)]);
export const inGroup = (g: Group) => tutorials.filter((t) => g === "all" || t.kind === g || (g === "other" && t.kind === "craft"));

/** What to lay out before starting: everything in the scene, each name once. */
export const things = (t: Tutorial) => [...new Set(t.objects.map((o) => o.name))];

/** Titles that contain what has been typed so far, those that start with it first. */
export function suggest(typed: string, most = 5): Tutorial[] {
  const q = typed.trim().toLowerCase();
  if (q.length < 2) return [];
  const rank = (t: Tutorial) => { const s = t.title.toLowerCase(), i = s.indexOf(q); return i < 0 ? 9 : i === 0 ? 0 : s[i - 1] === " " ? 1 : 2; };
  return tutorials.filter((t) => rank(t) < 9).sort((a, b) => rank(a) - rank(b)).slice(0, most);
}

export type Answer = { kind: "found"; tutorial: Tutorial } | { kind: "refused"; text: string } | { kind: "unknown" };

/** The website's own search (web/site/api.js): the same questions get the same tutorials, and mains and gas are refused. What is
 *  unknown can be written, so a tutorial that only comes close isn't an answer. */
export function ask(message: string): Answer {
  const r = answer(message, library, true);
  if (r.tutorial) return { kind: "found", tutorial: r.tutorial };
  return r.refused ? { kind: "refused", text: r.reply } : { kind: "unknown" };
}

/** The one that comes closest, for when nothing can be written. */
export const nearest = (message: string) => answer(message, library).tutorial ?? undefined;

/** The step whose picture says most about a written tutorial: the first after the start that does something. */
export const telling = (t: Tutorial) => Math.max(0, t.steps.findIndex((s, i) => i > 0 && !s.words && !["check", "wait"].includes(s.action ?? "")));
