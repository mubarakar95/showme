// The front page. Everything that moves on it is drawn as you look at it, by the player of the tutorials (web/tut): the hero acts out a job after
// another, scrolling folds a sheet of paper, any of the ready-made things can be named and taken apart, and a job plays when it is pointed at.
import { PAPERS, paper } from "./tut/papers.js";

const $ = (s, up = document) => up.querySelector(s), $$ = (s, up = document) => [...up.querySelectorAll(s)];
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k, ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const still = matchMedia("(prefers-reduced-motion: reduce)").matches, narrow = () => innerWidth <= 860;
const NS = "http://www.w3.org/2000/svg", el = (tag, at, up) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(at)) e.setAttribute(k, v); up?.appendChild(e); return e; };
const soon = window.requestIdleCallback ? (f) => requestIdleCallback(f, { timeout: 1200 }) : (f) => setTimeout(f, 200);

// ------------------------------------------------------------ drawing: one loop, one renderer, only what is on the screen
const scenes = []; let engine = null, lib = null, all = null, quality = 1, was = 0, pace = 16;
const load = () => (engine ??= Promise.all([import("./tut/stage.js"), import("./tut/show.js"), import("./tut/plane.js"), import("./tut/round.js")]).then(([a, b, c, d]) => ({ ...a, ...b, ...c, ...d })));
const tutorials = () => (lib ??= fetch("static/library.json").then((r) => r.json()).then((d) => d.items));
const things = () => (all ??= fetch("static/things.json").then((r) => r.json()));
const job = async (title) => (await tutorials()).find((t) => t.title === title);

/** ``frame(seconds, now)`` is called while ``host`` can be seen. */
function scene(host, frame) {
  const s = { frame, on: false }; new IntersectionObserver(([e]) => { s.on = e.isIntersecting; }).observe(host); scenes.push(s); return s;
}
function tick(now) {
  requestAnimationFrame(tick); const dt = Math.min(0.1, (now - was) / 1000), gap = now - was; was = now; if (document.hidden) return;
  const live = scenes.filter((s) => s.on); for (const s of live) s.frame(dt, now);
  if (live.length && gap < 400) { pace = mix(pace, gap, 0.04); if (pace > 26 && quality > 0.45) { quality *= 0.86; pace = 18; } }         // a slow computer gets fewer pixels, not fewer pictures
}
/** Copies what ``draw(w, h, dpr)`` has drawn into a canvas of the page. */
function put(canvas, draw) {
  const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return;
  const dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(2.6e6 / (w * h))) * quality, pic = draw(w, h, dpr); if (!pic) return;
  const W = Math.round(w * dpr), H = Math.round(h * dpr); if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
  const c = canvas.getContext("2d"); c.clearRect(0, 0, W, H); c.drawImage(pic, 0, 0, W, H);
}
const mouse = { x: 0, y: 0, X: 0, Y: 0 }; if (!still) addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") { mouse.X = (e.clientX / innerWidth) * 2 - 1; mouse.Y = (e.clientY / innerHeight) * 2 - 1; } }, { passive: true });

// a thing by what it is called: the start of its name, then any name it goes by
async function find(text) {
  const q = text.toLowerCase().trim(); if (q.length < 3) return null; const list = await things();
  return list.find((t) => t.name === q) ?? list.find((t) => { t.re ??= new RegExp(`\\b(${t.called})(s|es)?\\b`); return t.re.test(q); }) ?? list.find((t) => t.name.startsWith(q)) ?? null;
}

