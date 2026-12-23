// The chat without a server: finds the tutorial in the library that was packed with the site (tools/build_site.py).
// It gives the answers of tutor.reply() with no language model connected; tests/test_site.py holds the two together.
export function answer(message, lib) {
  message = String(message || "").replace(/\s+/g, " ").trim().slice(0, 500);
  const titles = lib.items.map((t) => t.title), low = message.toLowerCase();
  if (!message) return { reply: lib.replies.empty, tutorial: null, suggestions: titles };
  for (const p of lib.hazards) {
    const bad = low.match(new RegExp(p))?.[0].trim();
    if (bad) return { reply: lib.replies.refusal.replace("{what}", bad.startsWith("work") ? bad : `work on ${bad}`), tutorial: null, suggestions: titles, refused: true };
  }
  const t = match(low, lib);
  if (!t) return { reply: lib.replies.unknown, tutorial: null, suggestions: titles };
  return { reply: `Here's how: ${t.title.toLowerCase()}, in ${t.steps.length} steps.`, tutorial: t, suggestions: [] };
}

function words(s, stop) {
  return new Set((s.toLowerCase().match(/[a-z]+/g) || []).filter((w) => w.length > 1 && !stop.has(w)).map((w) => w.replace(/s+$/, "")));
}

const quote = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function match(message, lib) {
  const stop = new Set(lib.stop), asked = words(message, stop);
  if (!asked.size) return null;
  let best = null, score = [0, 0, 0];
  for (const t of lib.items) {
    if ((t.not_for || []).some((w) => new RegExp(`\\b${quote(w.replace(/\$+$/, ""))}${w.endsWith("$") ? "\\W*$" : ""}`).test(message))) continue;
    const title = words(t.title, stop), known = new Set([...title, ...words((t.tags || []).join(" "), stop)]), both = (s) => [...asked].filter((w) => s.has(w)).length;
    const s = [both(known) / asked.size, both(title), -[...title].filter((w) => !asked.has(w)).length], i = s.findIndex((v, k) => v !== score[k]);
    if (i >= 0 && s[i] > score[i]) { best = t; score = s; }
  }
  return score[0] > 0.5 ? best : null;
}

let lib;
const library = () => (lib ??= fetch(new URL("./library.json", import.meta.url)).then((r) => r.json()));
export const titles = () => library().then((l) => l.items.map((t) => t.title));
export const chat = (message) => library().then((l) => answer(message, l));
