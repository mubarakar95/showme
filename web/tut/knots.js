// Knots, worked out exactly. A cord or a tie is a line of fixed length that starts where it is fastened. Each stage of
// a knot is written down as the way that line runs, over and under, in cm; between two stages it
//   blend   swings over: every bit keeps its length and turns from its old direction to its new one,
//   thread  is pulled through along the way it will lie, tip first, taking up its slack behind it, or
//   pull    tightens: the same way, with smaller numbers.
// So a cord never stretches, and tools/check_knots.mjs can prove the rest: that it never passes through itself or the other
// one at any moment, and that what comes out is the knot it is called (from its Jones polynomial). Nothing here draws.
//
//   frame(knot, from, to, k)   {strands: {id: {p: [[x, y, z]], n: [[x, y, z]] | null, cap: [width]}}, hands: {left, right}}

import { RAD, add, blend, clamp, cross, cut, dense, dot, ease, even, FREE, len, lengthOf, lerp, mix, nb, part, slack, sub, through, unit } from "./lines.js";
import { BOWLINE } from "./knots-more.js";
import { TIE } from "./knots-ties.js";
import { WINDSOR } from "./windsor.js";
import { BOWTIE } from "./bowtie.js";

// ------------------------------------------------------------ a shoelace bow
// The shoe's last pair of holes is at x = -2.2 and 2.2. y is up from the shoe, z towards whoever wears it. "left" is the
// lace that starts on the left, "right" the other. LACE is its radius.
export const LACE = 0.2;
const LEN = 42, NP = 211, HOLE = 2.2;
// First half knot: the two laces wind round one another, one and a half turns, along x.
//   a   half its length;  rl, rr   how far the left and right lace are from its axis;  c   its middle
const TIGHT = { a: 1.15, rl: 0.24, rr: 0.24, c: [0, 0.32, 0] }, LOOSE = { a: 1.9, rl: 0.15, rr: 1.25, c: [-0.5, 1.7, 1.4] };
const params = (p, q, k) => Object.fromEntries(Object.keys(p).map((x) => [x, Array.isArray(p[x]) ? mix(p[x], q[x], k) : lerp(p[x], q[x], k)]));
const wind = (h, id, from, to) => {                             // degrees along the winding, from where that lace comes in
  const out = [], s = id === "left" ? 1 : -1, r = id === "left" ? h.rl : h.rr;
  for (let d = from; d <= to + 1e-6; d += 45) { const w = (id === "left" ? d : 540 - d) * RAD; out.push([h.c[0] + h.a * s * (d / 270 - 1), h.c[1] - s * r * Math.sin(w), h.c[2] - s * r * Math.cos(w)]); }
  return out;
};
const eyelet = (id) => { const s = id === "left" ? -1 : 1; return [[s * HOLE, -0.35, -0.25], [s * HOLE, 0.1, -0.25]]; };
const side = (id) => (id === "left" ? 1 : -1);                  // where a lace ends up: the left one on the right
const REST = { left: [[-3.2, 0.5, 0.3], [-5.2, -1.6, 1.4], [-6.6, -5.2, 2.6], [-8.6, -7.2, 4.6], [-12, -7.6, 8], [-16, -7.6, 13]], right: [[3.2, 0.5, 0.3], [5.2, -1.6, 1.4], [6.6, -5.2, 2.8], [8.8, -7.2, 5], [11.6, -7.6, 9], [14, -7.6, 15]] };
const fall = (id, y = 0) => { const s = side(id); return [[s * 2.1, 0.45 + y, 0.5], [s * 4.2, 0.2 + y, 1.4], [s * 6.2, -2.6, 2.8], [s * 7.4, -6.2, 4.4], [s * 9.4, -7.6, 7], [s * 12.5, -7.6, 12]]; };
const out1 = (id) => { const s = side(id); return [[s * 3.4, 2.0, 3.0], [s * 7, 2.6, 4.6], [s * 14, 2.6, 6.8], [s * 26, 2.2, 10], [s * 44, 1.8, 15]]; };          // held out to the side