// ------------------------------------------------------------ the top: a job after another, each on its own sheet
const JOBS = [                                              // [title, step, what someone would ask, camera on a wide page, on a narrow one]
  ["Fix a dripping tap", 6, "My tap is dripping", { x: 0.3, y: -0.46, zoom: 0.72 }, { y: -0.02, zoom: 1.05 }],
  ["Tie a bow tie", 6, "I need to tie a bow tie", { x: 0.3, y: -0.52, zoom: 0.62 }, { y: -0.12, zoom: 0.92 }],
  ["Make pancakes", 8, "How do I flip a pancake", { x: 0.28, y: -0.42, zoom: 0.74 }, { y: -0.04, zoom: 1 }],
  ["Replace a skateboard wheel", 1, "Replace a skateboard wheel", { x: 0.3, y: -0.4, zoom: 0.86 }, { y: -0.04, zoom: 1.05 }],
  ["Plant a tomato seedling", 6, "Plant out my tomatoes", { x: 0.26, y: -0.42, zoom: 0.72 }, { y: -0.04, zoom: 1 }],
];
const SECONDS = 6.5;
{
  const hero = $(".hero"), box = $("#q"), cards = $$("[data-card]", hero), step = $(".now b"), says = $(".now span"), chips = $(".now .chips"), made = {};
  let on = 0, i = -1, p = 0.1, busy = false, asked = null;
  JOBS.forEach(([title], k) => { const b = document.createElement("button"); b.type = "button"; b.title = title; b.ariaLabel = title; b.style.setProperty("--c", paper(title).bg); b.onclick = () => { asked = null; box.value = ""; show(k); }; chips.append(b); });
  const dress = (card, c) => { card.style.setProperty("--bg", c.bg); card.style.setProperty("--fg", c.ink); };
  const make = (k) => (made[k] ??= Promise.all([load(), job(JOBS[k][0])]).then(async ([E, t]) => ({ t, st: await E.Stage.create(t, paper(t.title)) })));
  /** Turns the page over to a scene: { paper, draw(w, h, dpr), title, text }. */
  function turn(next, first) {
    const card = first ? cards[on] : cards[(on = 1 - on)], old = cards[1 - on]; card.scene = next; dress(card, next.paper); card.classList.add("on", "live");
    step.textContent = next.title; says.textContent = next.text; const light = next.paper.ink === "#ffffff"; hero.classList.toggle("light", light); if (scrollY < innerHeight) document.body.dataset.top = light ? "light" : "";
    if (first) return;
    busy = true; card.classList.add("coming"); setTimeout(() => { old.classList.remove("on"); card.classList.remove("coming"); busy = false; }, still ? 0 : 1080);
  }
  async function show(k, first) {
    if (busy && !first) return; i = k; const { t, st } = await make(k); if (i !== k || asked) return;
    const [, s, , wide, small] = JOBS[k]; p = first ? 0.1 : 0.04;
    turn({ paper: paper(t.title), title: `Step ${s + 1} of ${t.steps.length}`, text: t.steps[s].say, draw: (w, h, dpr) => {
      const c = narrow() ? small : wide; Object.assign(st.look, { yaw: mouse.x * 7, tilt: -mouse.y * 5, zoom: c.zoom, x: c.x || 0, y: c.y || 0 }); st.draw(s, still ? 0.6 : p); return st.render(w, h, dpr); } }, first);
    soon(() => make((k + 1) % JOBS.length));
  }
  // what is typed appears, if it is one of the ready-made things
  let own = null, wait = 0;
  box.addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(async () => {
    const t = await find(box.value); if (!t) { if (asked && !box.value.trim()) { asked = null; show(Math.max(0, i)); } return; }
    if (asked === t || busy) return; asked = t; const E = await load(), c = paper(t.name); own = await E.Show.create(c); own.set(t.name, t.build); let yaw = -40;
    turn({ paper: c, title: `Found it: ${t.name}`, text: `It has ${own.parts.length} parts that ShowMe can move.`, draw: (w, h, dpr) => { yaw += still ? 0 : 0.35; return own.draw(w, h, dpr, { yaw: yaw + mouse.x * 12, tilt: 18, zoom: narrow() ? 0.62 : 0.74, x: narrow() ? 0 : 0.34, y: narrow() ? -0.12 : -0.14 }); } });
  }, 260); });
  box.form.addEventListener("submit", () => { if (!box.value.trim()) box.value = JOBS[Math.max(0, i)][2]; });
  scene(hero, (dt) => {
    mouse.x = mix(mouse.x, mouse.X, 1 - Math.exp(-dt * 4)); mouse.y = mix(mouse.y, mouse.Y, 1 - Math.exp(-dt * 4));
    if (i < 0) return;
    if (!asked && !still) { p += dt / SECONDS; if (p >= 1) { p = 0.995; if (!busy && document.activeElement !== box) show((i + 1) % JOBS.length); } }
    const line = JOBS[i][2]; box.placeholder = still ? line : line.slice(0, Math.ceil(clamp(p / 0.2) * line.length)) || " ";
    [...chips.children].forEach((b, k) => b.style.setProperty("--k", k === i && !asked ? p : 0));
    for (const c of cards) if (c.scene && c.classList.contains("on") && (c === cards[on] || !busy || c.drawn !== c.scene)) { put($("canvas", c), c.scene.draw); c.drawn = c.scene; }
  });
  const start = () => show(0, true).catch((e) => console.error(e)); if (document.readyState === "complete") soon(start); else addEventListener("load", () => soon(start));
  let light = ""; addEventListener("scroll", () => { const l = hero.classList.contains("light") && scrollY < innerHeight ? "light" : ""; if (l !== light) document.body.dataset.top = light = l; }, { passive: true });
}

