// A sheet of paper to write on: strokes in page coordinates (1000 wide), handed over as a flat page once the pen rests.
"use strict";

// One person's digits and signs, as strokes. Up to down 0..1, across in the same unit; [width, stroke, stroke, ...].
const HAND = {
  "0": [0.62, [[.36, .02], [.12, .16], [.05, .52], [.16, .9], [.36, .98], [.56, .82], [.6, .44], [.5, .1], [.34, .02]]],
  "1": [0.2, [[.12, .02], [.11, .5], [.1, .98]]],
  "2": [0.62, [[.08, .22], [.2, .04], [.42, .03], [.54, .2], [.46, .46], [.24, .74], [.05, .96], [.3, .93], [.6, .96]]],
  "3": [0.58, [[.08, .1], [.3, .01], [.5, .14], [.44, .36], [.24, .47], [.48, .56], [.55, .78], [.36, .97], [.06, .9]]],
  "4": [0.62, [[.36, .02], [.2, .36], [.04, .64], [.3, .63], [.6, .62]], [[.45, .34], [.43, .66], [.42, .99]]],
  "5": [0.58, [[.14, .04], [.12, .24], [.1, .44], [.32, .38], [.53, .56], [.5, .84], [.28, .98], [.05, .9]], [[.14, .04], [.34, .04], [.54, .02]]],
  "6": [0.58, [[.46, .02], [.22, .2], [.07, .56], [.12, .88], [.32, .98], [.52, .84], [.5, .6], [.3, .5], [.1, .66]]],
  "7": [0.58, [[.05, .06], [.3, .05], [.55, .04], [.4, .4], [.26, .7], [.2, .99]]],
  "8": [0.58, [[.48, .14], [.28, .01], [.1, .16], [.2, .4], [.42, .56], [.54, .8], [.32, .98], [.08, .84], [.16, .6], [.4, .42], [.5, .2], [.44, .1]]],
  "9": [0.56, [[.5, .2], [.3, .03], [.09, .18], [.12, .42], [.34, .46], [.49, .26], [.5, .16], [.48, .56], [.42, .99]]],
  "x": [0.56, [[.05, .42], [.18, .5], [.32, .76], [.52, .97]], [[.52, .42], [.34, .62], [.2, .82], [.04, .98]]],
  "+": [0.56, [[.28, .34], [.28, .6], [.27, .84]], [[.04, .59], [.28, .58], [.52, .58]]],
  "-": [0.5, [[.04, .6], [.26, .59], [.46, .59]]],
  "=": [0.56, [[.04, .48], [.28, .47], [.52, .47]], [[.04, .7], [.28, .7], [.53, .69]]],
};
const EXAMPLES = [["3x + 5 = 20", "3x = 25", "x = 5"], ["2x + 3 = 11", "2x = 8"], ["5x - 4 = 2x + 8", "3x - 4 = 8", "3x = 12", "x = 4"], ["4x - 7 = 9", "4x = 2"]];

// A smooth line through a stroke's points.
function curve(pts, step = 0.18) {
  const out = [], at = (i) => pts[Math.max(0, Math.min(pts.length - 1, i))];
  for (let i = 0; i < pts.length - 1; i++) for (let t = 0; t < 1; t += step) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    out.push([0, 1].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3)));
  }
  out.push(pts[pts.length - 1]);
  return out;
}

// A line of working in that hand, on the page: strokes in page coordinates. No two letters come out quite the same.
function handwrite(text, x, y, size, random = Math.random) {
  const out = [], j = (a) => (random() - 0.5) * a;
  for (const ch of text) {
    if (!HAND[ch]) { x += size * 0.22; continue; }
    const [w, ...strokes] = HAND[ch], k = size * (1 + j(0.08)), lean = j(0.08), dy = j(size * 0.05);
    for (const s of strokes) out.push(curve(s.map(([a, b]) => [x + (a - (b - 0.5) * lean + j(0.02)) * k, y + dy + (b + j(0.02)) * k])));
    x += (w + 0.16) * size;
  }
  return out;
}

class Pad {
  static W = 1000; static H = 1414; static PEN = 5; static REST = 650;       // ms without the pen before the page is read

