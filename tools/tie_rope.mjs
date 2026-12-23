// Ties the bowline in web/tut/bowline.js: a rope of fixed length and thickness, moved only by hands that hold it at a few
// places, on a table and round a post. It is position-based: every step pushes touching parts apart, puts every bit back to its
// length and keeps bends no sharper than the rope allows. The page plays the result; tools/check_knots.mjs checks it.
//
//   node tools/tie_rope.mjs [out.js]          under half a minute
import { writeFileSync } from "node:fs";
import { add, blend, clamp, cut, dense, dot, ease, even, len, lengthOf, lerp, sub } from "../web/tut/lines.js";

const R = 0.45, DS = 0.5, BEND = 1.75 * R, FLOOR = R, POST = { x: 0, s: -12.5, r: 2.4 + R };          // cm; s runs up the picture, away from you
const P = (x, s, y = FLOOR) => [x, y, -s], STIFF = 0.6, SKIP = Math.ceil((4 * R) / DS);

function run(p, { steps = 400, shoot = 20, it = 30, fall = 0.012, guide, pull, soft = STIFF }) {
  const n = p.length, shots = [], first = p.slice(0, 4).map((q) => [...q]), was = p.map((q) => [...q]);
  for (let s = 0; s < steps; s++) {
    const k = (s + 1) / steps, held = new Map(), stiff = lerp(STIFF, soft, ease(k * 3)); if (guide) guide(k).forEach(([i, q, w = 1]) => held.set(i, [q, w]));
    for (let i = 0; i < n; i++) { const v = sub(p[i], was[i]), l = len(v), c = 0.55 * (l > 0.07 ? 0.07 / l : 1); was[i] = [...p[i]]; p[i] = add(p[i], v, p[i][1] < FLOOR + 0.05 ? c * 0.6 : c); p[i][1] -= fall; }
    if (pull) for (let i = 0; i < 4; i++) held.set(i, [add(first[i], [0, 0, -1], pull * ease((k - 0.12) / 0.7)), 1]);
    const near = []; for (let i = 0; i < n - 1; i++) for (let j = i + SKIP; j < n - 1; j++) { const d = sub(p[i], p[j]); if (dot(d, d) < (2 * R + 1.5) ** 2) near.push([i, j]); }
    for (let t = 0; t < it; t++) {
      for (const g of t % 3 ? [] : [1, 2, 4]) { const c = p.map((q, i) => (i >= 2 * g && i < n - 2 * g ? q.map((x, j) => (p[i - 2 * g][j] - 4 * p[i - g][j] + 6 * x - 4 * p[i + g][j] + p[i + 2 * g][j]) / 16) : null)); c.forEach((d, i) => { if (d) p[i] = add(p[i], d, g < 2 ? -STIFF : -stiff); }); }          // it resists being bent
      const push = (a, b, want, less) => { const d = sub(p[b], p[a]), l = len(d) || 1e-9; if (less && l >= want) return; const e = (l - want) / l / 2; for (let j = 0; j < 3; j++) { p[a][j] += d[j] * e; p[b][j] -= d[j] * e; } };
      if (t % 2) for (let i = n - 1; i > 0; i--) push(i - 1, i, DS); else for (let i = 1; i < n; i++) push(i - 1, i, DS);          // both ways, so that a pull runs the whole length
      for (const g of [2, 4]) { const a = (g * DS) / BEND / 2, m = g * DS * Math.min(0.985, Math.sin(Math.min(a, 1.4)) / Math.min(a, 1.4)); for (let i = g; i < n; i++) push(i - g, i, m, true); }
      for (const g of [2, 4, 8]) for (let i = n - 10; i < n; i++) push(i - g, i, g * DS * 0.992, true);          // the end is taped, so it stays straight
      for (const [i, j] of near) {
        const d1 = sub(p[i + 1], p[i]), d2 = sub(p[j + 1], p[j]), r = sub(p[i], p[j]), a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r), c = dot(d1, r), b = dot(d1, d2), D = a * e - b * b; let u = D > 1e-9 ? clamp((b * f - c * e) / D) : 0, v = (b * u + f) / e; if (v < 0) { v = 0; u = clamp(-c / a); } else if (v > 1) { v = 1; u = clamp((b - c) / a); }
        const w = sub(add(p[i], d1, u), add(p[j], d2, v)), l = len(w); if (l >= 2 * R || l < 1e-6) continue; const z = (2 * R - l) / l / 2;
        for (let q = 0; q < 3; q++) { p[i][q] += w[q] * z * (1 - u); p[i + 1][q] += w[q] * z * u; p[j][q] -= w[q] * z * (1 - v); p[j + 1][q] -= w[q] * z * v; }
      }
      for (const q of p) { if (q[1] < FLOOR) q[1] = FLOOR; const x = q[0] - POST.x, z = -q[2] - POST.s, l = Math.hypot(x, z); if (l < POST.r && q[1] < 9) { q[0] = POST.x + (x * POST.r) / l; q[2] = -(POST.s + (z * POST.r) / l); } }
      for (const [i, [q, w]] of held) p[i] = p[i].map((x, j) => lerp(x, q[j], w));
    }
    if ((s + 1) % (steps / shoot) === 0) shots.push(p.map((q) => [...q]));
  }
  return shots;
}