// ------------------------------------------------------------ scrolling folds the paper, and throws it
{
  const box = $("#fold"), canvas = $("canvas", box), h2 = $("h2", box), count = $(".count", box), steps = $(".steps", box), says = $("p", steps), list = $("ol", steps), away = $(".away", box);
  let st = null, t = null, plane = null, k = 0, at = -1, path = null; const IN = 0.06, OUT = 0.86;
  const ready = async () => {
    const E = await load(); t = await job("Fold a paper aeroplane"); st = await E.Stage.create(t, paper(t.title));
    t.steps.forEach((s) => { const li = document.createElement("li"), n = document.createElement("span"); n.className = "unseen"; n.textContent = s.say; li.append(n); list.append(li); });
    plane = { E, p: null };
  };
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { o.disconnect(); ready().catch((x) => console.error(x)); } }, { rootMargin: "120% 0px" }).observe(box);
  // the plane takes off from where the folded sheet lies, goes round once and leaves past the reader
  function fly(u) {
    const { E } = plane, { V, T } = E, n = t.steps.length - 1; st.draw(n, 0.97); st.right.root.visible = st.left.root.visible = st.arrow.line.visible = st.arrow.ring.visible = false;
    const sheet = Object.values(st.m).find((m) => m.custom); sheet.g.visible = false;
    if (!plane.p) {
      const b = new T.Box3().setFromObject(sheet.g), c = b.getCenter(V()), z = b.getSize(V()), L = Math.max(z.x, z.z); plane.p = new E.Plane(L * 1.02); st.scene.add(plane.p.o);
      const cam = st.camera, F = cam.getWorldDirection(V()), R = F.clone().cross(V(0, 1, 0)).normalize(), U = R.clone().cross(F), at = (r, u, f) => c.clone().addScaledVector(R, r * L).addScaledVector(U, u * L).addScaledVector(F, f * L);
      path = new T.CatmullRomCurve3([at(0, 0, 0), at(0.05, 0.35, 0.5), at(0.9, 1.1, 1.2), at(1.5, 1.5, 1.0), at(0.9, 1.9, 0.4), at(-0.6, 1.5, 0.2), at(-1.3, 0.7, -0.3), at(-0.7, 0.2, -0.9), at(0.6, 0.35, -1.5), at(2.6, 1.0, -2.0)], false, "centripetal");
    }
    const P = plane.p; P.o.visible = true; P.open(ease(u / 0.12)); const w = clamp((u - 0.06) / 0.94), e = w * w * (3 - 2 * w) * 0.35 + w * 0.65, a = path.getPointAt(clamp(e, 0, 0.998)), b = path.getPointAt(clamp(e + 0.002)), v = path.getTangentAt(clamp(e + 0.05)), v0 = path.getTangentAt(clamp(e));
    const bank = clamp(v0.x * v.z - v0.z * v.x, -0.5, 0.5) * 2.4; P.fly(a, b, V(0, 1, 0), bank); P.o.rotateZ((1 - ease(u / 0.14)) * -1.35);
  }
  scene(box, (dt) => {
    if (!plane) return; const r = box.getBoundingClientRect(), goal = clamp(-r.top / (r.height - innerHeight)); k = still ? goal : mix(k, goal, 1 - Math.exp(-dt * 8));
    const n = t.steps.length, u = clamp((k - IN) / (OUT - IN)) * n, i = Math.min(n - 1, Math.floor(u)), flown = clamp((k - OUT) / (1 - OUT)), begun = k > IN * 0.75;
    h2.style.transform = `translateY(${-190 * ease(k / IN)}%)`; steps.classList.toggle("on", begun && flown <= 0); away.classList.toggle("on", flown > 0.12); count.style.opacity = begun && flown <= 0 ? 1 : 0;
    if (i !== at) { at = i; count.textContent = i + 1; says.textContent = t.steps[i].say.replace(/\.$/, ""); says.classList.remove("new"); void says.offsetWidth; says.classList.add("new"); }
    [...list.children].forEach((li, j) => li.style.setProperty("--k", `${100 * clamp(u - j)}%`));
    Object.assign(st.look, narrow() ? { zoom: 0.92, x: 0, y: mix(-0.5, -0.16, ease(k / IN)) } : { zoom: 0.98, x: 0.24, y: mix(-0.62, -0.14, ease(k / IN)) });
    if (flown > 0) { const f = ease(flown / 0.3); st.look.zoom = mix(st.look.zoom, narrow() ? 0.4 : 0.5, f); st.look.x = mix(st.look.x, 0.08, f); fly(flown); } else { if (plane.p) plane.p.o.visible = false; st.draw(i, clamp(0.03 + (u - i) * 0.95)); }
    put(canvas, (w, h, dpr) => st.render(w, h, dpr));
  });
}