// Second half knot, round the neck of the loop. u runs along the neck to the loop; lean 90 is a loop standing up, 0 lying to the left.
// face 90 turns the loop's flat side to the front, 0 lays it flat.
//   a   half its length;  v, w   how far out the wrapping lace runs, across and along z;  o   half the gap between the two sides of a loop
const UP2 = { a: 1.25, v: 1.15, w: 1.15, o: 0.24, c: [0, 3.1, 0.7], lean: 90, face: 90 }, FLAT2 = { a: 0.62, v: 0.47, w: 0.68, o: 0.21, c: [0, 1.15, 0.95], lean: 0, face: 0 };
const axes = (h) => { const c = Math.cos(h.lean * RAD), s = Math.sin(h.lean * RAD); return { U: [-c, s, 0], W: [s, c, 0] }; };
const put = (h, u, v, w) => { const { U, W } = axes(h); return add(add([h.c[0], h.c[1], h.c[2] + w], U, u), W, v); };
const lap = (h, d, off = 0) => put(h, h.a * (1 - d / 270) + off - (d > 270 ? 0.12 : 0), h.v * Math.sin(d * RAD), -h.w * Math.cos(d * RAD));          // d degrees round the neck
// the left lace: out of the first knot on the right, up into a loop and back down
function loop1(h, flat, size = 1) {
  const o = h.o, fc = Math.cos(h.face * RAD), fs = Math.sin(h.face * RAD), leg = (u, v, w) => put(h, u, v * fc - w * fs, w * fc + v * fs), n = [-1, -0.35, 0.35, 1], up = n.map((x) => leg(x * h.a, 0, -o)), down = [...n].reverse().map((x) => leg(x * h.a, 0, o)), L = h.a, z = lerp(1, 1.0, flat);
  const top = [[1.6, -0.85], [3.4, -1.35 * z], [5.2, -1.0 * z], [6.0, 0.15], [5.1, 1.3 * z], [3.3, 1.45 * z], [1.6, 0.85]].map(([u, w]) => leg(L + u * size, 0.35 * Math.sin((u / 6) * Math.PI) - flat * 0.024 * u * u, w));
  const turn = mix([1.5, 0.75, 0.35], [2.05, 0.75, 0.45], flat), turn2 = mix([0.8, 1.15, 0.45], [1.55, 1.15, 0.72], flat);
  const tail = [mix([0, 1.3, 1.35], [1.05, 1.1, 1.22], flat), mix([1.0, 1.15, 1.8], [1.45, 0.82, 1.28], flat), mix([2.6, 0.5, 3], [2.3, 0.35, 2.4], flat), mix([4.8, -1.6, 5], [3.7, -0.8, 5], flat), mix([6.6, -5.6, 7], [5.6, -4.4, 8], flat), mix([8.6, -7.6, 10], [7.6, -7.6, 11.5], flat), mix([11, -7.6, 15], [10, -7.6, 17], flat)];
  return [...eyelet("left"), ...wind(TIGHT, "left", 0, 540), turn, turn2, ...up, ...top, ...down, ...tail];
}
const toLap = (h, flat) => [mix([-1.75, 0.6, 0.2], [-1.75, 0.6, 0.15], flat), mix([-2.3, 2.9, -1.0], [-1.5, 1.1, 0.0], flat)];
// the right lace, carried `d` degrees round the neck; what is left of it hangs from the hand
function round(h, d) {
  const c = [...eyelet("right"), ...wind(TIGHT, "right", 0, 540), ...toLap(h, 0)]; for (let x = 0; x < d - 1; x += 45) c.push(lap(h, x)); c.push(lap(h, d));
  const a = d * RAD, { W } = axes(h), on = lerp(0.9, -0.7, part(d, 200, LAST)), away = unit(add(add([0, 0, 0], W, Math.sin(a) + on * Math.cos(a)), [0, 0, 1], -Math.cos(a) + on * Math.sin(a))), e = c[c.length - 1];
  for (const [r, y] of [[1.4, 0.1], [4, 0.1], [7.5, -0.9], [11, -3.4], [14, -7], [17, -10.6], [22, -10.8]]) c.push(add(add(e, away, r), [0, 1, 0], y)); return c;
}
const LAST = 290;                                                // where the lace goes in under its own wrap
const way = (h, flat, big) => { const c = []; for (let d = LAST; d <= 491; d += 40) c.push({ p: lap(h, d), o: 1 }); for (const [p, q, o] of [[[2.6, 2.3, 2.6], [1.7, 1.15, 1.75], 1.6], [[4.4, 2.8, 3.1], [3.4, 1.35, 2.2], 4.4], [[6.2, 2.9, 3.2], [5.3, 1.0, 2.3], 5.2], [[7.6, 2.6, 3.1], [6.7, 0.3, 2.1], 3.4]]) c.push({ p: mix(p, q, flat), o: lerp(1, o, big) }); return c; };
// the right lace with a loop of it pushed `depth` (0 to 1) of the way through the hole
let BIGHT = 0;                                                   // where along that lace the end of the loop is
function loop2(h, flat, depth, big) {
  const c = [...eyelet("right"), ...wind(TIGHT, "right", 0, 540), ...toLap(h, flat)]; for (let x = 0; x < LAST - 20; x += 45) c.push(lap(h, x));
  const w = way(h, flat, big), pos = depth * (w.length - 1), n = Math.max(1, Math.ceil(pos)), { U } = axes(h), g = clamp(depth * 12), a = [], b = [];
  for (let i = 0; i <= n; i++) {
    const f = Math.min(i, pos), j = Math.min(w.length - 2, Math.floor(f)), p = mix(w[j].p, w[j + 1].p, f - j), o = h.o * lerp(w[j].o, w[j + 1].o, f - j) * g, q = w.length - 1 - f, t = unit(sub(w[Math.min(w.length - 1, j + 1)].p, w[Math.max(0, f === j ? j - 1 : j)].p)), U1 = add(U.map((x) => x * clamp((q - 3) / 1.5)), [0, -0.35 * flat, 1], 1 - clamp((q - 3) / 1.5)), U2 = unit(add(U1, t, -dot(U1, t)));
    if (i === n) { a.push(add(p, U2, o * 0.8)); a.push(add(p, t, o * 0.9)); b.push(add(p, U2, -o * 0.8)); } else { a.push(add(p, U2, o)); b.push(add(p, U2, -o)); }
  }
  const s = add(w[0].p, U, -h.o * g), t0 = mix(add(s, [-1.4, 0.0, 0.6]), [-1.4, 0.2, 1.8], flat);
  const tail = [t0, mix([-4.4, 1.8, 2.2], [-2.6, 0.2, 3.0], flat), mix([-7, 0, 3], [-3.9, -0.9, 5.2], flat), mix([-9.4, -3.4, 4], [-5.6, -4.4, 8], flat), mix([-11.6, -7.2, 6], [-7.2, -7.6, 11.5], flat), mix([-15, -7.6, 9], [-9, -7.6, 17], flat)];
  if (flat) tail.unshift(mix(add(s, [-0.7, 0, 0.3]), [-0.15, 0.16, 0.95], flat)); else tail.unshift(add(s, [-0.7, 0, 0.3]));
  BIGHT = lengthOf(dense([...c, ...a])); return [...c, ...a, ...b.reverse(), ...tail];
}
const line = (c) => even(dense(c), LEN, NP);
const half = (h, id, tail) => line([...eyelet(id), ...wind(h, id, 0, 540), ...tail]);
// the right lace laid over the left, and how its end goes under and up through the gap
const PRE = 135, pre = () => [...eyelet("right"), ...wind(LOOSE, "right", 0, PRE)];
const over = () => line([...pre(), [-0.6, 3.0, 3.4], [-3.4, 3.2, 4.4], [-7, 2.4, 5], [-10.5, -0.6, 5.4], [-13, -5, 6], [-16, -7.6, 8], [-22, -7.6, 11], [-34, -7.6, 16]]);
function tuck(k) {
  const a = pre(), [m, ...track] = [...wind(LOOSE, "right", PRE + 45, 540), ...out1("right")], t = dense([m, ...track]), rest = lengthOf(t), D = unit([-0.25, -0.1, 1]);
  const lie = (h) => { const w = Math.min(0.5, h * 0.3), g = lerp(1.3, rest, k), q = cut(t, g), c = q.filter((_, i) => i && i % 6 === 0); return dense([...a, add(add(m, D, h), [w, 0.1 * w, 0]), add(add(m, D, h), [-w, -0.1 * w, 0]), ...c, q[q.length - 1]]); };
  return even(lie(slack(lie, LEN, LEN / 2, 14)), LEN, NP);          // as much slack as is left
}