const start = dense([P(0, 27), P(0, 20), P(-0.3, 13), P(-1.2, 7), P(-2.6, 1), P(-3.4, -5), P(-3.4, -10), P(-2.6, -14.4), P(0, -16), P(2.8, -14.6), P(7, -13.4), P(14, -13), P(21, -10.4), P(25, -4.6), P(25, 2.6), P(21.6, 8.4), P(15.6, 10.4), P(11.4, 8), P(10, 4.4)]);
const N = Math.floor(lengthOf(start) / DS) + 1, p = even(start, (N - 1) * DS, N), at = (cm) => Math.round(cm / DS), END = N - 1, p0 = p.map((q) => [...q]), stages = {};
const go = (name, o) => { stages[name] = run(p, o); }, STEP = 0.025;

// a bit of the rope led by the hands through given shapes; what is not held follows
const lead = (from, shapes, k0 = 0, k1 = 1) => {
  const a = p.slice(from).map((q) => [...q]), m = Math.min(...shapes.map((c) => Math.floor(lengthOf(dense(c)) / DS))), keys = [a.slice(0, m + 1), ...shapes.map((c) => even(dense([p[from], ...c.slice(1)]), m * DS, m + 1))], n = keys.length - 1;
  return (k) => { const x = clamp((k - k0) / (k1 - k0)) * n, i = Math.min(n - 1, Math.floor(x)); return blend(keys[i], keys[i + 1], ease(x - i)).map((q, j) => [from + j, q]); };
};
// the tip and the bit behind it follow a track, nose first
const nose = (way, from = 0, to = 1, grip = 4) => { const back = p.slice(END - 12).map((q) => [...q]), d = dense([...back.filter((_, i) => i % 4 === 0), ...way]), L = lengthOf(d), l0 = 12 * DS; return (k) => { const g = lerp(l0, L, ease(clamp((k - from) / (to - from)))); return Array.from({ length: grip }, (_, j) => { const c = cut(d, g - j * DS); return [END - j, c[c.length - 1]]; }); }; };

const both = (...g) => (k) => g.flatMap((f) => f(k)), drag = (x, y) => { const e = [0, 1, 2, 3].map((i) => [...p[END - i]]); return (k) => e.map((q, i) => [END - i, add(q, P(x, y, 0), ease(k))]); };