// ------------------------------------------------------------ a thing, taken apart
{
  const box = $("#things"), canvas = $("canvas", box), svg = $("svg", box), name = $(".name", box), input = $("#thing"), slide = $("input[type=range]", box), said = $("[role=status]", box);
  const REEL = ["guitar", "camera", "drone", "record player", "bicycle", "espresso machine", "typewriter", "skateboard", "microscope", "accordion", "sewing machine", "desktop pc", "violin", "toaster"];
  let show = null, thing = null, turn = 0, yaw = 0, tilt = 14, spin = 0, apart = 0, goal = null, clock = 0, auto = !still, held = null;
  function fit() { name.style.setProperty("--fs", "100px"); const w = name.scrollWidth, r = document.createRange(); r.selectNodeContents(name); const real = r.getBoundingClientRect().width || w; name.style.setProperty("--fs", `${Math.min((innerWidth * 0.95 * 100) / real, innerHeight * 0.66)}px`); }
  async function put1(t) {
    const E = await load(), c = paper(t.name); show ??= await E.Show.create(c); show.paper(c); show.set(t.name, t.build); thing = t; clock = 0; spin = 0; yaw = -35; tilt = show.flat ? 46 : 16; if (auto) apart = 0;
    box.style.setProperty("--bg", c.bg); box.style.setProperty("--fg", c.ink); name.textContent = t.name[0].toUpperCase() + t.name.slice(1); name.classList.remove("new"); void name.offsetWidth; name.classList.add("new"); fit();
    canvas.ariaLabel = `${t.name}, in 3D, with ${show.parts.length} parts. Drag it, or use the arrow keys, to turn it.`;
  }
  const next = async () => { const list = await things(); let t; do { const q = REEL[turn++ % REEL.length]; t = list.find((x) => x.name === q) ?? (await find(q)); } while (!t); await put1(t); };
  const mine = () => { auto = false; };
  input.addEventListener("input", async () => { mine(); const t = await find(input.value); said.textContent = t || input.value.trim().length < 3 ? "" : "Not one of these. ShowMe would build it from a description."; if (t && t !== thing) await put1(t); });
  input.form.addEventListener("submit", (e) => e.preventDefault());
  $("[data-another]", box).onclick = () => { mine(); input.value = ""; said.textContent = ""; next(); };
  slide.addEventListener("input", () => { mine(); goal = slide.value / 100; });
  canvas.addEventListener("pointerdown", (e) => { held = { x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => { if (!held) return; const dx = e.clientX - held.x, dy = e.clientY - held.y; held = { x: e.clientX, y: e.clientY }; spin = -dx * 0.42; yaw += spin; tilt = clamp(tilt + dy * 0.25, -4, 70); });
  for (const n of ["pointerup", "pointercancel"]) canvas.addEventListener(n, () => { held = null; });
  canvas.addEventListener("keydown", (e) => { const d = { ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, 6], ArrowDown: [0, -6] }[e.key]; if (d) { e.preventDefault(); yaw += d[0]; tilt = clamp(tilt + d[1], -4, 70); } });
  addEventListener("resize", () => thing && fit());
  function labels(w, h) {
    svg.replaceChildren(); const a = ease((apart - 0.45) / 0.4); if (a <= 0) return; svg.style.opacity = a;
    const list = show.labels.filter((l) => l.x > 0 && l.x < w && l.y > 0 && l.y < h).sort((p, q) => q.big - p.big).slice(0, narrow() ? 5 : 9), cx = w / 2, cy = h / 2, taken = [], top = $(".words", box).getBoundingClientRect().bottom - box.getBoundingClientRect().top + 10;
    for (const l of list) {
      const tw = l.name.length * 8.2 + 26, right = l.x > cx, d = narrow() ? 34 : 74; let x = clamp(l.x + (right ? d : -d - tw), 10, w - tw - 10), y = clamp(l.y + (l.y > cy ? 26 : -46), 14, h - 130);
      if (y < top && x < 470) x = Math.min(w - tw - 10, 480); for (let n = 0; n < 8 && taken.some((q) => x < q.x + q.w + 6 && x + tw > q.x - 6 && Math.abs(y - q.y) < 36); n++) y += l.y > cy ? 38 : -38;
      if (y < 10 || y > h - 110) continue; taken.push({ x, y, w: tw });
      el("line", { x1: l.x, y1: l.y, x2: clamp(l.x, x, x + tw), y2: clamp(l.y, y, y + 32) }, svg); el("circle", { cx: l.x, cy: l.y, r: 4 }, svg); el("rect", { x, y, width: tw, height: 32, rx: 16 }, svg); el("text", { x: x + tw / 2, y: y + 21 }, svg).textContent = l.name;
    }
  }
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { o.disconnect(); next().catch((x) => console.error(x)); } }, { rootMargin: "100% 0px" }).observe(box);
  document.fonts?.ready.then(() => thing && fit());
  scene(box, (dt) => {
    if (!show) return; clock += dt; if (!held) { spin *= Math.exp(-dt * 3); yaw += spin + (still ? 0 : dt * 13); }
    if (auto) { apart = ease((clock - 1.6) / 1.5) * (1 - ease((clock - 6) / 1.1)); slide.value = apart * 100; if (clock > 8 && document.activeElement !== input) { clock = -99; next(); } } else if (goal !== null) apart = mix(apart, goal, 1 - Math.exp(-dt * 10));
    const pop = still ? 1 : 1 - Math.pow(1 - clamp(clock / 0.7), 3) * 0.35; let W = 0, H = 0;
    put(canvas, (w, h, dpr) => { W = w; H = h; return show.draw(w, h, dpr, { yaw, tilt, apart, zoom: (narrow() ? 0.94 : 1.06) * pop, y: narrow() ? 0.02 : 0.03 }); }); labels(W, H);
  });
}

