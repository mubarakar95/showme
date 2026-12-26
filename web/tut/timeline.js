// What a tutorial's steps leave behind. For every step this gives where each thing stands (place), which state its
// parts are in (parts: a tap's cap on or off) and what is on it (marks: slices, cheese, tea in a pan), so any step can
// be shown on its own. A tutorial can say so itself with `on`, `parts` and `after`; otherwise the actions imply it.
import { build } from "./models.js";
import { WATER } from "./custom.js";

const FOODS = new Set(["round", "tomato", "bread", "ginger", "egg"]), HOLDS = new Set(["plate", "board", "pan", "fryingpan", "pot", "bowl", "cup", "jug", "press", "colander"]);
const mix = (a, b, k) => { const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), x = p(a), y = p(b); return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join(""); };
const lum = (c) => [1, 3, 5].reduce((s, i) => s + parseInt(c.slice(i, i + 2), 16), 0);
const COLOURS = { bottle: "#b99a2e", jug: "#cfe6ee", kettle: "#cfe6ee", shaker: "#ffffff", jar: "#8a5a30", bag: "#f0e2b0", round: "#cf2f25", tomato: "#cf2f25", bread: "#a8662c", ginger: "#e8cf8e", sack: "#3f2919", trowel: "#3f2919", packet: "#4a3626", dropper: "#d9a93a" };

// what a round fruit or vegetable looks like cut open: "colour/kind", or true for a tomato
const FLESH = { avocado: "#dfe08a/pit", onion: "#f4eee6/rings", lemon: "#f7e27a/segments", lime: "#cfe08a/segments", orange: "#f5a53a/segments", grapefruit: "#ee7f6a/segments", apple: "#f7efcf/plain", pear: "#f5efd4/plain", potato: "#f2e2a8/plain", peach: "#f6bd62/pit", mango: "#f5ac33/plain", kiwi: "#a8c84a/pit", beetroot: "#8a1f45/rings", cucumber: "#dcebc0/pit", carrot: "#f08a35/rings", courgette: "#e9efc8/pit", mushroom: "#efe4d2/plain", banana: "#f6eabb/pit", plum: "#e9a04a/pit" };
export const flesh = (o) => { const n = (o.name || "").toLowerCase(); for (const [k, v] of Object.entries(FLESH)) if (n.includes(k)) return v; return true; };

export function speck(o) {
  const n = (o.name || "").toLowerCase();
  if (o.shape === "sack" || o.shape === "trowel" || /soil|compost/.test(n)) return "soil";
  if (/pasta|penne|macaroni/.test(n)) return "pasta";
  if (/flour/.test(n)) return "powder";
  if (/cheese|mozzarella|cheddar|parmesan/.test(n)) return "shred";
  if (/season|herb|basil|oregano|tea|parsley/.test(n)) return "flake";
  return /salt|sugar/.test(n) ? "fine" : "grain";
}

