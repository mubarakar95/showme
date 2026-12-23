// The tutorial player: plays a tutorial like a video, as a 3D scene (tut/stage.js) with labels on top of it. One
// WebGL renderer is shared: the player that is playing draws, the others keep their last picture. Without WebGL the
// steps are still there to read.
const SECONDS = 6.5, NS = "http://www.w3.org/2000/svg", players = [];
let stage3d = null;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const el = (tag, at, up) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(at)) e.setAttribute(k, v); up?.appendChild(e); return e; };
const time = (s) => (s >= 86400 ? `${Math.round(s / 86400)} days` : s >= 3600 ? `${Math.round(s / 360) / 10} h` : s >= 60 ? `${Math.round(s / 6) / 10} min` : `${Math.round(s)} s`);

function webgl() {
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

class Player {
  constructor(host, tut) {
    this.t = tut; this.i = 0; this.p = 0; this.plays = 0; this.playing = !calm; this.host = host; this.last = null;
    host.classList.add("tut");
    host.innerHTML = `
      <div class="tut-head"><div class="tut-kind"></div><h3></h3><p class="tut-intro"></p></div>
      <div class="tut-safety" hidden></div>
      <div class="tut-stage" tabindex="0"><canvas></canvas><svg aria-hidden="true"></svg><div class="tut-load">Setting the scene…</div><div class="tut-words">Not drawn: follow the words for this step</div></div>
      <div class="tut-caption" aria-live="polite"><div class="tut-n"></div><div class="tut-say"></div><div class="tut-tip"></div></div>
      <div class="tut-controls">
        <button class="prev" title="Previous step" aria-label="Previous step">◀</button><button class="play"></button>
        <button class="next" title="Next step" aria-label="Next step">▶</button><div class="tut-dots"></div>
      </div>
      <div class="tut-foot"></div>`;
    const q = (this.q = (s) => host.querySelector(s));
    q(".tut-kind").textContent = { cooking: "Recipe", repair: "Repair", craft: "Craft" }[tut.kind] || "How to";
    q("h3").textContent = tut.title; q(".tut-intro").textContent = tut.intro || "";
    if (tut.safety?.length) {
      const sf = q(".tut-safety"), ul = document.createElement("ul"); sf.hidden = false; sf.innerHTML = "<b>Safety</b>";
      for (const s of tut.safety) { const li = document.createElement("li"); li.textContent = s; ul.appendChild(li); }
      sf.appendChild(ul);
    }
    if (tut.live) {
      const a = document.createElement("a"); a.href = `/cook?recipe=${encodeURIComponent(tut.live)}`;
      a.className = "live"; a.textContent = "Follow it live on your camera →"; q(".tut-foot").appendChild(a);
    }
    if (tut.source === "model") {
      const n = document.createElement("span"); n.className = "note";
      n.textContent = `Written by a language model${tut.plain ? "" : " and drawn as simple sketches"}: check each step against your own situation.`; q(".tut-foot").appendChild(n);
    }
    this.canvas = q("canvas"); this.ctx = this.canvas.getContext("2d"); this.svg = q("svg");
    this.dots = tut.steps.map((s, k) => {
      const b = document.createElement("button"); b.className = "dot"; b.title = `Step ${k + 1}: ${s.say}`; b.setAttribute("aria-label", b.title);
      b.onclick = () => this.go(k); q(".tut-dots").appendChild(b); return b;
    });
    q(".prev").onclick = () => this.go(this.i - 1);
    q(".next").onclick = () => this.go(this.i + 1);
    q(".play").onclick = q(".tut-stage").onclick = () => (this.playing ? this.pause() : this.play());
    q(".tut-stage").onkeydown = (e) => { const f = { ArrowLeft: () => this.go(this.i - 1), ArrowRight: () => this.go(this.i + 1), " ": () => (this.playing ? this.pause() : this.play()) }[e.key]; if (f) { e.preventDefault(); f(); } };
    players.forEach((o) => o.pause()); players.push(this);
    if (tut.plain) { this.list(); this.ready = Promise.resolve(); return; }          // too little of it can be drawn
    this.button(); this.go(0);
    new IntersectionObserver(([e]) => { this.seen = e.isIntersecting; }).observe(q(".tut-stage"));
    new ResizeObserver(() => this.stage && !this.playing && this.draw()).observe(q(".tut-stage"));
    this.ready = this.load();
  }

  async load() {
    try {
      if (!webgl()) throw new Error("no WebGL");
      stage3d ??= import("/static/tut/stage.js");
      const { Stage } = await stage3d;
      this.stage = await Stage.create(this.t);
      this.q(".tut-load").remove(); this.draw(); requestAnimationFrame((n) => this.frame(n));
    } catch (e) {                                    // words still work without a picture
      console.error(e); this.list();
    }
  }
  list() {
    this.playing = false; const list = document.createElement("ol"); list.className = "tut-list";
    for (const s of this.t.steps) { const li = document.createElement("li"); li.textContent = s.say; if (s.tip) { const t = document.createElement("div"); t.className = "tut-tip"; t.textContent = s.tip; li.appendChild(t); } list.appendChild(li); }
    this.q(".tut-stage").replaceWith(list); this.q(".tut-controls").remove(); this.q(".tut-caption").remove();
  }

  go(k) {
    const n = this.t.steps.length; this.i = clamp(k, 0, n - 1); this.p = 0; this.plays = 0; this.last = null; this.done = false;
    const st = this.t.steps[this.i];
    this.q(".tut-n").textContent = `Step ${this.i + 1} of ${n}`; this.q(".tut-say").textContent = st.say; this.q(".tut-tip").textContent = st.tip || "";
    this.q(".tut-stage").classList.toggle("words", !!st.words);
    this.dots.forEach((d, j) => { d.className = "dot" + (j < this.i ? " done" : j === this.i ? " on" : ""); });
    if (!this.playing) { this.p = 0.6; if (this.stage) this.draw(); }        // paused: show the step in the middle of its action
  }
  button() { const b = this.q(".play"); b.textContent = this.playing ? "❚❚" : "▶"; b.title = this.playing ? "Pause" : "Play"; b.setAttribute("aria-label", b.title); }
  pause() { this.playing = false; if (this.q(".play")) this.button(); }
  play() { players.forEach((o) => o !== this && o.pause()); if (this.done) this.go(0); this.playing = true; this.last = null; this.button(); }

  frame(now) {
    requestAnimationFrame((n) => this.frame(n));
    if (!this.playing || this.seen === false) { this.last = null; return; }
    const dt = this.last === null ? 0 : Math.min(0.25, (now - this.last) / 1000); this.last = now;
    this.slow = (this.slow ?? 0.03) * 0.95 + (dt || 0.03) * 0.05;              // a slow computer gets fewer pixels, not a slideshow
    this.p += dt / SECONDS;
    if (this.p >= 1) {
      this.p = 0; this.plays += 1;
      if (this.plays >= TutorialPlayer.loops) {
        if (this.i < this.t.steps.length - 1) this.go(this.i + 1);
        else { this.p = 0.97; this.done = true; this.pause(); this.q(".tut-n").textContent = "Done: press ▶ to watch again"; }
      }
    }
    this.draw();
  }

  draw() {
    const w = this.q(".tut-stage").clientWidth, h = Math.round((w * 9) / 16); if (!w) return;
    const dpr = this.slow > 0.06 ? 1 : Math.min(2, devicePixelRatio || 1), c = this.canvas;
    this.stage.draw(this.i, this.p); const pic = this.stage.render(w, h, dpr);
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    this.ctx.drawImage(pic, 0, 0, c.width, c.height); this.overlay(w, h);
  }

  // names with a line to the thing they name, a clock for waiting, a tick when it is done
  overlay(w, h) {
    const S = this.svg, k = clamp(w / 800, 0.62, 1.15); S.replaceChildren(); S.setAttribute("viewBox", `0 0 ${w} ${h}`);
    const fs = 17 * k, boxes = [];
    for (const [i, l] of this.stage.labels.entries()) {
      const v = this.stage.project(l.v), x = v.x * w, y = v.y * h; if (!v.ok || x < 4 || y < 4 || x > w - 4 || y > h - 4) continue;
      const tw = l.text.length * fs * 0.56 + 20 * k, th = fs * 1.75, right = i > 0;     // what is worked on: left; the tool: right
      let bx = clamp(x + (right ? 70 : -70) * k - (right ? 0 : tw), 8, w - tw - 8), by = clamp(y - (right ? 66 : 92) * k, 8, h - th - 8);
      for (const b of boxes) if (bx < b.x + b.w + 6 && bx + tw > b.x - 6 && by < b.y + th + 6 && by + th > b.y - 6) by = b.y > h / 2 ? b.y - th - 8 : b.y + th + 8;
      boxes.push({ x: bx, y: by, w: tw });
      const ex = clamp(x, bx + 10, bx + tw - 10), ey = by + th < y ? by + th : by > y ? by : by + th / 2;
      el("path", { d: `M${ex},${ey} L${x},${y}`, class: "lead back" }, S); el("path", { d: `M${ex},${ey} L${x},${y}`, class: "lead" }, S); el("circle", { cx: x, cy: y, r: 4 * k, class: "pin" }, S);
      el("rect", { x: bx, y: by, width: tw, height: th, rx: th / 2, class: right ? "tag tool" : "tag" }, S);
      el("text", { x: bx + tw / 2, y: by + th * 0.68, "font-size": fs, class: right ? "name tool" : "name" }, S).textContent = l.text;
    }
    const T = this.stage.timer, R = 34 * k, cx = w - R - 18 * k, cy = R + 18 * k;
    if (T) {
      const c = 2 * Math.PI * R; el("circle", { cx, cy, r: R + 7 * k, class: "clock" }, S); el("circle", { cx, cy, r: R, class: "track", "stroke-width": 6 * k }, S);
      el("circle", { cx, cy, r: R, class: "left", "stroke-width": 6 * k, "stroke-dasharray": `${c * (1 - T.k)} ${c}`, transform: `rotate(-90 ${cx} ${cy})` }, S);
      el("text", { x: cx, y: cy + 5 * k, "font-size": 15 * k, class: "secs" }, S).textContent = T.s ? time(T.s * (1 - T.k)) : "wait";
    }
    if (this.stage.tick > 0.01) { const g = el("g", { transform: `translate(${cx} ${cy}) scale(${k * this.stage.tick})` }, S); el("circle", { r: 32, class: "ok" }, g); el("path", { d: "M-14,1 L-4,12 L15,-11", class: "tick" }, g); }
  }
}

export const TutorialPlayer = { create: (host, tut) => new Player(host, tut), players, loops: 2 };   // loops: plays of each step