// ------------------------------------------------------------ a job plays when it is pointed at
if (matchMedia("(hover: hover)").matches && !still) {
  let now = null;
  for (const a of $$(".jobs a[data-job]")) {
    const start = async () => {
      if (now?.a === a) return; stop(); const me = (now = { a, p: 0.3 }); const [E, t] = await Promise.all([load(), job(a.dataset.job)]); if (now !== me) return;
      const st = await E.Stage.create(t, paper(t.title)); if (now !== me) { st.dispose(); return; } let c = $("canvas", a); if (!c) { c = document.createElement("canvas"); a.append(c); } Object.assign(me, { st, c, s: Number(a.dataset.step), n: t.steps.length });
    };
    const stop = () => { if (!now) return; const old = now; now = null; old.c?.classList.remove("on"); if (old.st) setTimeout(() => old.st.dispose(), 300); };
    a.addEventListener("pointerenter", start); a.addEventListener("pointerleave", stop); a.addEventListener("focus", start); a.addEventListener("blur", stop);
  }
  scene($(".jobs"), (dt) => { const m = now; if (!m?.st) return; m.p += dt / 4.5; if (m.p > 1) { m.p = 0; m.s = (m.s + 1) % m.n; } m.st.draw(m.s, m.p); put(m.c, (w, h, dpr) => m.st.render(w, h, dpr)); m.c.classList.add("on"); });
}