const BOW = {
  len: LEN,
  states: ["loose", "crossed", "tucked", "half", "loop", "round", "through", "done"],
  strands: { left: { radius: LACE }, right: { radius: LACE } },
  at: {
    "loose>crossed": (k) => {
      const l0 = line([...eyelet("left"), ...REST.left]), r0 = line([...eyelet("right"), ...REST.right]), l1 = half(LOOSE, "left", out1("left"));
      const lift = line([...eyelet("right"), [2.6, 2.6, 0.4], [3.4, 5.5, 2], [4, 9, 4], [4, 14, 6], [4, 20, 9]]), up = line([...eyelet("left"), [-1.5, 1.2, 0.6], [0, 1.7, 1.6], [3, 2.0, 2.6], [8, 2.2, 5], [20, 2, 9]]);
      return { left: through([l0, l0, line([...eyelet("left"), [-2, 0.8, 0.8], [-1.6, 1.4, 4], [-1, 0.6, 9], [0, 0, 14], [0, 0, 22]]), up, l1], part(k, 0, 0.75)), right: through([r0, lift, lift, over()], part(k, 0, 1)), hold: { left: [["left", 13, 0, 0.3], ["right", 13, 0.78, 1]], right: [["right", 13, 0, 0.4], ["left", 13, 0.62, 1]] } };
    },
    "crossed>tucked": (k) => { const a = over(), b = tuck(0); return { left: half(LOOSE, "left", out1("left")), right: k < 0.3 ? blend(a, b, ease(k / 0.3)) : tuck(ease((k - 0.3) / 0.7)), hold: { right: [["left", 13, 0, 1]], left: [["right", LEN - 1.2, 0, 1]] } }; },
    "tucked>half": (k) => { const h = params(LOOSE, TIGHT, ease(part(k, 0, 0.6))), w = ease(part(k, 0.55, 1)), g = (id) => half(h, id, out1(id).map((p, i) => mix(p, [p[0], p[1] * 0.6 - 0.2, p[2]], ease(part(k, 0, 0.6))))), z = (id) => blend(g(id), half(TIGHT, id, fall(id)), w); return { left: z("left"), right: z("right"), hold: { right: [["left", 12, 0, 0.62]], left: [["right", 12, 0, 0.62]] } }; },
    "half>loop": (k) => { const a = half(TIGHT, "left", fall("left")), b = line(loop1(UP2, 0)), m = line([...eyelet("left"), ...wind(TIGHT, "left", 0, 540), [1.8, 0.9, 0.5], [1.7, 3, 0.9], [1.9, 6, 1.6], [3.4, 7.6, 2.8], [5.2, 6, 4.4], [6.4, 2, 6.4], [8, -3, 9], [10, -9, 12]]); return { left: through([a, m, b], k), right: half(TIGHT, "right", fall("right")), hold: { right: [["left", 14.4, 0, 1]] } }; },
    "loop>round": (k) => { const a = half(TIGHT, "right", fall("right")), first = line(round(UP2, 4)), up = line([...eyelet("right"), ...wind(TIGHT, "right", 0, 540), [-1.9, 1.2, 0.3], [-3, 3.4, 0], [-5, 5.0, -0.6], [-8.5, 4.6, -1.6], [-12, 2, -3], [-15, -2, -4]]); return { left: line(loop1(UP2, 0)), right: k < 0.34 ? through([a, up, first], k / 0.34) : line(round(UP2, lerp(4, LAST, ease((k - 0.34) / 0.66)))), hold: { right: [["left", 14.4, 0, 0.2], ["right", 13.5, 0.42, 0.62], ["left", 14.4, 0.8, 1]], left: [["right", 13, 0, 0.34], ["right", 21, 0.8, 1]] } }; },
    "round>through": (k) => { const a = line(round(UP2, LAST)), b = line(loop2(UP2, 0, 0.02, 0)); return { left: line(loop1(UP2, 0)), right: k < 0.15 ? blend(a, b, k / 0.15) : line(loop2(UP2, 0, lerp(0.02, 1, ease((k - 0.15) / 0.85)), ease(part(k, 0.6, 1)))), hold: { right: [["left", 14.4, 0, 0.3], ["right", BIGHT, 0.66, 1]], left: [["right", BIGHT, 0, 0.45]] } }; },
    "through>done": (k) => { const e = ease(k), h = params(UP2, FLAT2, e); return { left: line(loop1(h, e)), right: line(loop2(h, e, 1, 1)), hold: { left: [["left", "loop", 0, 1]], right: [["right", BIGHT, 0, 1]] } }; },
  },
};

