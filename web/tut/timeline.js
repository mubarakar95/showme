// What a tutorial's steps leave behind. For every step this gives where each thing stands (place), which state its
// parts are in (parts: a tap's cap on or off) and what is on it (marks: slices, cheese, tea in a pan), so any step can
// be shown on its own. A tutorial can say so itself with `on`, `parts` and `after`; otherwise the actions imply it.
import { build } from "./models.js";

const FOODS = new Set(["round", "tomato", "bread", "ginger", "egg"]), HOLDS = new Set(["plate", "board", "pan", "fryingpan", "pot", "bowl", "cup", "jug", "press", "colander"]);
const mix = (a, b, k) => { const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), x = p(a), y = p(b); return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join(""); };
const lum = (c) => [1, 3, 5].reduce((s, i) => s + parseInt(c.slice(i, i + 2), 16), 0);
const COLOURS = { bottle: "#b99a2e", jug: "#cfe6ee", kettle: "#cfe6ee", shaker: "#ffffff", jar: "#8a5a30", bag: "#f0e2b0", round: "#cf2f25", tomato: "#cf2f25", bread: "#a8662c", ginger: "#e8cf8e", sack: "#3f2919", trowel: "#3f2919", packet: "#4a3626", dropper: "#d9a93a" };

export function speck(o) {
  const n = (o.name || "").toLowerCase();
  if (o.shape === "sack" || o.shape === "trowel" || /soil|compost/.test(n)) return "soil";
  if (/pasta|penne|macaroni/.test(n)) return "pasta";
  if (/flour/.test(n)) return "powder";
  if (/cheese|mozzarella|cheddar|parmesan/.test(n)) return "shred";
  if (/season|herb|basil|oregano|tea|parsley/.test(n)) return "flake";
  return /salt|sugar/.test(n) ? "fine" : "grain";
}

