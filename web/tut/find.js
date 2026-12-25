// The ready-made things of static/things.json by what people call them.
const names = (t) => (t.re ??= new RegExp(`\\b(${t.called})(s|es)?\\b`));

/** The one that ``text`` names, also while it is being typed. */
export function find(list, text) {
  const q = text.toLowerCase().trim(); if (q.length < 3) return null;
  return list.find((t) => t.name.toLowerCase() === q) ?? list.find((t) => names(t).test(q)) ?? list.find((t) => t.name.toLowerCase().startsWith(q)) ?? null;
}
/** All that ``text`` speaks of, in the order it does. */
export function spoken(list, text) {
  const q = text.toLowerCase(); return list.map((t) => [q.search(names(t)), t]).filter(([i]) => i >= 0).sort((a, b) => a[0] - b[0]).map(([, t]) => t);
}