// A model says "cut the avocado" and "lay it on the toast"; the scene thinks in hosts: the slices are on the board, the
// toast is on the plate. This follows where each thing has got to and points every step at the right place.
function settle(steps, objects, add) {
  const O = () => Object.fromEntries(objects.map((o) => [o.id, o])), where = Object.fromEntries(objects.filter((x) => x.on).map((x) => [x.id, x.on.split(".")[0]])), sliced = {}, melted = {}, on = {}, potted = {};
  // bread that gets something on it is served on a plate from the start: the plate knows how to show toppings and halves
  const made = (b) => { const id = add({ id: "_plate_" + b.id, name: b.name, shape: "plate" }); return O()[id]; };
  for (const b of objects.filter((x) => x.shape === "bread")) if (steps.some((s) => !s.words && s.target === b.id && ["place", "scoop", "wipe", "sprinkle", "pour", "carry", "cut"].includes(s.action))) {
    const p = objects.find((x) => x.shape === "plate" && !x.pre) || made(b);
    p.pre = [{ type: "item", shape: "bread", of: b.id, color: b.color || COLOURS.bread }]; b.start = "hidden"; melted[b.id] = p.id;
  }
  // what gets hot stands on a hob, which is what the hand switches on; one ring, so one vessel
  const VESSELS = new Set(["pan", "fryingpan", "pot", "kettle"]), hotOne = objects.find((x) => VESSELS.has(x.shape) && steps.some((s) => !s.words && s.action === "heat" && s.target === x.id));
  if (hotOne) {
    const hob = objects.find((x) => x.shape === "stove") || (add({ id: "_stove", name: "hob", shape: "stove" }), O()._stove);
    if (hob && !steps.some((s) => s.uses[0] === hotOne.id && s.target === hob.id)) hotOne.on = `${hob.id}.main`;
    for (const s of steps) if (!s.words && s.action === "heat" && s.target === hotOne.id) s.target = hob.id;
    let on = false; for (const s of steps) { if (s.words) continue; if (s.target === hob.id && s.action === "heat") on = true; else if (on && s.uses[0] === hotOne.id) { s.hot = false; on = false; } }      // off once it is lifted
  }
  for (const x of objects) if (x.shape === "round" && typeof flesh(x) === "string") x.plain = true;
  // a jug that something is poured into before anything comes out of it starts empty
  for (const j of objects.filter((x) => x.shape === "jug")) { const s = steps.find((x) => x.target === j.id || x.uses.includes(j.id)); if (s?.target === j.id && ["pour", "sprinkle", "place"].includes(s.action)) j.empty = true; }
  const named = (s, not) => { const w = s.say.toLowerCase(); return objects.find((x) => !not.includes(x.id) && x.shape !== "bread" && !HOLDS.has(x.shape) && (x.name || "").toLowerCase().split(/\W+/).some((n) => n.length > 2 && !["the", "jar", "slice", "knife", "spoon"].includes(n) && w.includes(n))); };
  for (const s of steps) {
    let o = O(), h = s.uses[0], t = s.target; const H = o[h], T = o[t], look = Object.keys(s.after || {}).some((k) => k.endsWith(".look"));
    if (s.words) { const seen = t || h; s.target = melted[seen] || sliced[seen] || seen; continue; }
    if (s.action === "carry" && !HOLDS.has(H?.shape)) s.action = "place";
    if (look) s.nofood = true;
    if (melted[t] && s.action === "cut") { s.target = melted[t]; s.halve = s.nofood = true; continue; }
    if (melted[t] && s.action === "wipe") { const f = named(s, [h, t]); if (f) { const cut = f.shape === "round" && flesh(f); s.spread = typeof cut === "string" ? cut.split("/")[0] : f.color || COLOURS[f.shape]; s.mash = !!sliced[f.id]; s.at = /second|other/i.test(s.say) ? "main@62,0" : "main@-62,0"; } }
    if (melted[h] && s.action === "place" && ["pan", "fryingpan"].includes(T?.shape)) { s.action = "carry"; s.uses = [melted[h]]; s.close = true; melted[h] = t; continue; }      // the sandwich goes into the pan, closed
    if (melted[h]) { s.action = "check"; s.uses = []; s.target = melted[h]; continue; }
    if (s.action === "scoop" && sliced[s.uses[1]] && t) { s.action = "place"; s.uses = [s.uses[1]]; h = s.uses[0]; }
    if (s.action === "cut" && T && FOODS.has(T.shape) && !look) {
      if (sliced[t]) { s.action = "check"; s.uses = []; s.target = sliced[t]; continue; }
      s.food = t; s.target = HOLDS.has(o[where[t]]?.shape) ? where[t] : objects.find((x) => x.shape === "board")?.id || add({ id: "_board", name: "chopping board", shape: "board" }); sliced[t] = s.target; delete where[t]; continue;
    }
    if (t && !look) s.target = t = sliced[t] || melted[t] || t;
    if (s.action === "place" && sliced[h]) { if (sliced[h] === (melted[t] || t) || !HOLDS.has(o[melted[t] || t]?.shape)) { s.action = "check"; s.uses = []; s.target = sliced[h]; } else {
      const from = sliced[h]; s.only = s.uses.filter((k) => sliced[k] === from);          // only what the step names leaves the board
      s.uses.slice(1).forEach((k, i) => { if (!sliced[k] && o[k] && !HOLDS.has(o[k].shape) && (FOODS.has(o[k].shape) || o[k].shape === "custom")) { s.after = { ...s.after, [k]: `${t}.main@${i ? -25 : 25},0` }; where[k] = t; } });
      s.action = "carry"; s.uses = [from]; for (const k of s.only) sliced[k] = t;
    } continue; }
    if (s.action === "remove" && !s.uses.length && where[t] && !look) { s.uses = [t]; s.target = where[t]; s.after = { ...s.after, [t]: "rest" }; delete where[t]; continue; }
    if (s.action === "pour" && T?.shape === "planter" && ["sack", "bag"].includes(H?.shape)) s.after = { [`${t}.soil`]: potted[t] ? "full" : "low", ...s.after }, potted[t] = true;
    if (["place", "insert"].includes(s.action) && H && t) {
      if (H.shape === "bread" && HOLDS.has(o[t]?.shape)) { melted[h] = t; continue; }
      where[h] = t; (on[t] ||= []).push(h); s.nth = on[t].length - 1;
    }
  }
}