export function timeline(tut) {
  const objects = tut.objects.map((o) => ({ ...o })), ids = new Set(objects.map((o) => o.id)), by = () => Object.fromEntries(objects.map((o) => [o.id, o]));
  const add = (o) => { if (!ids.has(o.id)) { ids.add(o.id); objects.push(o); } return o.id; };
  const col = (o) => (/^#[0-9a-f]{6}$/i.test(o.color || "") ? o.color : COLOURS[o.shape] || "#b0a090");
  const steps = tut.steps.map((s) => ({ ...s, uses: [...(s.uses || [])] }));
  let O = by(), last = null;
  // things a step needs but does not name: a spoon to stir with, the ginger that gets chopped, a tap over the sink
  for (const s of steps) {
    if (s.target === s.uses[0]) s.uses = [];
    if (s.action === "stir" && !s.uses.length) s.uses = [add({ id: "_spoon", name: "spoon", shape: "spoon" })];
    if (s.action === "heat" || (s.action === "wait" && /boil|simmer|fry|cook|until/i.test(s.say))) s.hot = true;
    for (const id of [s.uses[0], s.target]) if (id && FOODS.has(O[id]?.shape)) last = id;
    if (s.action === "cut" && s.target && s.uses.length && O[s.uses[0]]?.shape !== "scissors") {
      s.halve = /half/i.test(s.say); if (s.halve) continue;
      if (/ginger/i.test(s.say) && !ids.has("ginger")) last = add({ id: "ginger", name: "ginger", shape: "ginger", color: "#e8cf8e" });
      s.food = last || add({ id: "_food", name: "", shape: "ginger", color: "#e8cf8e" }); O = by();
    }
  }
  for (const o of objects.filter((x) => x.shape === "sink")) if (!objects.some((x) => x.shape === "tap" || x.shape === "faucet")) add({ id: "_faucet", name: "", shape: "faucet", on: `${o.id}.deck` });
  O = by();
  const models = Object.fromEntries(objects.map((o) => [o.id, build(o)])), place = {}, parts = {}, marks = {}; let hot = false, seed = 1;
  for (const o of objects) { place[o.id] = o.start || o.on || "rest"; parts[o.id] = Object.fromEntries(Object.entries(models[o.id].parts).map(([n, p]) => [n, p.now])); marks[o.id] = []; }
  const states = [], snap = () => states.push(JSON.parse(JSON.stringify({ place, parts, marks, hot })));
  const pool = (id) => marks[id].find((m) => m.type === "pool");
  steps.forEach((s, i) => {
    const h = s.uses[0], t = s.target && s.target !== h ? s.target : null, H = O[h], T = O[t], into = T && HOLDS.has(T.shape);
    if (s.food) { place[s.food] = `${t}.${O[s.food].shape === "egg" && models[t].anchors.bed ? "bed" : "main"}`; marks[t] = marks[t].filter((m) => m.type !== "item"); }
    snap();
    const set = s.after || {}, own = Object.keys(set).some((k) => !k.includes(".") && k === h);
    switch (s.action) {
      case "place": case "insert": if (h && t && !own) {
        if (into && H.shape === "bread") { marks[t].push({ type: "item", shape: "bread", of: h, color: col(H) }); place[h] = "hidden"; }
        else if (s.action === "place" || !models[h].tool) place[h] = `${t}.${s.at || "main"}`; } break;
      case "cut":
        if (s.halve && marks[t]?.some((m) => m.shape === "bread")) { const b = marks[t].find((m) => m.shape === "bread"); marks[t] = [{ type: "halves", color: b.color, fill: marks[t].filter((m) => m !== b).map((m) => m.color) }]; }
        else if (s.food) { place[s.food] = "hidden"; marks[t].push({ type: "slices", color: O[s.food].shape === "ginger" ? "#ecd9a0" : col(O[s.food]), round: O[s.food].shape !== "ginger", ...(O[s.food].shape === "egg" && { egg: 1, color: "#fbf8f1" }) }); } break;
      case "carry": if (h && into) { marks[t].push(...marks[h].filter((m) => !m.oil)); marks[h] = marks[h].filter((m) => m.oil); } break;
      case "pour": if (h && T?.shape === "sink") { marks[h] = marks[h].filter((m) => m.type !== "pool"); break; }
        if (h && T?.shape === "colander") { marks[t].push(...marks[h].filter((m) => m.type !== "pool")); marks[h] = []; break; }
        if (h && into) {
        const from = pool(h), c = from ? from.color : { jug: "#cfe6ee", kettle: "#cfe6ee" }[H.shape] || col(H), oil = /oil/i.test(H.name || "");
        if (["plate", "board"].includes(T.shape)) { marks[t].push({ type: "drizzle", color: c }); break; }
        const p = pool(t); if (from) from.level = Math.max(0.15, from.level * 0.35);
        if (p) { p.was = p.color; p.from = p.level; p.color = mix(p.color, c, 0.4); p.level = Math.min(1, p.level + 0.25); } else marks[t].unshift({ type: "pool", color: c, level: oil ? 0.06 : 0.72, ...(oil && { oil: 1 }), ...(Object.values(place).includes(`${t}.bed`) && { level: 1.5, clear: 1 }) });
        const q = pool(t), sp = marks[t].filter((m) => m.type === "specks" && lum(m.color) < 400); if (sp.length && T.shape === "press") { q.color = "#3b2110"; marks[t] = marks[t].filter((m) => !sp.includes(m)); } } break;
      case "sprinkle": if (h && into) marks[t].push({ type: speck(H) === "powder" ? "heap" : "specks", color: col(H), kind: speck(H), seed: seed++ }); break;
      case "scoop": {                      // a tool takes a thing, or some of a vessel's liquid, to the target
        const from = s.uses[1], q = from && pool(from); if (!q || !into) { if (from && t && !(from in (s.after || {})) && !models[from].big) place[from] = `${t}.${s.at || "main"}`; break; }
        q.from = q.level; q.level = Math.max(0.2, q.level * 0.8); if (!s.after) marks[t].push({ type: "pool", color: q.color, level: 0.3 }); break; }
      case "crack": if (h && t) { marks[t].push({ type: "egg" }); place[h] = "hidden"; } break;
      case "stir": case "wait": case "heat": {
        const p = t && pool(t); if (t) marks[t].forEach((m) => { if (m.type === "egg" && s.action === "wait") m.cooked = 1; });
        if (p) { p.was = p.color; delete p.from; const sp = marks[t].filter((m) => m.type === "specks" && m.kind !== "pasta"); for (const m of sp) p.color = mix(p.color, m.color, lum(m.color) > 600 ? 0.06 : 0.72); marks[t] = marks[t].filter((m) => !sp.includes(m)); }
        if (p && s.action === "stir" && marks[t].some((m) => m.type === "heap")) { p.color = "#ecd9a6"; marks[t] = marks[t].filter((m) => m.type !== "heap" && m.type !== "egg"); }
        if (s.hot) hot = true; break; }
    }
    // a pan taken off the heat to pour from ends up back where it was
    for (const [k, v] of Object.entries(set)) { const [id, n] = k.split("."); if (n) { if (parts[id] && n in parts[id]) parts[id][n] = v; } else if (O[id]) place[id] = v; }
    if (s.hot === false || /off the heat|turn (it|the heat) off/i.test(s.say)) hot = false;
    if (i === steps.length - 1) hot = hot && s.action === "wait";
  });
  snap();
  return { objects, steps, states, speck };
}