// ------------------------------------------------------------ maths: written by hand, stroke by stroke
{
  const svg = $("#maths svg"), r = (() => { let s = 5; return () => (s = (s * 16807) % 2147483647) / 2147483647; })(), PEN = "#1d2b53", RED = "#e0311f"; let w = 0.3;
  const d = (q) => "M" + q.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join("L"), write = (strokes, color, wide, speed = 900) => { for (const q of strokes) { let L = 0; for (let i = 1; i < q.length; i++) L += Math.hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]); const p = el("path", { d: d(q), pathLength: 1, stroke: color, "stroke-width": wide }, svg); const t = Math.max(0.05, L / speed); p.style.setProperty("--w", `${w.toFixed(2)}s`); p.style.setProperty("--d", `${t.toFixed(2)}s`); w += t + 0.05; } };
  ["3x + 5 = 20", "3x = 25", "x = 5"].forEach((t, i) => { write(handwrite(t, 40, 30 + i * 190, 120, r), PEN, 8); w += 0.2; }); w += 0.5;
  write([Array.from({ length: 50 }, (_, i) => { const a = -2.2 + (i / 49) * 6.7, k = 1 + 0.035 * Math.sin(a * 1.4); return [272 + 282 * k * Math.cos(a), 280 + 92 * k * Math.sin(a)]; })], RED, 7, 1300); w += 0.35;
  write(handwrite("3x = 15", 600, 226, 106, r), RED, 8);
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { o.disconnect(); svg.classList.add("on"); } }, { threshold: 0.35 }).observe(svg);
}

// ------------------------------------------------------------ results as they are: a dot for each
for (const box of $$(".dots")) {
  const n = Number(box.dataset.of), hit = Number(box.dataset.hit); box.style.setProperty("--n", { 216: 27, 200: 25, 21: 11, 40: 14 }[n]);
  for (let i = 0; i < n; i++) { const d = document.createElement("i"); if (i >= hit) d.className = "miss"; d.style.setProperty("--i", Math.round((i * 1100) / n)); box.append(d); }
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { o.disconnect(); box.classList.add("on"); } }, { threshold: 0.3 }).observe(box);
}

// ------------------------------------------------------------ the phone leans towards the pointer
{
  const box = $("#phone"), phone = $("#phone .device"); if (still) $$("video").forEach((v) => { v.autoplay = false; v.pause(); });
  if (phone && !still) box.addEventListener("pointermove", (e) => { if (e.pointerType !== "mouse") return; const r = box.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5; phone.style.setProperty("--ry", `${-14 + x * 34}deg`); phone.style.setProperty("--rx", `${4 - y * 22}deg`); phone.style.setProperty("--rz", `${3 - x * 6}deg`); });
}

// ------------------------------------------------------------ the end: the plane is still going round
{
  const box = $("footer"), canvas = $("canvas", box); let round = null;
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { o.disconnect(); load().then(async (E) => { round = await E.Round.create(PAPERS.tangerine); }).catch((x) => console.error(x)); } }, { rootMargin: "60% 0px" }).observe(box);
  scene(box, (dt) => { if (round) put(canvas, (w, h, dpr) => round.draw(still ? 0 : dt, w, h, dpr)); });
}

requestAnimationFrame((n) => { was = n; tick(n); });
