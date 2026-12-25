// The chat without a server: finds the tutorial in the library that was packed with the site (tools/build_site.py), and has
// anything else written by a language model (planner.js), when the site knows where one is (lib.writer).
// answer() gives the answers of tutor.reply(), ``strict`` when a model could write the rest; tests/test_site.py holds the two together.
export function answer(message, lib, strict = false) {
  message = String(message || "").replace(/\s+/g, " ").trim().slice(0, 500);
  const titles = lib.items.map((t) => t.title), low = message.toLowerCase();
  if (!message) return { reply: lib.replies.empty, tutorial: null, suggestions: titles };
  for (const p of lib.hazards) {
    const bad = low.match(new RegExp(p))?.[0].trim();
    if (bad) return { reply: lib.replies.refusal.replace("{what}", bad), tutorial: null, suggestions: titles, refused: true };
  }
  const t = match(low, lib, strict);
  if (!t) return { reply: lib.replies.unknown, tutorial: null, suggestions: titles };
  return { reply: t.reply ?? `Here's how: ${named(t)}, in ${t.steps.length} steps.`, tutorial: t, suggestions: [] };
}

const named = (t) => t.title.split(" ").map((w) => (w.length > 1 && w === w.toUpperCase() ? w : w.toLowerCase())).join(" ");

function words(s, stop) {
  return new Set((s.toLowerCase().match(/[a-z]+/g) || []).filter((w) => w.length > 1 && !stop.has(w)).map((w) => w.replace(/s+$/, "")));
}

const quote = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function match(message, lib, strict) {
  const plain = new Set(lib.plain), stop = new Set(lib.stop), asked = words(message, stop);
  if (!asked.size) return null;
  let best = null, score = [0, 0, 0];
  for (const t of lib.items) {
    if ((t.not_for || []).some((w) => new RegExp(`\\b${quote(w.replace(/\$+$/, ""))}${w.endsWith("$") ? "\\W*$" : ""}`).test(message))) continue;
    const title = words(t.title, stop), known = new Set([...title, ...words((t.tags || []).join(" "), stop)]), both = (s) => [...asked].filter((w) => s.has(w)).length;
    const about = [...asked].filter((w) => known.has(w) || !plain.has(w));          // what the request is about
    if ((strict || t.source === "model") && about.some((w) => !known.has(w)) || t.needs?.length && !t.needs.some((w) => asked.has(w))) continue;                         // a model can write what is really meant
    const s = [both(known) / Math.max(1, about.length), both(title), -[...title].filter((w) => !asked.has(w)).length], i = s.findIndex((v, k) => v !== score[k]);
    if (i >= 0 && s[i] > score[i]) { best = t; score = s; }
  }
  return score[0] > 0.5 ? best : null;
}

let lib;
const library = () => (lib ??= fetch(new URL("./library.json", import.meta.url)).then((r) => r.json()));
export const titles = () => library().then((l) => l.items.map((t) => t.title));
/** Its picture, on its own colour. */
export const picture = (title) => new URL(`./jobs/${title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}.webp`, import.meta.url).href;

/** The ready-made things, to look at during the wait. */
export const things = () => fetch(new URL("./things.json", import.meta.url)).then((r) => r.json());

let planner;                                                // kept for the next question: Python takes a few seconds to start
function write(message, lib, tell) {
  const suggestions = lib.items.map((t) => t.title), sorry = (why) => ({ reply: lib.replies[why] ?? lib.replies.failed, tutorial: null, suggestions });
  planner ??= new Worker(new URL("./planner.js", import.meta.url), { type: "module" });
  return new Promise((done) => {
    const over = (r) => { if (!r.tutorial && !r.refused) { planner?.terminate(); planner = null; } done(r); };      // a fresh start after trouble
    planner.onerror = () => over(sorry("failed"));
    planner.onmessage = ({ data }) => {
      if (data.progress) tell(data.progress);
      else over(data.trouble ? sorry(data.trouble) : { ...data.reply, suggestions: data.reply.tutorial ? [] : suggestions });
    };
    tell({});
    planner.postMessage({ message, writer: lib.writer });
  });
}

/** ``tell`` hears how far a new tutorial is: {}, then {title, steps, built, of}, then {built, of}. */
export async function chat(message, tell = () => {}) {
  const lib = await library(), r = answer(message, lib, !!lib.writer);
  return r.tutorial || r.refused || !lib.writer || !message.trim() ? r : write(message.trim().slice(0, 500), lib, tell);
}