export const KNOTS = { bow: BOW, tie: TIE, bowline: BOWLINE, windsor: WINDSOR, bowtie: BOWTIE };

// One moment on the way from one stage to the next. A stage on its own is frame(knot, stage, stage, 0).
const kept = new Map();                                          // the last few, as the hands ask for the same moment again
export function frame(name, from, to, k) {
  const key = `${name} ${from} ${to} ${k}`; let F = kept.get(key); if (F) return F; F = moment(name, from, to, k);
  if (kept.size > 11) kept.delete(kept.keys().next().value); kept.set(key, F); return F;
}
function moment(name, from, to, k) {
  const K = KNOTS[name], i = K.states.indexOf(from), j = K.states.indexOf(to);
  if (from === to || k <= 0 || j !== i + 1) { const last = i === K.states.length - 1, key = last ? `${K.states[i - 1]}>${from}` : `${from}>${K.states[i + 1]}`; if (from === to || k <= 0) return K.at[key](last ? 1 : 0); return moment(name, to, to, 0); }
  return K.at[`${from}>${to}`](clamp(k));
}
export const util = { sub, add, len, dot, unit, mix };

// where a hand holds, in cm: a place along the line, the far end of the loop, or the knot of a tie.  A hold is [line, place, from, to, how far aside the hand goes on its way there]
export function heldAt(name, F, [id, where]) {
  const l = F[id], L = KNOTS[name].strands[id].len || KNOTS[name].len, at = (cm) => l[Math.max(0, Math.min(l.length - 1, Math.round((cm / L) * (l.length - 1))))].slice(0, 3);
  if (where === "knot") { const p = at(KNOTS[name].knotAt ?? 26.5); return [p[0] + 2.9, p[1] + 0.3, p[2] - 0.7]; } if (where !== "loop") return at(where);
  let b = 40, best = -1; for (let i = 40; i < 150; i++) { const g = len(sub(l[i], [0, 1.5, 1])); if (g > best && i < l.length - 60) { best = g; b = i; } } return l[b].slice(0, 3);
}

// a tie's two edges, [left, right] at every point of its line, seen with the good side towards you and the tip down
export function ribbon(name, id, line) {
  const w = KNOTS[name].width[id], n = line.length, L = KNOTS[name].strands[id].len; let was = null;
  const h0 = line.map((p, i) => Math.min(w((i / (n - 1)) * L), p[6]) / 2), R = Math.round(1.6 / (L / (n - 1))), soft = h0.map((h, i) => { let a = 0, m = 0; for (let j = Math.max(0, i - R); j <= Math.min(n - 1, i + R); j++) { const g = R + 1 - Math.abs(i - j); a += h0[j] * g; m += g; } return Math.min(a / m, w((i / (n - 1)) * L) / 2); });
  return line.map((p, i) => {
    const t = unit(sub(line[Math.min(n - 1, i + 1)], line[Math.max(0, i - 1)])); let f = [p[3], p[4], p[5]]; f = add(f, t, -dot(f, t)); if (len(f) < 0.15 && was) f = add(was, t, -dot(was, t)); f = unit(f); was = f;
    const s = cross(f, t), h = soft[i]; return [add(p, s, h), add(p, s, -h), f];
  });
}