export function timeline(tut) {
  const objects = tut.objects.map((o) => ({ ...o })), ids = new Set(objects.map((o) => o.id)), by = () => Object.fromEntries(objects.map((o) => [o.id, o]));
  const add = (o) => { if (!ids.has(o.id)) { ids.add(o.id); objects.push(o); } return o.id; };
  const col = (o) => (/^#[0-9a-f]{6}$/i.test(o.color || "") ? o.color : COLOURS[o.shape] || "#b0a090");
  const steps = tut.steps.map((s) => ({ ...s, uses: [...(s.uses || [])] }));
  if (tut.source === "model") settle(steps, objects, add);
  let O = by(), last = null;
  // things a step needs but does not name: a spoon to stir with, the ginger that gets chopped, a tap over the sink
  for (const s of steps) {
    if (s.target === s.uses[0]) s.uses = [];
    if (s.action === "stir" && !s.uses.length) s.uses = [add({ id: "_spoon", name: "spoon", shape: "spoon" })];
    if (s.action === "heat" || (s.action === "wait" && /boil|simmer|fry|cook|until/i.test(s.say))) s.hot = true;
    for (const id of [s.uses[0], s.target]) if (id && FOODS.has(O[id]?.shape)) last = id;
    if (s.halve) continue;
    if (s.action === "cut" && !s.food && !s.nofood && s.target && O[s.target]?.shape !== "custom" && s.uses.length && O[s.uses[0]]?.shape !== "scissors") {
      s.halve = /half/i.test(s.say); if (s.halve) continue;
      if (/ginger/i.test(s.say) && !ids.has("ginger")) last = add({ id: "ginger", name: "ginger", shape: "ginger", color: "#e8cf8e" });
      s.food = last || add({ id: "_food", name: "", shape: "ginger", color: "#e8cf8e" }); O = by();
    }
  }
  for (const o of objects.filter((x) => x.shape === "sink")) if (!objects.some((x) => x.shape === "tap" || x.shape === "faucet")) add({ id: "_faucet", name: "", shape: "faucet", on: `${o.id}.deck` });
  O = by();
  const models = Object.fromEntries(objects.map((o) => [o.id, build(o)])), place = {}, parts = {}, marks = {}; let hot = false, seed = 1;
  for (const o of objects) { place[o.id] = o.start || o.on || "rest"; parts[o.id] = Object.fromEntries(Object.entries(models[o.id].parts).map(([n, p]) => [n, p.now])); marks[o.id] = o.pre || []; }
  // a second thing put on the same host goes beside the first if there is room, else on top of it
  const beside = (s, h, t) => { const n = s.nth || 0, m = models[t], k = models[h], main = `${t}.${s.at || "main"}`; if (!n || s.at) return main; const room = m.r - k.r; if (room > k.r * 0.9) { const a = n * 2.4 + 0.4, R = Math.min(room * 0.8, k.r * 2.1); return `${main}@${Math.round(100 * R * Math.cos(a))},${Math.round(60 * R * Math.sin(a))}`; } const under = Object.keys(place).filter((q) => q !== h && place[q].startsWith(t + ".")).pop(); return under ? `${under}.main` : main; };
  const states = [], snap = () => states.push(JSON.parse(JSON.stringify({ place, parts, marks, hot })));
  const pool = (id) => marks[id].find((m) => m.type === "pool");
  steps.forEach((s, i) => {
    const h = s.uses[0], t = s.target && s.target !== h ? s.target : null, H = O[h], T = O[t], into = T && (HOLDS.has(T.shape) || (T.shape === "custom" && !!models[t].area));
    if (s.words) { snap(); return; }
    if (s.food) { place[s.food] = `${t}.${O[s.food].shape === "egg" && models[t].anchors.bed ? "bed" : "main"}`; marks[t] = marks[t].filter((m) => m.type !== "item"); }
    snap();
    const set = s.after || {}, own = Object.keys(set).some((k) => !k.includes(".") && k === h);
    switch (s.action) {
      case "place": case "insert": if (h && t && !own) {
        if (into && H.shape === "bread") { marks[t].push({ type: "item", shape: "bread", of: h, color: col(H) }); place[h] = "hidden"; }
        else if (s.action === "place" || !models[h].tool || tut.source === "model") place[h] = tut.source === "model" ? beside(s, h, t) : `${t}.${s.at || "main"}`; } break;
      case "cut":
        if (s.halve && marks[t]?.some((m) => m.shape === "bread")) { const b = marks[t].find((m) => m.shape === "bread"); marks[t] = [{ type: "halves", color: b.color, fill: marks[t].filter((m) => m !== b).map((m) => m.color) }]; }
        else if (s.food) { place[s.food] = "hidden"; marks[t].push({ type: "slices", ...(tut.source === "model" && { of: s.food }), color: O[s.food].shape === "ginger" ? "#ecd9a0" : col(O[s.food]), round: O[s.food].shape !== "ginger" && flesh(O[s.food]), ...(O[s.food].shape === "egg" && { egg: 1, color: "#fbf8f1" }) }); } break;
      case "carry": if (h && into) { const stays = (m) => m.oil || (s.only && m.of && !s.only.includes(m.of)); marks[t].push(...marks[h].filter((m) => !stays(m))); marks[h] = marks[h].filter(stays);
        if (s.close) { const all = marks[t], b = all.find((m) => m.shape === "bread"), top = all.filter((m) => m !== b && !["pool", "drizzle"].includes(m.type)); marks[t] = all.filter((m) => m.type === "pool").concat({ type: "whole", color: b?.color || COLOURS.bread, fill: top.map((m) => m.color) }); } } break;
      case "pour": if (h && T?.shape === "sink") { marks[h] = marks[h].filter((m) => m.type !== "pool"); break; }
        if (h && T?.shape === "colander") { marks[t].push(...marks[h].filter((m) => m.type !== "pool")); marks[h] = []; break; }
        if (h && into) {
        const from = pool(h), egg = marks[h].some((m) => m.type === "egg"), c = from ? from.color : egg ? "#f2cb62" : { jug: "#cfe6ee", kettle: "#cfe6ee" }[H.shape] || (H.shape === "custom" && WATER.test(H.name || "") ? "#cfe6ee" : col(H)), oil = /oil/i.test(H.name || "");
        if (["plate", "board"].includes(T.shape)) { marks[t].push({ type: "drizzle", color: c }); break; }
        const p = pool(t); if (from) from.level = Math.max(0.15, from.level * 0.35);
        if (p) { p.was = p.color; p.from = p.level; p.color = mix(p.color, c, 0.4); p.level = Math.min(1, p.level + 0.25); } else marks[t].unshift({ type: "pool", color: c, level: oil ? 0.06 : 0.72, ...(oil && { oil: 1 }), ...(Object.values(place).includes(`${t}.bed`) && { level: 1.5, clear: 1 }) });
        const q = pool(t), sp = marks[t].filter((m) => m.type === "specks" && lum(m.color) < 400); if (sp.length && T.shape === "press") { q.color = "#3b2110"; marks[t] = marks[t].filter((m) => !sp.includes(m)); } } break;
      case "wipe": if (t && s.spread) { if (s.mash) marks[t] = marks[t].filter((m) => m.type !== "slices"); marks[t].push({ type: "spread", color: s.spread, ...(s.at === "main@62,0" && { other: 1 }) }); } break;
      case "sprinkle": if (h && into) marks[t].push({ type: speck(H) === "powder" ? "heap" : "specks", color: col(H), kind: speck(H), seed: seed++ }); break;
      case "scoop": {                      // a tool takes a thing, or some of a vessel's liquid, to the target
        const from = s.uses[1], q = from && pool(from); if (!q || !into) { if (from && t && !(from in (s.after || {})) && !models[from].big) place[from] = `${t}.${s.at || "main"}`; break; }
        q.from = q.level; q.level = Math.max(0.2, q.level * 0.8); if (!s.after) marks[t].push({ type: "pool", color: q.color, level: 0.3 }); break; }
      case "flip": if (t) marks[t] = marks[t].map((m) => (m.type === "whole" ? { ...m, brown: [m.brown?.[1] || 0, m.brown?.[0] || 0] } : m)); break;
      case "crack": if (h && t) { marks[t].push({ type: "egg" }); place[h] = "hidden"; } break;
      case "stir": case "wait": case "heat": {
        if (t && s.action === "wait") marks[t] = marks[t].map((m) => (m.type === "whole" ? { ...m, brown: [1, m.brown?.[1] || 0] } : m));      // the side in the pan turns golden
        const cut = t && tut.source === "model" && s.action === "stir" && /mash|blend|pur[eé]e|crush/i.test(s.say) ? marks[t].filter((m) => m.type === "slices") : [];
        if (cut.length) {                  // mashed: the slices, and what was put in with them, become one soft heap
          const flesh1 = (m) => (typeof m.round === "string" ? m.round.split("/")[0] : m.color); let c = flesh1(cut[0]); cut.slice(1).forEach((m) => { c = mix(c, flesh1(m), 0.25); });
          marks[t] = marks[t].filter((m) => !cut.includes(m)).concat({ type: "heap", color: c }); for (const [k, v] of Object.entries(place)) if (v.startsWith(t + ".")) place[k] = "hidden";
        }
        const p = t && pool(t); if (t) marks[t].forEach((m) => { if (m.type === "egg" && s.action === "wait") m.cooked = 1; });
        if (p) { p.was = p.color; delete p.from; const sp = marks[t].filter((m) => m.type === "specks" && m.kind !== "pasta"); for (const m of sp) p.color = mix(p.color, m.color, lum(m.color) > 600 ? 0.06 : 0.72); marks[t] = marks[t].filter((m) => !sp.includes(m)); }
        if (p && !cut.length && s.action === "stir" && marks[t].some((m) => m.type === "heap")) { p.color = "#ecd9a6"; marks[t] = marks[t].filter((m) => m.type !== "heap" && m.type !== "egg"); }
        if (s.hot) hot = true; break; }
    }
    // a pan taken off the heat to pour from ends up back where it was
    for (const [k, v] of Object.entries(set)) { const [id, n] = k.split("."); if (n) { if (parts[id] && n in parts[id]) parts[id][n] = v; } else if (O[id]) place[id] = v; }
    if (s.hot === false || /off the heat|turn (it|the heat) off/i.test(s.say)) hot = false;
    if (i === steps.length - 1) hot = hot && s.action === "wait";
  });
  snap();
  return { models, objects, steps, states, speck };
}
