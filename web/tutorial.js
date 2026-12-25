// The tutorial player: plays a tutorial like a video, as a 3D scene (tut/stage.js) with labels on top of it.
// With a ``paper`` (tut/papers.js) it fills the whole sheet it lies on and opens with a cover; without, it is a 16:9 picture.
// ``bare`` is only the picture on its paper, for the phone app, which has words and buttons of its own; ``top`` is how much
// of the picture lies under those. One WebGL renderer is shared: the player that is playing draws, the others keep their
// last picture. Without WebGL the steps are still there to read.
const STACKED = "(max-width: 860px) and (orientation: portrait), (max-width: 560px)";     // the words under the picture, as in chat.css
const SECONDS = 6.5, NS = "http://www.w3.org/2000/svg", players = [];
let stage3d = null;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const el = (tag, at, up) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(at)) e.setAttribute(k, v); up?.appendChild(e); return e; };
const time = (s) => (s >= 86400 ? `${Math.round(s / 86400)} days` : s >= 3600 ? `${Math.round(s / 360) / 10} h` : s >= 60 ? `${Math.round(s / 6) / 10} min` : `${Math.round(s)} s`);

const icon = (d) => `<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const solid = (d) => `<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="${d}" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>`;
const SHAPES = { play: solid("M8 5l11 7-11 7z"), pause: solid("M7 5h3v14H7zM14 5h3v14h-3z"), again: icon("M5 12a7 7 0 1 0 2.2-5.1M6 3v5h5") };

function webgl() {
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

class Player {
  constructor(host, tut, { paper = null, bare = false, top = 0 } = {}) {
    this.paper = paper; this.bare = bare; this.top = top; this.drag = { yaw: 0, tilt: 0 }; this.t = tut; this.i = 0; this.p = 0; this.plays = 0; this.playing = !calm && !paper; this.host = host; this.last = null;
    host.classList.add("tut");
    host.innerHTML = `
      <div class="tut-head"><div class="tut-kind"></div><h2></h2><p class="tut-intro"></p></div>
      <div class="tut-safety" hidden></div>
      <div class="tut-count" aria-hidden="true"></div>
      <div class="tut-stage" tabindex="0" role="group" aria-label="The step in 3D. Space plays and pauses, the arrow keys change the step."><canvas></canvas><svg aria-hidden="true"></svg><div class="tut-load">Setting the scene…</div><div class="tut-words">Not drawn: follow the words for this step</div></div>
      <div class="tut-caption" aria-live="polite"><div class="tut-n"></div><div class="tut-say"></div><div class="tut-tip"></div></div>
      <div class="tut-controls">
        <button class="prev" title="Previous step" aria-label="Previous step">${icon("M15 5l-7 7 7 7")}</button><button class="play"></button>
        <button class="next" title="Next step" aria-label="Next step">${icon("M9 5l7 7-7 7")}</button><div class="tut-dots"></div>
      </div>
      <div class="tut-foot"></div>`;
    const q = (this.q = (s) => host.querySelector(s));
    q(".tut-kind").textContent = { cooking: "Recipe", repair: "Repair", craft: "Craft" }[tut.kind] || "How to";
    q("h2").textContent = tut.title; q(".tut-intro").textContent = tut.intro || "";
    if (tut.safety?.length) {
      const sf = q(".tut-safety"), ul = document.createElement("ul"); sf.hidden = false; sf.innerHTML = "<b>Before you start</b>";
      for (const s of tut.safety) { const li = document.createElement("li"); li.textContent = s; ul.appendChild(li); }
      sf.appendChild(ul);
    }
    if (tut.live) {
      const a = document.createElement("a"); a.href = `/cook?recipe=${encodeURIComponent(tut.live)}`;
      a.className = "live"; a.textContent = "Follow it live on your camera"; q(".tut-foot").appendChild(a);
    }
    if (tut.source === "model") {
      const n = document.createElement("span"); n.className = "note";
      n.textContent = `Written by a language model${tut.plain ? "" : ", and drawn from its words"}: check each step against your own situation.`; q(".tut-foot").appendChild(n);
    }
    this.canvas = q("canvas"); this.ctx = this.canvas.getContext("2d"); this.svg = q("svg");
    this.dots = tut.steps.map((s, k) => {
      const b = document.createElement("button"); b.className = "dot"; b.title = `Step ${k + 1}: ${s.say}`; b.setAttribute("aria-label", b.title);
      b.onclick = () => this.go(k); q(".tut-dots").appendChild(b); return b;
    });
    q(".prev").onclick = () => this.go(this.i - 1);
    q(".next").onclick = () => this.go(this.i + 1);
    q(".play").onclick = () => (this.playing ? this.pause() : this.play());
    if (paper) this.turns(q(".tut-stage")); else q(".tut-stage").onclick = q(".play").onclick;
    q(".tut-stage").onkeydown = (e) => { const f = { ArrowLeft: () => this.go(this.i - 1), ArrowRight: () => this.go(this.i + 1), " ": () => (this.playing ? this.pause() : this.play()) }[e.key]; if (f) { e.preventDefault(); f(); } };
    players.forEach((o) => o.pause()); players.push(this);
    if (tut.plain) { this.list(); this.ready = Promise.resolve(); return; }          // too little of it can be drawn
    this.button(); this.go(0); if (paper) this.cover();
    new IntersectionObserver(([e]) => { this.seen = e.isIntersecting; }).observe(q(".tut-stage"));
    new ResizeObserver(() => this.stage && !this.playing && this.draw()).observe(q(".tut-stage"));
    this.ready = this.load();
  }

  // the first thing you see: what it is and what to mind, in front of a moment from the middle
  cover() {
    const s = this.t.steps, k = Math.max(0, s.findIndex((x, j) => j >= Math.floor(s.length * 0.45) && !x.words)); this.shown = { i: k, p: 0.55 }; this.host.classList.add("cover"); if (this.bare) return;
    const b = document.createElement("button"); b.className = "start"; b.innerHTML = `${SHAPES.play}Start, ${this.t.steps.length} steps`; b.onclick = () => { this.play(); this.q(".tut-stage").focus({ preventScroll: true }); };
    const box = document.createElement("div"); box.className = "tut-open"; this.q(".tut-head").after(box); box.append(this.q(".tut-head"), this.q(".tut-safety"), b);
  }
  // dragging looks round it; a tap plays and pauses
  turns(box) {
    let from = null, far = 0;
    box.addEventListener("pointerdown", (e) => { box.setPointerCapture(e.pointerId); from = { x: e.clientX, y: e.clientY, ...this.drag }; far = 0; });
    box.addEventListener("pointermove", (e) => { if (!from) return; const x = e.clientX - from.x, y = e.clientY - from.y; far = Math.max(far, Math.hypot(x, y)); if (far < 6) return; this.drag = { yaw: clamp(from.yaw - x * 0.22, -70, 70), tilt: clamp(from.tilt + (e.pointerType === "mouse" ? y * 0.16 : 0), -30, 45) }; if (!this.playing && this.stage) this.draw(); });
    box.addEventListener("pointerup", () => { if (from && far < 6) (this.playing ? this.pause() : this.play()); from = null; }); box.addEventListener("pointercancel", () => { from = null; });
  }

  async load() {
    try {
      if (!webgl()) throw new Error("no WebGL");
      stage3d ??= import("./tut/stage.js");
      const { Stage } = await stage3d;
      this.stage = await Stage.create(this.t, this.paper);
      this.q(".tut-load").remove(); this.draw(); requestAnimationFrame((n) => this.frame(n));
    } catch (e) {                                    // words still work without a picture
      console.error(e); this.list();
    }
  }
  list() {
    this.playing = false; this.host.classList.remove("cover"); this.host.classList.add("read"); this.q(".start")?.remove(); this.q(".tut-count").remove(); const list = document.createElement("ol"); list.className = "tut-list";
    for (const s of this.t.steps) { const li = document.createElement("li"); li.textContent = s.say; if (s.tip) { const t = document.createElement("div"); t.className = "tut-tip"; t.textContent = s.tip; li.appendChild(t); } list.appendChild(li); }
    this.q(".tut-stage").replaceWith(list); this.q(".tut-controls").remove(); this.q(".tut-caption").remove();
  }

  go(k) {
    const n = this.t.steps.length; this.i = clamp(k, 0, n - 1); this.p = 0; this.plays = 0; this.last = null; this.done = false; this.shown = null; this.host.classList.remove("cover", "done"); this.q(".tut-count").textContent = this.i + 1;
    const st = this.t.steps[this.i];
    this.q(".tut-n").textContent = `Step ${this.i + 1} of ${n}`; this.q(".tut-say").textContent = st.say; this.q(".tut-tip").textContent = st.tip || "";
    this.q(".tut-stage").classList.toggle("words", !!st.words);
    this.dots.forEach((d, j) => { d.className = "dot" + (j < this.i ? " done" : j === this.i ? " on" : ""); if (this.paper) d.setAttribute("aria-current", j === this.i ? "step" : "false"); });
    const say = this.q(".tut-caption"); say.classList.remove("new"); if (!calm) { void say.offsetWidth; say.classList.add("new"); }
    if (!this.playing) { this.p = 0.6; if (this.stage) this.draw(); }        // paused: show the step in the middle of its action
  }
  button() { const b = this.q(".play"); b.innerHTML = SHAPES[this.playing ? "pause" : this.done ? "again" : "play"]; b.title = this.playing ? "Pause" : this.done ? "Watch again" : "Play"; b.setAttribute("aria-label", b.title); }
  pause() { this.playing = false; if (this.q(".play")) this.button(); }
  play() { players.forEach((o) => o !== this && o.pause()); this.playing = true; if (this.done || this.shown) this.go(0); this.last = null; this.button(); }

  frame(now) {
    if (!this.host.isConnected) { players.splice(players.indexOf(this), 1); this.stage.dispose(); return; }       // its page has been turned
    requestAnimationFrame((n) => this.frame(n));
    if (!this.playing || this.seen === false) { this.last = null; return; }
    const dt = this.last === null ? 0 : Math.min(0.25, (now - this.last) / 1000); this.last = now;
    this.slow = (this.slow ?? 0.03) * 0.95 + (dt || 0.03) * 0.05;              // a slow computer gets fewer pixels, not a slideshow
    this.p += dt / SECONDS;
    if (this.p >= 1) {
      this.p = 0; this.plays += 1;
      if (this.plays >= TutorialPlayer.loops) {
        if (this.i < this.t.steps.length - 1) this.go(this.i + 1);
        else { this.p = 0.97; this.done = true; this.pause(); this.host.classList.add("done"); this.q(".tut-n").textContent = "Done"; if (this.paper) this.q(".tut-count").textContent = "Done"; }
      }
    }
    this.draw();
  }

  draw() {
    const box = this.q(".tut-stage"), w = box.clientWidth, h = this.paper ? box.clientHeight : Math.round((w * 9) / 16); if (!w || !h) return;
    const dpr = Math.min(this.slow > 0.06 ? 1 : 2, devicePixelRatio || 1, Math.sqrt(3.2e6 / (w * h))), c = this.canvas, wide = !this.bare && !matchMedia(STACKED).matches;
    if (this.paper) Object.assign(this.stage.look, { ...this.drag, ...(wide ? { x: 0.3, y: -0.03, zoom: this.shown ? 0.7 : 0.84 } : { x: 0, y: this.bare ? (-1.35 * this.top) / h : 0, zoom: this.shown && !this.bare ? 0.85 : 1 - (0.6 * this.top) / h }) });
    const at = this.shown ?? this; this.stage.draw(at.i, at.p); const pic = this.stage.render(w, h, dpr);
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    this.ctx.clearRect(0, 0, c.width, c.height); this.ctx.drawImage(pic, 0, 0, c.width, c.height); if (this.shown) this.svg.replaceChildren(); else this.overlay(w, h, wide);
  }

  // names with a line to the thing they name, a clock for waiting, a tick when it is done
  overlay(w, h, wide) {
    const S = this.svg, k = clamp(w / 800, this.paper ? 0.8 : 0.62, this.paper ? 1 : 1.15), text = this.paper && wide ? this.q(".tut-caption").getBoundingClientRect() : null, own = text && this.q(".tut-stage").getBoundingClientRect(); S.replaceChildren(); S.setAttribute("viewBox", `0 0 ${w} ${h}`);
    const fs = 17 * k, boxes = [], top = text ? 62 : this.top + 8;        // on a sheet the menu is above
    for (const [i, l] of this.stage.labels.entries()) {
      const v = this.stage.project(l.v), x = v.x * w, y = v.y * h; if (!v.ok || x < 4 || y < top - 4 || x > w - 4 || y > h - 4) continue;
      const tw = l.text.length * fs * 0.56 + 20 * k, th = fs * 1.75, right = i > 0;     // what is worked on: left; the tool: right
      let bx = clamp(x + (right ? 70 : -70) * k - (right ? 0 : tw), 8, w - tw - 8), by = clamp(y - (right ? 66 : 92) * k, top, h - th - 8);
      for (const b of boxes) if (bx < b.x + b.w + 6 && bx + tw > b.x - 6 && by < b.y + th + 6 && by + th > b.y - 6) by = b.y > h / 2 ? b.y - th - 8 : b.y + th + 8;
      if (text && by < text.bottom - own.top + 12 && bx < text.right - own.left + 12) bx = Math.min(w - tw - 8, text.right - own.left + 12);
      boxes.push({ x: bx, y: by, w: tw });
      const ex = clamp(x, bx + 10, bx + tw - 10), ey = by + th < y ? by + th : by > y ? by : by + th / 2;
      el("path", { d: `M${ex},${ey} L${x},${y}`, class: "lead back" }, S); el("path", { d: `M${ex},${ey} L${x},${y}`, class: "lead" }, S); el("circle", { cx: x, cy: y, r: 4 * k, class: "pin" }, S);
      el("rect", { x: bx, y: by, width: tw, height: th, rx: th / 2, class: right ? "tag tool" : "tag" }, S);
      el("text", { x: bx + tw / 2, y: by + th * 0.68, "font-size": fs, class: right ? "name tool" : "name" }, S).textContent = l.text;
    }
    const T = this.stage.timer, R = 34 * k, cx = w - R - (this.paper && wide ? w * 0.05 : 18 * k), cy = R + (this.paper && wide ? 90 : this.top + 18 * k);
    if (T) {
      const c = 2 * Math.PI * R; el("circle", { cx, cy, r: R + 7 * k, class: "clock" }, S); el("circle", { cx, cy, r: R, class: "track", "stroke-width": 6 * k }, S);
      el("circle", { cx, cy, r: R, class: "left", "stroke-width": 6 * k, "stroke-dasharray": `${c * (1 - T.k)} ${c}`, transform: `rotate(-90 ${cx} ${cy})` }, S);
      el("text", { x: cx, y: cy + 5 * k, "font-size": 15 * k, class: "secs" }, S).textContent = T.s ? time(T.s * (1 - T.k)) : "wait";
    }
    if (this.stage.tick > 0.01) { const g = el("g", { transform: `translate(${cx} ${cy}) scale(${k * this.stage.tick})` }, S); el("circle", { r: 32, class: "ok" }, g); el("path", { d: "M-14,1 L-4,12 L15,-11", class: "tick" }, g); }
  }
}

export const TutorialPlayer = { create: (host, tut, how) => new Player(host, tut, how), players, loops: 2 };   // loops: plays of each step