  constructor(canvas, onpage) {
    Object.assign(this, { canvas, onpage, strokes: [], now: null, timer: 0, shown: -1, playing: 0 });
    canvas.addEventListener("pointerdown", (e) => {
      if (e.button) return;
      this.playing++;                                                       // your own pen ends an example
      try { canvas.setPointerCapture(e.pointerId); } catch { /* the pen is already up again */ }
      clearTimeout(this.timer); this.now = { id: e.pointerId, pts: [this.at(e)] }; this.strokes.push(this.now.pts); this.draw();
    });
    canvas.addEventListener("pointermove", (e) => {
      if (this.now?.id !== e.pointerId) return;
      for (const q of e.getCoalescedEvents?.() ?? [e]) this.now.pts.push(this.at(q));
      this.draw();
    });
    for (const t of ["pointerup", "pointercancel"]) canvas.addEventListener(t, (e) => { if (this.now?.id === e.pointerId) { this.now = null; this.rest(); } });
    addEventListener("resize", () => this.fit());
  }

  start() { this.fit(); this.rest(0); }
  stop() { this.playing++; clearTimeout(this.timer); }
  undo() { this.playing++; this.strokes.pop(); this.draw(); this.rest(0); }
  clear() { this.playing++; this.strokes = []; this.draw(); this.rest(0); }
  rest(ms = Pad.REST) { clearTimeout(this.timer); this.timer = setTimeout(() => this.onpage(this.page()), ms); }

  at(e) { const b = this.canvas.getBoundingClientRect(), k = Pad.W / b.width; return [(e.clientX - b.left) * k, (e.clientY - b.top) * k]; }

  // As wide as the screen allows; what doesn't fit below is paper out of sight.
  fit() {
    const bar = document.getElementById("bar"), room = innerHeight - 60 - (bar?.offsetHeight || 60) - 36;
    const w = Math.min(innerWidth - 24, 860, Math.max(320, room * 1.9)), h = Math.min(room, (w * Pad.H) / Pad.W), d = devicePixelRatio || 1;
    Object.assign(this.canvas.style, { width: w + "px", height: h + "px" });
    this.canvas.width = Math.round(w * d); this.canvas.height = Math.round(h * d);
    this.draw();
  }

  paint(x, ruled) {
    x.fillStyle = "#fdfcf8"; x.fillRect(0, 0, Pad.W, Pad.H);
    if (ruled) { x.fillStyle = "#c9d8ee"; for (let y = 150; y < Pad.H; y += 110) x.fillRect(0, y, Pad.W, 1.5); }
    x.strokeStyle = x.fillStyle = "#1d2b53"; x.lineWidth = Pad.PEN; x.lineCap = x.lineJoin = "round";
    for (const s of this.strokes) {
      x.beginPath(); x.moveTo(...s[0]);
      if (s.length < 3) x.lineTo(s[s.length - 1][0] + 0.1, s[s.length - 1][1]);
      else for (let i = 1; i < s.length; i++) x.quadraticCurveTo(...s[i - 1], (s[i - 1][0] + s[i][0]) / 2, (s[i - 1][1] + s[i][1]) / 2);
      x.stroke();
    }
  }

  draw() { const x = this.canvas.getContext("2d"), k = this.canvas.width / Pad.W; x.setTransform(k, 0, 0, k, 0, 0); this.paint(x, true); }
  page() { const c = document.createElement("canvas"); c.width = Pad.W; c.height = Pad.H; this.paint(c.getContext("2d"), false); return c; }

  // Writes one of the examples on the page, at the speed of a quick hand.
  async example(i = this.shown + 1) {
    this.clear(); clearTimeout(this.timer);
    const run = this.playing; this.shown = i % EXAMPLES.length;
    for (const [n, text] of EXAMPLES[this.shown].entries()) {
      for (const s of handwrite(text, 90, 66 + n * 110, 76)) {
        const pts = []; this.strokes.push(pts);
        for (const [q, p] of s.entries()) { pts.push(p); if (q % 4 === 3) { this.draw(); await new Promise((r) => setTimeout(r, 14)); if (run !== this.playing) return; } }
        this.draw(); await new Promise((r) => setTimeout(r, 30)); if (run !== this.playing) return;
      }
      this.rest(0);
      await new Promise((r) => setTimeout(r, 1100)); if (run !== this.playing) return;
    }
  }
}
window.Pad = Pad;
