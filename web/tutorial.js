// ShowMe tutorial player: plays a tutorial (server/showme/tutor.py's format) as an animated, step-by-step scene.
// Objects are drawn from a small set of shapes; each step is one animated action (pour, cut, twist, ...) acted out
// by a ghost hand. Steps play in order like a video, each played twice (TutorialPlayer.loops) before the next.
"use strict";

const TutorialPlayer = (() => {
  const NS = "http://www.w3.org/2000/svg";
  const W = 960, H = 540, LOOP = 3600;        // stage size, one play of a step (ms)
  const SURFACES = new Set(["board", "plate", "pan", "pot", "sink", "stove", "wheel", "bowl"]);
  const players = [];

  function el(tag, attrs = {}, parent) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }
  const ease = (x) => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
  const seg = (p, a, b) => ease((p - a) / (b - a));
  const lerp = (a, b, k) => a + (b - a) * k;
  function shade(hex, f) {        // darker (f < 0) or lighter (f > 0) version of a colour
    const n = parseInt((hex || "#999999").slice(1), 16);
    const c = [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(f < 0 ? v * (1 + f) : v + (255 - v) * f));
    return `rgb(${c.join(",")})`;
  }

  // ------------------------------------------------------------ shapes, drawn round (0, 0) at size s
  const DEFAULT = { round: "#e5484d", bottle: "#d9b23c", jar: "#b07a4a", shaker: "#f2f2f2", bowl: "#e8e1d4",
    plate: "#f5f2ea", board: "#c79a5b", knife: "#c9ced6", pan: "#4a4f57", pot: "#6b7280", cup: "#e8e1d4",
    jug: "#9cc7e8", spoon: "#c9ced6", towel: "#f2f2f2", bag: "#f3e7b3", box: "#e5484d", block: "#9aa3b5",
    bread: "#d9a45b", tap: "#b6bec9", sink: "#b8c0cc", stove: "#2b2f36", screwdriver: "#e5484d",
    wrench: "#8a919c", ring: "#2b2b2b", lever: "#3e63dd", pump: "#30a46c", wheel: "#2f3238", plunger: "#e5484d" };

  function drawShape(g, shape, c, s) {
    const d = shade(c, -0.35), l = shade(c, 0.35), line = { stroke: d, "stroke-width": 2.5, "vector-effect": "non-scaling-stroke" };
    const r = (x, y, w, h, rx, fill, extra = {}) => el("rect", { x, y, width: w, height: h, rx, fill, ...extra }, g);
    switch (shape) {
      case "round":
        el("circle", { r: 0.36 * s, fill: c, ...line }, g);
        el("ellipse", { cx: -0.12 * s, cy: -0.14 * s, rx: 0.09 * s, ry: 0.05 * s, fill: l, opacity: 0.7 }, g);
        el("path", { d: `M0,${-0.34 * s} q${0.12 * s},${-0.14 * s} ${0.22 * s},${-0.08 * s}`, stroke: "#3f7d3a", "stroke-width": 5, fill: "none", "stroke-linecap": "round" }, g);
        break;
      case "bottle":
        r(-0.17 * s, -0.25 * s, 0.34 * s, 0.6 * s, 0.07 * s, c, line);
        r(-0.07 * s, -0.45 * s, 0.14 * s, 0.22 * s, 0.03 * s, c, line);
        r(-0.09 * s, -0.5 * s, 0.18 * s, 0.07 * s, 0.02 * s, d);
        r(-0.13 * s, -0.05 * s, 0.26 * s, 0.18 * s, 0.02 * s, l, { opacity: 0.85 });
        break;
      case "jar":
        r(-0.22 * s, -0.22 * s, 0.44 * s, 0.52 * s, 0.08 * s, c, line);
        r(-0.24 * s, -0.33 * s, 0.48 * s, 0.12 * s, 0.03 * s, d);
        r(-0.16 * s, -0.06 * s, 0.32 * s, 0.16 * s, 0.02 * s, l, { opacity: 0.8 });
        break;
      case "shaker":
        r(-0.14 * s, -0.2 * s, 0.28 * s, 0.5 * s, 0.07 * s, c, line);
        el("path", { d: `M${-0.14 * s},${-0.18 * s} q${0.14 * s},${-0.22 * s} ${0.28 * s},0 z`, fill: "#b8c0cc", ...line }, g);
        for (const dx of [-0.05, 0, 0.05]) el("circle", { cx: dx * s, cy: -0.26 * s, r: 2.2, fill: d }, g);
        break;
      case "bowl":
        el("path", { d: `M${-0.48 * s},${-0.06 * s} a${0.48 * s},${0.36 * s} 0 0 0 ${0.96 * s},0 z`, fill: c, ...line }, g);
        el("ellipse", { cy: -0.06 * s, rx: 0.48 * s, ry: 0.07 * s, fill: l, ...line }, g);
        break;
      case "plate":
        el("ellipse", { rx: 0.5 * s, ry: 0.2 * s, fill: c, ...line }, g);
        el("ellipse", { rx: 0.34 * s, ry: 0.12 * s, fill: "none", stroke: d, "stroke-opacity": 0.4, "stroke-width": 2 }, g);
        break;
      case "board":
        r(-0.5 * s, -0.24 * s, s, 0.48 * s, 0.08 * s, c, line);
        el("circle", { cx: 0.4 * s, cy: 0, r: 0.04 * s, fill: d }, g);
        for (const y of [-0.1, 0.05]) el("line", { x1: -0.42 * s, x2: 0.3 * s, y1: y * s, y2: y * s, stroke: d, "stroke-opacity": 0.25, "stroke-width": 2 }, g);
        break;
      case "knife":
        el("path", { d: `M${-0.1 * s},${-0.05 * s} L${0.45 * s},${-0.05 * s} Q${0.5 * s},${0.03 * s} ${0.42 * s},${0.06 * s} L${-0.1 * s},${0.06 * s} z`, fill: c, ...line }, g);
        r(-0.42 * s, -0.06 * s, 0.33 * s, 0.13 * s, 0.04 * s, "#2b2f36");
        break;
      case "pan":
        r(0.3 * s, -0.05 * s, 0.5 * s, 0.1 * s, 0.04 * s, "#2b2f36");
        el("circle", { r: 0.36 * s, fill: c, ...line }, g);
        el("circle", { r: 0.29 * s, fill: shade(c, -0.2) }, g);
        break;
      case "pot":
        r(-0.4 * s, -0.25 * s, 0.8 * s, 0.5 * s, 0.06 * s, c, line);
        r(-0.5 * s, -0.2 * s, 0.12 * s, 0.07 * s, 0.03 * s, d); r(0.38 * s, -0.2 * s, 0.12 * s, 0.07 * s, 0.03 * s, d);
        break;
      case "cup":
        el("path", { d: `M${-0.2 * s},${-0.22 * s} L${0.2 * s},${-0.22 * s} L${0.16 * s},${0.24 * s} L${-0.16 * s},${0.24 * s} z`, fill: c, ...line }, g);
        el("path", { d: `M${0.19 * s},${-0.12 * s} q${0.16 * s},${0.06 * s} ${-0.02 * s},${0.2 * s}`, fill: "none", stroke: d, "stroke-width": 5 }, g);
        break;
      case "jug":
        el("path", { d: `M${-0.2 * s},${-0.3 * s} L${0.16 * s},${-0.3 * s} L${0.24 * s},${-0.38 * s} L${0.22 * s},${0.3 * s} L${-0.22 * s},${0.3 * s} z`, fill: c, ...line, "fill-opacity": 0.9 }, g);
        el("path", { d: `M${-0.21 * s},${-0.2 * s} q${-0.2 * s},${0.15 * s} 0,${0.3 * s}`, fill: "none", stroke: d, "stroke-width": 6 }, g);
        r(-0.18 * s, -0.05 * s, 0.38 * s, 0.33 * s, 0.02 * s, shade(c, -0.15), { opacity: 0.5 });
        break;
      case "spoon":
        el("ellipse", { cx: 0.3 * s, rx: 0.12 * s, ry: 0.08 * s, fill: c, ...line }, g);
        r(-0.42 * s, -0.025 * s, 0.62 * s, 0.05 * s, 0.02 * s, c, line);
        break;
      case "towel":
        r(-0.3 * s, -0.22 * s, 0.6 * s, 0.44 * s, 0.04 * s, c, line);
        for (const y of [-0.12, 0.1]) r(-0.3 * s, y * s, 0.6 * s, 0.04 * s, 0, d, { opacity: 0.5 });
        break;
      case "bag":
        el("path", { d: `M${-0.25 * s},${-0.22 * s} L${0.25 * s},${-0.22 * s} L${0.28 * s},${0.3 * s} L${-0.28 * s},${0.3 * s} z`, fill: c, ...line }, g);
        r(-0.27 * s, -0.3 * s, 0.54 * s, 0.09 * s, 0.02 * s, d);
        r(-0.15 * s, -0.02 * s, 0.3 * s, 0.14 * s, 0.03 * s, l, { opacity: 0.8 });
        break;
      case "box":
        r(-0.28 * s, -0.18 * s, 0.56 * s, 0.38 * s, 0.03 * s, c, line);
        el("line", { x1: -0.28 * s, x2: 0.28 * s, y1: -0.08 * s, y2: -0.08 * s, stroke: d, "stroke-width": 2 }, g);
        break;
      case "bread":
        el("path", { d: `M${-0.32 * s},${0.18 * s} L${-0.32 * s},${-0.06 * s} q0,${-0.18 * s} ${0.32 * s},${-0.18 * s} q${0.32 * s},0 ${0.32 * s},${0.18 * s} L${0.32 * s},${0.18 * s} z`, fill: c, ...line }, g);
        r(-0.26 * s, -0.05 * s, 0.52 * s, 0.2 * s, 0.03 * s, "#f6e2b8");
        break;
      case "tap": {
        const spout = `M0,${-0.02 * s} q0,${-0.2 * s} ${0.26 * s},${-0.2 * s} q${0.12 * s},0 ${0.12 * s},${0.14 * s}`;
        r(-0.22 * s, 0.26 * s, 0.44 * s, 0.08 * s, 0.03 * s, d);
        el("path", { d: spout, fill: "none", stroke: d, "stroke-width": 0.11 * s, "stroke-linecap": "round" }, g);
        el("path", { d: spout, fill: "none", stroke: c, "stroke-width": 0.07 * s, "stroke-linecap": "round" }, g);
        r(-0.08 * s, -0.08 * s, 0.16 * s, 0.36 * s, 0.04 * s, c, line);
        const h = el("g", { class: "tap-handle" }, g);
        el("rect", { x: -0.03 * s, y: -0.2 * s, width: 0.06 * s, height: 0.13 * s, fill: d }, h);
        el("rect", { x: -0.2 * s, y: -0.25 * s, width: 0.4 * s, height: 0.07 * s, rx: 0.03 * s, fill: "#e5484d", ...line }, h);
        break;
      }
      case "sink":
        r(-0.5 * s, -0.3 * s, s, 0.6 * s, 0.1 * s, c, line);
        r(-0.42 * s, -0.22 * s, 0.84 * s, 0.44 * s, 0.08 * s, shade(c, -0.18));
        el("circle", { r: 0.05 * s, fill: "#2b2f36", cy: 0.05 * s }, g);
        break;
      case "stove":
        r(-0.5 * s, -0.26 * s, s, 0.52 * s, 0.05 * s, c, line);
        for (const x of [-0.24, 0.24]) {
          el("circle", { cx: x * s, r: 0.17 * s, fill: "none", stroke: "#555b66", "stroke-width": 6 }, g);
          el("circle", { cx: x * s, r: 0.08 * s, fill: "none", stroke: "#555b66", "stroke-width": 4 }, g);
        }
        break;
      case "screwdriver":
        r(-0.42 * s, -0.07 * s, 0.32 * s, 0.14 * s, 0.05 * s, c, line);
        r(-0.11 * s, -0.025 * s, 0.5 * s, 0.05 * s, 0.01 * s, "#c9ced6", line);
        break;
      case "wrench":
        r(-0.42 * s, -0.045 * s, 0.6 * s, 0.09 * s, 0.03 * s, c, line);
        el("path", { d: `M${0.15 * s},${-0.13 * s} h${0.2 * s} v${0.08 * s} h${-0.08 * s} v${0.1 * s} h${0.08 * s} v${0.08 * s} h${-0.2 * s} z`, fill: c, ...line }, g);
        break;
      case "ring":
        el("circle", { r: 0.22 * s, fill: "none", stroke: c, "stroke-width": 0.1 * s }, g);
        el("circle", { r: 0.27 * s, fill: "none", stroke: l, "stroke-width": 1.5, opacity: 0.5 }, g);
        break;
      case "lever":
        r(-0.4 * s, -0.04 * s, 0.75 * s, 0.08 * s, 0.03 * s, c, line);
        el("path", { d: `M${0.35 * s},${-0.04 * s} q${0.1 * s},0 ${0.08 * s},${0.1 * s}`, fill: "none", stroke: c, "stroke-width": 0.08 * s, "stroke-linecap": "round" }, g);
        break;
      case "pump":
        r(-0.1 * s, -0.25 * s, 0.2 * s, 0.6 * s, 0.05 * s, c, line);
        r(-0.04 * s, -0.42 * s, 0.08 * s, 0.2 * s, 0.02 * s, "#c9ced6", { class: "pump-rod" });
        r(-0.18 * s, -0.47 * s, 0.36 * s, 0.07 * s, 0.03 * s, d, { class: "pump-handle" });
        break;
      case "wheel":
        el("circle", { r: 0.44 * s, fill: "none", stroke: c, "stroke-width": 0.08 * s }, g);
        el("circle", { r: 0.38 * s, fill: "none", stroke: "#c9ced6", "stroke-width": 3 }, g);
        for (let k = 0; k < 8; k++) {
          const a = (k * Math.PI) / 4;
          el("line", { x1: 0, y1: 0, x2: 0.37 * s * Math.cos(a), y2: 0.37 * s * Math.sin(a), stroke: "#c9ced6", "stroke-width": 1.5 }, g);
        }
        el("circle", { r: 0.05 * s, fill: "#8a919c" }, g);
        break;
      case "plunger":
        r(-0.025 * s, -0.48 * s, 0.05 * s, 0.5 * s, 0.02 * s, "#b07a4a");
        el("path", { d: `M${-0.2 * s},${0.14 * s} a${0.2 * s},${0.16 * s} 0 0 1 ${0.4 * s},0 z`, fill: c, ...line }, g);
        break;
      default:
        r(-0.25 * s, -0.18 * s, 0.5 * s, 0.36 * s, 0.06 * s, c, line);
    }
  }

  // ------------------------------------------------------------ layout: every object waits on the shelf
  const SHELF_H = 112, STAGE = { x: 600, y: 350, s: 300 }, HOME = { x: 215, y: 320, s: 170 };
  function shelfLayout(objects) {
    const n = objects.length, size = Math.min(72, (W / n) * 0.62), pos = {};
    objects.forEach((o, i) => { pos[o.id] = { x: (W * (i + 0.5)) / n, y: 46, s: size }; });
    return pos;
  }

  // ------------------------------------------------------------ what each step leaves behind
  // marks[id] before every step: slices on the board, cheese on the plate, tea in the pan. Each step's target
  // shows its new marks as the action finishes, so the dish (or the repair) builds up step by step.
  const FOODS = new Set(["round", "bread"]);
  const HOLDS = new Set(["plate", "board", "pan", "pot", "bowl", "cup", "sink", "jug"]);
  function mix(a, b, k = 0.5) {
    const p = (h) => { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
    const x = p(a), y = p(b);
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, "0")).join("");
  }
  function sceneStates(tut) {
    const obj = Object.fromEntries(tut.objects.map((o) => [o.id, o]));
    const col = (id) => obj[id].color || DEFAULT[obj[id].shape] || "#999999";
    const liquid = (id) => (obj[id].shape === "jug" ? "#d6e8f0" : col(id));
    // how strongly a stirred-in powder colours the liquid: tea a lot, sugar or salt hardly at all
    const strength = (c) => (parseInt(c.slice(1, 3), 16) + parseInt(c.slice(3, 5), 16) + parseInt(c.slice(5, 7), 16) > 600 ? 0.08 : 0.7);
    const marks = {}, states = [];
    const get = (id) => (marks[id] = marks[id] || []);
    const pool = (id) => get(id).find((m) => m.type === "pool");
    let lastFood = null;
    for (const st of tut.steps) {
      states.push(JSON.parse(JSON.stringify(marks)));
      const held = st.uses[0], tgt = st.target && st.target !== st.uses[0] ? st.target : null;
      for (const id of [held, tgt]) if (id && FOODS.has(obj[id].shape)) lastFood = id;
      const into = tgt && HOLDS.has(obj[tgt].shape);
      switch (st.action) {
        case "cut": {
          if (!tgt) break;
          const it = get(tgt).filter((m) => m.type === "item").at(-1);
          const food = it ? it.of : lastFood;
          marks[tgt] = get(tgt).filter((m) => m !== it);
          get(tgt).push({ type: "slices", color: food ? col(food) : "#e0c08a", round: !food || obj[food].shape === "round" });
          break;
        }
        case "place": case "carry":
          if (!held || !into) break;
          if (get(held).length) { get(tgt).push(...get(held)); marks[held] = []; }
          else if (FOODS.has(obj[held].shape)) get(tgt).push({ type: "item", of: held, shape: obj[held].shape, color: col(held) });
          break;
        case "pour": {
          if (!held || !into) break;
          const from = pool(held), c = from ? from.color : liquid(held);
          if (from) marks[held] = get(held).filter((m) => m !== from);
          else if (get(held).length) { get(tgt).push(...get(held)); marks[held] = []; break; }
          if (["plate", "board"].includes(obj[tgt].shape)) { get(tgt).push({ type: "drizzle", color: c }); break; }
          const p0 = pool(tgt);
          if (p0) p0.color = mix(p0.color, c, 0.4); else get(tgt).push({ type: "pool", color: c });
          break;
        }
        case "sprinkle":
          if (held && into) get(tgt).push({ type: "specks", color: col(held), seed: get(tgt).length + 1 });
          break;
        case "stir": case "wait": case "heat": {
          const t = tgt && pool(tgt);
          if (!t) break;
          for (const m of get(tgt)) if (m.type === "specks") t.color = mix(t.color, m.color, strength(m.color));
          marks[tgt] = get(tgt).filter((m) => m.type !== "specks");
          break;
        }
      }
    }
    states.push(JSON.parse(JSON.stringify(marks)));
    return states;
  }
  // where marks go on each shape, in its own 100-unit coordinates
  const AREA = { plate: [0, -2, 32, 11], board: [-6, 0, 32, 13], pan: [0, 0, 24, 24], pot: [0, -22, 30, 5],
    bowl: [0, -8, 36, 7], cup: [0, -20, 17, 4], sink: [0, 0, 32, 14], jug: [0, -26, 18, 4] };
  function rand(seed) { let x = seed * 9301 + 49297; return () => ((x = (x * 9301 + 49297) % 233280) / 233280); }
  function drawMarks(g, shape, marks) {
    g.replaceChildren();
    const [cx, cy, rx, ry] = AREA[shape] || [0, 0, 20, 10];
    for (const m of marks) {
      if (m.type === "pool") el("ellipse", { cx, cy, rx, ry, fill: m.color, opacity: 0.85 }, g);
    }
    let items = 0;
    for (const m of marks) {
      if (m.type === "item") { const ig = el("g", { transform: `translate(${cx + (items++ ? 14 : 0)},${cy - 6}) scale(0.5)` }, g); drawShape(ig, m.shape, m.color, 100); }
      if (m.type === "slices") {
        for (let k = 0; k < 5; k++) {
          const x = cx - rx * 0.7 + (k * rx * 1.4) / 4, y = cy + (k % 2 ? 2 : -2);
          if (m.round) { el("ellipse", { cx: x, cy: y, rx: 7.5, ry: 7.5 * Math.min(1, ry / 10), fill: m.color, stroke: shade(m.color, -0.3), "stroke-width": 1 }, g);
                         el("ellipse", { cx: x, cy: y, rx: 4, ry: 4 * Math.min(1, ry / 10), fill: shade(m.color, 0.35) }, g); }
          else el("rect", { x: x - 5, y: y - 6, width: 9, height: 12, rx: 2, fill: m.color, stroke: shade(m.color, -0.3), "stroke-width": 1 }, g);
        }
      }
    }
    for (const m of marks) {
      if (m.type !== "drizzle") continue;
      let d = `M${cx - rx * 0.75},${cy}`;
      for (let k = 1; k <= 6; k++) d += ` Q${cx - rx * 0.75 + (k - 0.5) * rx * 0.25},${cy + (k % 2 ? -ry : ry) * 0.7} ${cx - rx * 0.75 + k * rx * 0.25},${cy}`;
      el("path", { d, fill: "none", stroke: m.color, "stroke-width": 2.2, opacity: 0.9, "stroke-linecap": "round" }, g);
    }
    for (const m of marks) {
      if (m.type !== "specks") continue;
      const r = rand(m.seed * 7 + 3), light = parseInt(m.color.slice(1), 16) > 0xdddddd;
      for (let k = 0; k < 26; k++) {
        const a = r() * Math.PI * 2, d = Math.sqrt(r());
        el("circle", { cx: cx + Math.cos(a) * rx * 0.85 * d, cy: cy + Math.sin(a) * ry * 0.85 * d, r: 1.4,
          fill: m.color, stroke: light ? "#8a919c" : "none", "stroke-width": 0.5 }, g);
      }
    }
  }

  // ------------------------------------------------------------ the player
  class Player {
    constructor(host, tut) {
      this.t = tut; this.i = 0; this.playing = true; this.t0 = performance.now(); this.loops = 0;
      host.classList.add("tut");
      host.innerHTML = `
        <div class="tut-head"><div class="tut-kind"></div><h3></h3><p class="tut-intro"></p></div>
        <div class="tut-safety" hidden></div>
        <div class="tut-stage"><svg viewBox="0 0 ${W} ${H}"></svg></div>
        <div class="tut-caption"><div class="tut-n"></div><div class="tut-say"></div><div class="tut-tip"></div></div>
        <div class="tut-controls">
          <button class="prev" title="Previous step">◀</button><button class="play" title="Pause">❚❚</button>
          <button class="next" title="Next step">▶</button><div class="tut-dots"></div>
        </div>
        <div class="tut-foot"></div>`;
      const q = (s) => host.querySelector(s);
      q(".tut-kind").textContent = { cooking: "Recipe", repair: "Repair", craft: "Craft" }[tut.kind] || "How to";
      q("h3").textContent = tut.title; q(".tut-intro").textContent = tut.intro || "";
      if (tut.safety && tut.safety.length) {
        const sf = q(".tut-safety"); sf.hidden = false;
        sf.innerHTML = "<b>Safety</b>"; const ul = document.createElement("ul");
        for (const s of tut.safety) { const li = document.createElement("li"); li.textContent = s; ul.appendChild(li); }
        sf.appendChild(ul);
      }
      const foot = q(".tut-foot");
      if (tut.live) {
        const a = document.createElement("a"); a.href = `/cook?recipe=${encodeURIComponent(tut.live)}`;
        a.className = "live"; a.textContent = "Follow it live on your camera →"; foot.appendChild(a);
      }
      if (tut.source === "model") {
        const n = document.createElement("span"); n.className = "note";
        n.textContent = "Written by a language model: check each step against your own situation."; foot.appendChild(n);
      }
      this.q = q; this.svg = q("svg"); this.shelf = shelfLayout(tut.objects);
      this.obj = Object.fromEntries(tut.objects.map((o) => [o.id, o]));
      this.dots = tut.steps.map((s, k) => {
        const b = document.createElement("button"); b.className = "dot"; b.title = `Step ${k + 1}: ${s.say}`;
        b.onclick = () => this.go(k, true); q(".tut-dots").appendChild(b); return b;
      });
      q(".prev").onclick = () => this.go(this.i - 1, true);
      q(".next").onclick = () => this.go(this.i + 1, true);
      q(".play").onclick = () => this.toggle();
      this.build(); this.go(0);
      players.forEach((p) => p.pause()); players.push(this);
      requestAnimationFrame((n) => this.frame(n));
    }

    build() {     // the scene: a shelf of everything along the top, the worktop below where each step is acted out
      const s = this.svg, kind = this.t.kind, n = players.length;
      const defs = el("defs", {}, s);
      const grad = el("linearGradient", { id: "bg" + n, x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
      const top = kind === "cooking" ? ["#f3ede2", "#ddd0bb"] : ["#e9ecf1", "#cfd5de"];
      el("stop", { offset: 0, "stop-color": top[0] }, grad); el("stop", { offset: 1, "stop-color": top[1] }, grad);
      const sh = el("filter", { id: "sh" + n, x: "-30%", y: "-30%", width: "160%", height: "160%" }, defs);
      el("feDropShadow", { dx: 0, dy: 6, stdDeviation: 6, "flood-opacity": 0.22 }, sh);
      el("rect", { width: W, height: H, fill: `url(#bg${n})` }, s);
      el("rect", { width: W, height: SHELF_H, fill: "#1b2030" }, s);
      el("ellipse", { cx: STAGE.x, cy: STAGE.y + 0.2 * STAGE.s, rx: 0.62 * STAGE.s, ry: 0.12 * STAGE.s, fill: "#000", opacity: 0.06 }, s);
      this.back = el("g", {}, s); this.handLayer = el("g", {}, s); this.front = el("g", {}, s);
      this.labels = el("g", {}, s); this.fx = el("g", {}, s);
      this.g = {}; this.label = {}; this.marks = {}; this.shown = {};
      this.states = sceneStates(this.t);
      for (const o of this.t.objects) {
        const g = el("g", { class: "obj", filter: `url(#sh${n})` }, this.back);
        drawShape(g, o.shape, o.color || DEFAULT[o.shape] || "#9aa3b5", 100);
        this.marks[o.id] = el("g", {}, g);
        this.g[o.id] = g;
        const lb = el("text", { class: "obj-label" }, this.labels); lb.textContent = o.name; this.label[o.id] = lb;
        const room = W / this.t.objects.length;     // shrink a long name to fit its place on the shelf
        lb.style.fontSize = `${Math.max(9, Math.min(13, (room - 6) / (0.56 * o.name.length)))}px`;
      }
      this.hand = el("g", { class: "hand" }, this.handLayer);
      el("path", { d: "M-15,40 C-21,30 -24,23 -25,15 C-26,9 -24,6 -21,7 C-18,8 -17,13 -16,17 L-15,-5 C-15,-9 -10,-9 -10,-5 L-9,11 L-8,-12 C-8,-16.5 -2.5,-16.5 -2.5,-12 L-2,10 L0,-10 C0,-14 5.5,-14 5,-9.5 L4,12 L7,-3 C7.5,-7 12.5,-6.5 12,-2 L9,20 C8,29 5,34 2,40 Z", transform: "scale(2.1)" }, this.hand);
    }

    put(id, x, y, s, rot = 0) { this.g[id].setAttribute("transform", `translate(${x},${y}) rotate(${rot}) scale(${s / 100})`); }

    go(k, user = false) {
      const n = this.t.steps.length;
      this.i = Math.max(0, Math.min(n - 1, k)); this.t0 = performance.now(); this.loops = 0;
      const st = this.t.steps[this.i];
      for (const id of Object.keys(this.g)) (st.uses[0] === id ? this.front : this.back).appendChild(this.g[id]);
      this.q(".tut-n").textContent = `Step ${this.i + 1} of ${n}`;
      this.q(".tut-say").textContent = st.say;
      this.q(".tut-tip").textContent = st.tip || "";
      this.dots.forEach((d, j) => { d.className = "dot" + (j < this.i ? " done" : j === this.i ? " on" : ""); });
      if (user && !this.playing) { this.loops = 1; this.draw(0.66); }
    }
    toggle() { this.playing ? this.pause() : this.play(); }
    pause() { this.playing = false; this.q(".play").textContent = "▶"; this.q(".play").title = "Play"; }
    play() {
      players.forEach((p) => p !== this && p.pause());
      if (this.i === this.t.steps.length - 1 && this.loops >= api.loops) this.go(0);
      this.playing = true; this.t0 = performance.now() - (this.p || 0) * LOOP;
      this.q(".play").textContent = "❚❚"; this.q(".play").title = "Pause";
    }

    frame(now) {
      if (this.playing) {
        let e = now - this.t0;
        if (e >= LOOP) {
          this.loops += 1; this.t0 = now; e = 0;
          if (this.loops >= api.loops) {
            if (this.i < this.t.steps.length - 1) this.go(this.i + 1);
            else { this.pause(); this.q(".tut-n").textContent = "Done: every step played. Press ▶ to watch again."; }
          }
        }
        this.p = e / LOOP;
        this.draw(this.p, now);
      }
      requestAnimationFrame((n) => this.frame(n));
    }

    // Acts out the current step at phase p (0..1): the step's objects come down from the shelf (first play only),
    // the hand takes the held one (0.15-0.3) and brings it over the target (0.3-0.5), the action (0.5-0.9).
    draw(p, now = performance.now()) {
      const st = this.t.steps[this.i], shelf = this.shelf;
      const held = st.uses[0] || null, tid = st.target && st.target !== held ? st.target : null;
      const k0 = this.loops === 0 ? seg(p, 0, 0.15) : 1;
      const T = tid ? (held ? STAGE : { ...STAGE, x: W / 2 }) : null;
      const H0 = held ? (tid ? HOME : { x: W / 2, y: STAGE.y - 20, s: 230 }) : null;
      const over = T ? { x: T.x, y: T.y - T.s * 0.42 } : H0;
      this.fx.replaceChildren();
      this.svg.querySelectorAll(".tap-handle,.pump-handle,.pump-rod").forEach((x) => x.removeAttribute("transform"));
      const fly = (id, dest) => { const a = shelf[id]; return { x: lerp(a.x, dest.x, k0), y: lerp(a.y, dest.y, k0), s: lerp(a.s, dest.s, k0) }; };
      for (const id of Object.keys(this.g)) {
        const inUse = id === held || id === tid || st.uses.includes(id);
        if (id !== held && id !== tid) { const a = shelf[id]; this.put(id, a.x, a.y, a.s); }
        const lb = this.label[id], a = shelf[id];
        lb.setAttribute("x", a.x); lb.setAttribute("y", a.y + 0.5 * a.s + 14);
        lb.setAttribute("class", "obj-label" + (inUse ? " on" : ""));
      }
      for (const id of Object.keys(this.g)) {     // marks before this step; the step's own once it is done
        const k = (id === tid || id === held) && p >= 0.88 ? this.i + 1 : this.i;
        if (this.shown[id] !== k) { drawMarks(this.marks[id], this.obj[id].shape, this.states[k][id] || []); this.shown[id] = k; }
      }
      const tp = tid ? fly(tid, T) : null;
      if (tid) this.put(tid, tp.x, tp.y, tp.s);
      const hp = held ? fly(held, H0) : null;
      let ox = hp ? hp.x : 0, oy = hp ? hp.y : 0, os = hp ? hp.s : 0, rot = 0;
      const k2 = seg(p, 0.3, 0.5);
      if (held && T) { ox = lerp(hp.x, over.x, k2); oy = lerp(hp.y, over.y, k2); }
      // the hand comes up from the bottom to the held object, or to the target when nothing is held
      const aim = held ? { x: hp.x, y: hp.y } : T ? { x: tp.x + 0.18 * tp.s, y: tp.y + 0.05 * tp.s } : { x: W / 2, y: STAGE.y };
      const k1 = seg(p, 0.12, 0.3);
      let hx = lerp(aim.x - 60, aim.x, k1), hy = lerp(H + 140, aim.y, k1);
      const a = (p - 0.5) / 0.4, act = p >= 0.5 && p <= 0.9, t = now / 1000;
      const C = tid ? tp : held ? { x: ox, y: oy, s: os } : { x: W / 2, y: STAGE.y, s: STAGE.s };
      switch (st.action) {
        case "pour": if (held) { rot = -70 * seg(p, 0.5, 0.58) * (1 - seg(p, 0.85, 0.92)); if (act && a > 0.15 && a < 0.85) this.stream(ox + 0.25 * os, oy - 0.05 * os, tid ? C.y - 0.05 * C.s : oy + 160, "#7fb0d9"); } break;
        case "sprinkle": if (held) { rot = -150 * seg(p, 0.5, 0.56) * (1 - seg(p, 0.86, 0.92)); if (act) { ox += 8 * Math.sin(t * 30); this.particles(ox, oy + 0.3 * os, tid ? C.y : oy + 160, a, "#5a5a5a"); } } break;
        case "cut": if (held && p > 0.5) { ox = C.x + (act ? 0.12 * C.s * Math.sin(a * Math.PI * 6) : 0); oy = C.y - 0.12 * C.s + (act ? 0.08 * C.s * a : 0); } if (act) this.slices(C, a); break;
        case "stir": if (act && tid) { const ang = a * Math.PI * 4; if (held) { ox = C.x + 0.2 * C.s * Math.cos(ang); oy = C.y - 0.1 * C.s + 0.06 * C.s * Math.sin(ang); rot = -60; } this.swirl(C, a); } break;
        case "rinse": if (act) { const x = held ? ox : C.x, y = held ? oy : C.y; this.stream(x, SHELF_H + 10, y - 0.1 * (held ? os : C.s), "#7fb0d9", true); if (held) rot = 25 * Math.sin(a * Math.PI * 4); } break;
        case "wipe": if (act && tid && held) { ox = C.x + 0.25 * C.s * Math.sin(a * Math.PI * 4); oy = C.y - 0.1 * C.s; } break;
        case "twist": {
          const dir = st.direction === "anticlockwise" ? -1 : 1, deg = act ? dir * 120 * a : p > 0.9 ? dir * 120 : 0;
          if (held) { rot = deg; if (act) this.arc({ x: ox, y: oy, s: os }, dir, a); }
          else if (tid) {
            if (!this.spinPart(tid, deg)) this.put(tid, tp.x, tp.y, tp.s, deg / 4);
            if (act) this.arc(C, dir, a);
          }
        } break;
        case "press": if (act) { const d = 16 * Math.abs(Math.sin(a * Math.PI * 3)); if (held) oy += d; else hy += d; this.ripple(C, a); } break;
        case "pump": if (held) { const d = act ? 0.5 + 0.5 * Math.sin(a * Math.PI * 6) : 0; this.g[held].querySelectorAll(".pump-handle,.pump-rod").forEach((x) => x.setAttribute("transform", `translate(0,${d * 18})`)); if (act) this.air(C, a); } break;
        case "remove": if (p > 0.5) { const k = seg(p, 0.55, 0.85); if (held) { ox = lerp(over.x, over.x + 200, k); oy = lerp(over.y, over.y - 40, k); } else { hx = C.x + 200 * k; hy = C.y - 40 * k; this.part(hx, hy - 30); } } break;
        case "insert": if (held && p > 0.5) { const k = seg(p, 0.55, 0.85); oy = lerp(over.y, C.y, k); os *= 1 - 0.3 * k; } break;
        case "heat": if (p > 0.5) this.flames(C, t); break;
        case "wait": if (p > 0.3) this.timer(C, seg(p, 0.3, 0.95), st.wait_s); if (tid && (this.states[this.i][tid] || []).some((m) => m.type === "pool")) this.steam(C, t); break;
        case "check": if (p > 0.3) this.lens(C, seg(p, 0.3, 0.9)); break;
        case "open": if (act && tid) { this.put(tid, tp.x, tp.y - 14 * a, tp.s); this.arrowUp(C, a); } break;
        case "carry":
          if (held && tid && p > 0.5) {
            const k = seg(p, 0.5, 0.68), back = seg(p, 0.86, 1);
            oy = lerp(over.y, C.y - 0.28 * C.s, k) - 120 * back; ox += 90 * back;
            rot = -35 * seg(p, 0.66, 0.8) * (1 - back);
          }
          break;
        case "place": default:
          if (held && tid && p > 0.5) { const k = seg(p, 0.55, 0.8); oy = lerp(over.y, C.y - 0.1 * C.s, k); }
      }
      if (held) {
        this.put(held, ox, oy, os, rot);
        if (p > 0.3) { hx = ox - 0.05 * os; hy = oy + 0.22 * os; }
      }
      if (tid) this.stageLabel(tid, tp, k0);
      if (held) this.stageLabel(held, { x: ox, y: oy, s: os }, k0 * (1 - seg(p, 0.3, 0.4)));
      const show = p < 0.94 ? seg(p, 0.1, 0.16) : 1 - seg(p, 0.94, 1);
      this.hand.setAttribute("transform", `translate(${hx},${hy})`);
      this.hand.setAttribute("opacity", 0.6 * show);
    }

    stageLabel(id, c, op) {
      if (op <= 0.01) return;
      const tx = el("text", { x: c.x, y: Math.min(c.y + 0.5 * c.s + 16, H - 14), class: "stage-label", opacity: op }, this.fx);
      tx.textContent = this.obj[id].name;
    }

    // ------------- effects, drawn into this.fx
    stream(x, y0, y1, color, wide = false) {
      const n = 7;
      for (let k = 0; k < n; k++) {
        const f = ((performance.now() / 600) + k / n) % 1;
        el("circle", { cx: x + (wide ? (k % 3 - 1) * 6 : 0), cy: lerp(y0, y1, f), r: wide ? 4 : 5, fill: color, opacity: 0.85 * (1 - f * 0.5) }, this.fx);
      }
      el("line", { x1: x, y1: y0, x2: x, y2: y1, stroke: color, "stroke-width": wide ? 10 : 6, opacity: 0.35, "stroke-linecap": "round" }, this.fx);
    }
    particles(x, y0, y1, a, color) {
      for (let k = 0; k < 14; k++) {
        const f = ((performance.now() / 700) + k / 14) % 1;
        el("circle", { cx: x + Math.sin(k * 7.3) * 22 * f, cy: lerp(y0, y1, f), r: 2.6, fill: color, opacity: 1 - f }, this.fx);
      }
    }
    slices(c, a) {
      const n = Math.floor(a * 5);
      for (let k = 0; k < n; k++) el("line", { x1: c.x - 0.18 * c.s + k * 0.09 * c.s, x2: c.x - 0.18 * c.s + k * 0.09 * c.s, y1: c.y - 0.12 * c.s, y2: c.y + 0.12 * c.s, stroke: "#fff", "stroke-width": 3, opacity: 0.9 }, this.fx);
    }
    swirl(c, a) {
      el("ellipse", { cx: c.x, cy: c.y, rx: 0.22 * c.s, ry: 0.09 * c.s, fill: "none", stroke: "#3e63dd", "stroke-width": 3, "stroke-dasharray": "8 10", "stroke-dashoffset": -a * 200, opacity: 0.7 }, this.fx);
    }
    arc(c, dir, a) {
      const r = Math.max(60, 0.36 * (c.s || 200)), a0 = -Math.PI / 2, a1 = a0 + dir * Math.PI * 1.2 * Math.max(0.15, a);
      const p0 = [c.x + r * Math.cos(a0), c.y + r * Math.sin(a0)], p1 = [c.x + r * Math.cos(a1), c.y + r * Math.sin(a1)];
      el("path", { d: `M${p0[0]},${p0[1]} A${r},${r} 0 ${Math.abs(a1 - a0) > Math.PI ? 1 : 0} ${dir > 0 ? 1 : 0} ${p1[0]},${p1[1]}`, fill: "none", stroke: "#3e63dd", "stroke-width": 6, "stroke-linecap": "round" }, this.fx);
      el("circle", { cx: p1[0], cy: p1[1], r: 9, fill: "#3e63dd" }, this.fx);
      el("text", { x: c.x, y: c.y - r - 16, class: "fx-text" }, this.fx).textContent = dir > 0 ? "clockwise" : "anticlockwise";
    }
    spinPart(id, deg) { const h = this.g[id].querySelector(".tap-handle"); if (h) h.setAttribute("transform", `rotate(${deg} 0 -21)`); return !!h; }
    ripple(c, a) { el("circle", { cx: c.x, cy: c.y, r: 20 + 60 * ((a * 3) % 1), fill: "none", stroke: "#3e63dd", "stroke-width": 3, opacity: 1 - ((a * 3) % 1) }, this.fx); }
    air(c, a) { for (let k = 0; k < 3; k++) { const f = (a * 3 + k / 3) % 1; el("path", { d: `M${c.x - 30 + k * 30},${c.y - 40 - 40 * f} q8,-10 0,-20`, fill: "none", stroke: "#30a46c", "stroke-width": 3, opacity: 1 - f }, this.fx); } }
    part(x, y) { el("circle", { cx: x, cy: y, r: 14, fill: "none", stroke: "#2b2b2b", "stroke-width": 6 }, this.fx); }
    steam(c, t) {
      for (let k = 0; k < 3; k++) {
        const f = (t * 0.6 + k / 3) % 1, x = c.x - 0.15 * c.s + k * 0.15 * c.s, y = c.y - 0.1 * c.s - 90 * f;
        el("path", { d: `M${x},${y} q14,-14 0,-28 q-14,-14 0,-28`, fill: "none", stroke: "#fff", "stroke-width": 5, "stroke-linecap": "round", opacity: 0.7 * (1 - f) }, this.fx);
      }
    }
    flames(c, t) {
      for (let k = -2; k <= 2; k++) {
        const h = 26 + 10 * Math.sin(t * 9 + k);
        el("path", { d: `M${c.x + k * 22 - 9},${c.y + 0.3 * c.s} q9,${-h} 18,0 z`, fill: k % 2 ? "#f5a524" : "#e5484d", opacity: 0.85 }, this.fx);
      }
    }
    timer(c, k, secs) {
      const r = 44, x = c.x, y = c.y - c.s * 0.55, C = 2 * Math.PI * r;
      el("circle", { cx: x, cy: y, r: r + 10, fill: "rgba(17,20,28,0.85)" }, this.fx);
      el("circle", { cx: x, cy: y, r, fill: "none", stroke: "#3e63dd", "stroke-width": 8, "stroke-dasharray": `${C * (1 - k)} ${C}`, transform: `rotate(-90 ${x} ${y})`, "stroke-linecap": "round" }, this.fx);
      const left = secs ? secs * (1 - k) : 0;
      el("text", { x, y: y + 2, class: "fx-timer" }, this.fx).textContent = secs ? `${Math.floor(left / 60)}:${String(Math.floor(left % 60)).padStart(2, "0")}` : "wait";
    }
    lens(c, k) {
      const x = c.x + 40 * Math.sin(k * Math.PI * 2), y = c.y - 10;
      el("circle", { cx: x, cy: y, r: 40, fill: "rgba(255,255,255,0.25)", stroke: "#2b2f36", "stroke-width": 6 }, this.fx);
      el("line", { x1: x + 28, y1: y + 28, x2: x + 60, y2: y + 60, stroke: "#2b2f36", "stroke-width": 10, "stroke-linecap": "round" }, this.fx);
      if (k > 0.8) el("path", { d: `M${c.x + 70},${c.y - 70} l14,14 l28,-30`, fill: "none", stroke: "#30a46c", "stroke-width": 9, "stroke-linecap": "round", "stroke-linejoin": "round" }, this.fx);
    }
    arrowUp(c, a) { el("path", { d: `M${c.x},${c.y - c.s * 0.4} l0,${-40 - 20 * a} m-14,14 l14,-14 l14,14`, fill: "none", stroke: "#3e63dd", "stroke-width": 6, "stroke-linecap": "round" }, this.fx); }
  }

  const api = { create: (host, tut) => new Player(host, tut), players, loops: 2 };   // loops: plays of each step
  return api;
})();