// 1  a small loop in the standing part: the part that goes on to the post is lifted, turned over and laid down across the top
const coil = [P(-0.3, 13), P(-0.5, 9, 0.6), P(-1.5, 5.6, 1), P(-1.6, 3.8, 1.1), P(0, 3, 1.1), P(1.8, 2.7, 1.8), P(2.5, 2.4, 3.6), P(1.7, 2, 5.4), P(0, 1.7, 6.1), P(-1.7, 1.4, 5.4), P(-2.8, 0.7, 3.8), P(-3.3, -1.4, 2)];
const hole = (y) => [P(-0.3, 13), P(-0.5, 8.6, 0.6 + y / 2), P(-1.5, 4.8, 0.7 + y), P(-2.4, 1.6, 0.7 + y), P(-2.2, -0.9, 0.7 + y), P(-0.2, -2.5, 0.7 + y), P(2.0, -1.4, 0.8 + y), P(2.6, 0.7, 0.9 + y), P(1.2, 2.8, 1.9 + y), P(-1.5, 3.7, 2.2 + y), P(-3.5, 2.6, 1.2 + y * 0.8), P(-4.5, 0, 0.5 + y * 0.5)];
const A = p.findIndex((q) => -q[2] < 13);
go("hole", { steps: 960, it: 60, guide: both(lead(A, [coil, hole(0)]), drag(-2.6, -4.4)) });
const HIGH = 2.4, M = Math.floor(lengthOf(dense(hole(0))) / DS), raise = (k) => even(dense([p[A], ...hole(HIGH * ease(k / 0.2)).slice(1)]), M * DS, M + 1).map((q, j) => [A + j, q]), held = () => raise(1);
// 2  the end comes up through it from below,  3  goes round behind the standing part,  4  and back down through it
go("up", { steps: 960, shoot: 32, guide: both(raise, nose([P(5.0, -2.6, 1.0), P(3.0, -3.6, 1.4), P(1.5, -2.6, 1.9), P(0.9, -0.4, 3.4), P(1, 2.2, 6), P(1.6, 4.6, 7)], 0.08)) });
go("round", { steps: 960, shoot: 24, guide: both(held, nose([P(2.2, 6.6, 5), P(1.4, 7.8, 2), P(-0.6, 7.9, 0.9), P(-3, 7.2, 1.6), P(-3.8, 6, 4), P(-3, 5.0, 6)])) });
go("down", { steps: 960, shoot: 24, guide: both(held, nose([P(-1.6, 3.8, 6.4), P(-0.6, 2.2, 5.8), P(-0.5, 0.4, 3.8), P(-0.5, -2.2, 1.8), P(-0.8, -4.6, 0.8), P(-1, -7.6, 0.5)])) });
// 5  pulled tight: the standing part one way, the end and the loop the other
go("done", { steps: 1200, shoot: 48, pull: 16, soft: 0.03, guide: both((k) => held().map(([i, q]) => [i, q, k < 0.3 ? (1 - ease(k / 0.3)) ** 3 * 0.5 : 0]).filter((x) => x[2] > 1e-4), nose([P(-1.1, -9.4, 0.45)], 0.1, 0.8, 3)) });
const out = process.argv[2] || new URL("../web/tut/bowline.js", import.meta.url).pathname, shots = [p0, ...Object.values(stages).flat()];
if (out.endsWith(".json")) writeFileSync(out, JSON.stringify({ X: p0, shots: shots.slice(1) }));
else {                                                             // every centimetre of the rope: where it starts, then how far each point moves from one moment to the next, in STEPs
  const flat = shots.map((q) => q.filter((_, i) => i % 2 === 0).flat()), at = flat[0].map(() => 0), bytes = [];
  flat.forEach((q, s) => { if (!s) for (let j = 0; j < q.length; j++) { const v = Math.round(q[j] / STEP); at[j] = v; bytes.push(v & 255, (v >> 8) & 255); } else for (let j = 0; j < q.length; j++) { const d = Math.round(q[j] / STEP) - at[j]; if (Math.abs(d) > 127) throw new Error("moves too far between two moments"); at[j] += d; bytes.push(d & 255); } });
  writeFileSync(out, `// Made by tools/tie_rope.mjs, a simulated rope being tied: do not edit. ${shots.length} moments of ${Math.ceil(N / 2)} points.\nexport const LEN = ${(N - 1) * DS}, POINTS = ${N}, STEP = ${STEP}, RADIUS = ${R}, STAGES = ${JSON.stringify(Object.fromEntries(Object.entries(stages).map(([s, l]) => [s, l.length])))};\nexport const DATA = "${Buffer.from(bytes).toString("base64")}";\n`);
}
