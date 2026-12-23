// Knots, worked out exactly. A cord or a tie is a line of fixed length that starts where it is fastened. Each stage of
// a knot is written down as the way that line runs, over and under, in cm; between two stages it
//   blend   swings over: every bit keeps its length and turns from its old direction to its new one,
//   thread  is pulled through along the way it will lie, tip first, taking up its slack behind it, or
//   pull    tightens: the same way, with smaller numbers.
// So a cord never stretches, and tools/check_knots.mjs can prove the rest: that it never passes through itself or the other
// one at any moment, and that what comes out is the knot it is called (from its Jones polynomial). Nothing here draws.
//
//   frame(knot, from, to, k)   {strands: {id: {p: [[x, y, z]], n: [[x, y, z]] | null, cap: [width]}}, hands: {left, right}}

const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s], sub = (a, b) => add(a, b, -1);
const len = (a) => Math.hypot(a[0], a[1], a[2]), unit = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const lerp = (a, b, k) => a + (b - a) * k, mix = (a, b, k) => a.map((x, i) => lerp(x, b[i], k)), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); }, part = (k, a, b) => clamp((k - a) / (b - a));
const RAD = Math.PI / 180;

// ------------------------------------------------------------ lines
// A smooth line through the points given (centripetal Catmull-Rom), as `n` points a fixed distance apart, `total` long: a
// way that is longer is cut off there, a shorter one goes straight on. A point is [x, y, z, nx, ny, nz, cap]: the last four
// (which way the face looks, how wide it may be there) only matter for a tie.
function dense(c, last = c.length - 1) {
  const out = [], m = c.length, P = (i) => (i < 0 ? c[0].map((x, j) => 2 * x - c[1][j]) : i >= m ? c[m - 1].map((x, j) => 2 * x - c[m - 2][j]) : c[i]);
  for (let i = 0; i < last; i++) {
    const [a, b, d, e] = [P(i - 1), P(i), P(i + 1), P(i + 2)], g = (p, q) => Math.max(1e-3, len(sub(p, q)) ** 0.5), t1 = g(a, b), t2 = t1 + g(b, d), t3 = t2 + g(d, e), N = Math.max(3, Math.ceil(len(sub(d, b)) / 0.12));
    for (let j = 0; j < N; j++) {
      const t = lerp(t1, t2, j / N), h = (p, q, s, r) => p.map((x, l) => (x * (r - t) + q[l] * (t - s)) / (r - s)), A1 = h(a, b, 0, t1), A2 = h(b, d, t1, t2), A3 = h(d, e, t2, t3), B1 = h(A1, A2, 0, t2), B2 = h(A2, A3, t1, t3), v = h(B1, B2, t1, t2);
      for (let l = 3; l < v.length; l++) v[l] = lerp(b[l], d[l], j / N);
      out.push(v);
    }
  }
  if (last === m - 1) out.push([...c[m - 1]]); return out;
}
const lengthOf = (d) => d.reduce((s, v, i) => (i ? s + len(sub(v, d[i - 1])) : 0), 0);
function cut(d, L) {                                             // the first L cm
  const out = [d[0]]; let s = 0;
  for (let i = 1; i < d.length; i++) { const l = len(sub(d[i], d[i - 1])); if (s + l >= L) { if (L - s > 1e-6) out.push(mix(d[i - 1], d[i], (L - s) / l)); return out; } s += l; out.push(d[i]); }
  return out;
}
function even(d, total, n) {
  const ds = total / (n - 1), out = [d[0]]; let s = 0, i = 1, next = ds;
  while (out.length < n && i < d.length) { const l = len(sub(d[i], d[i - 1])); if (s + l >= next - 1e-9) { out.push(mix(d[i - 1], d[i], l ? (next - s) / l : 0)); next += ds; } else { s += l; i++; } }
  const e = d[d.length - 1], w = unit(sub(e, d[Math.max(0, d.length - 4)]));
  while (out.length < n) { const q = [...e], u = next - s; for (let j = 0; j < 3; j++) q[j] += w[j] * u; out.push(q); next += ds; }
  return out;
}
// from one way of lying to another: directions turn, lengths stay
function blend(a, b, k) {
  if (k <= 0) return a; if (k >= 1) return b; const out = [mix(a[0], b[0], k)];
  for (let i = 1; i < a.length; i++) {
    const u = sub(a[i], a[i - 1]), v = sub(b[i], b[i - 1]), l = lerp(len(u), len(v), k), w = unit(add(u.map((x) => x * (1 - k)), v, k)), q = mix(a[i], b[i], k);
    for (let j = 0; j < 3; j++) q[j] = out[i - 1][j] + w[j] * l; out.push(q);
  }
  return out;
}
const through = (keys, k) => { const n = keys.length - 1, i = Math.min(n - 1, Math.floor(k * n)); return blend(keys[i], keys[i + 1], ease(k * n - i)); };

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
  let lo = 0, hi = LEN / 2; for (let i = 0; i < 14; i++) { const h = (lo + hi) / 2; if (lengthOf(lie(h)) < LEN) lo = h; else hi = h; }          // as much slack as is left
  return even(lie(lo), LEN, NP);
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

// ------------------------------------------------------------ a tie, four-in-hand
// Seen as in a mirror: x to the right, y up from the throat, z towards the viewer; the chest is behind z = -2.4. "wide" comes round
// the neck on the right, "narrow" on the left. Points carry the way the good side faces and how wide the cloth may lie there.
const WIDE = 64, SLIM = 40, WP = 161, SP = 101, FREE = 12;
// s: 0 loose, 1 pulled tight
const nb = (x, y, z, n, cap = FREE) => [x, y, z, ...unit(n), cap];
const neck = (sg, s) => [nb(sg * 6.3, 6.2, -8.2, [sg, 0.3, 0], 3), nb(sg * lerp(5.7, 5.4, s), lerp(5.0, 5.2, s), -4.4, [sg * 0.8, 0, 0.6], 3.4), nb(sg * lerp(3.6, 2.7, s), lerp(2.2, 3.25, s), -1.8, [sg * 0.35, 0.1, 1], lerp(2.9, 2.5, s))];
const slim = (s) => [...neck(-1, s), nb(lerp(-1.5, -0.85, s), lerp(-0.8, 0.9, s), -0.35, [-0.1, 0, 1], lerp(1.9, 1.6, s)), nb(-0.2, lerp(-3.2, -1.6, s), 0, [0, 0, 1], lerp(2.3, 2.1, s)), nb(0, lerp(-6.5, -4.4, s), 0, [0, 0, 1], 3), nb(0, -11, -0.3, [0, 0, 1]), nb(0, -20, -0.7, [0, 0, 1]), nb(0, -36, -0.9, [0, 0, 1])];
// the ways the wide end has gone, one turn after another
const T1 = (s) => [...neck(1, s), nb(lerp(1.5, 0.9, s), lerp(-0.6, 0.8, s), 0.4, [0.1, 0, 1], lerp(2.6, 1.7, s)), nb(lerp(-0.4, -0.3, s), lerp(-2.6, -0.9, s), lerp(0.75, 0.62, s), [0, 0, 1], lerp(3, 2.6, s))];             // across the front, to the left
const R1 = (s) => nb(lerp(-2.25, -1.65, s), lerp(-3.4, -1.3, s), -0.05, [-1, 0, 0], lerp(2.9, 2.7, s)), B1 = (s) => nb(0, lerp(-4.0, -1.3, s), lerp(-0.95, -0.72, s), [0, 0, -1], lerp(3.2, 2.8, s)), S1 = (s) => nb(lerp(2.8, 1.95, s), lerp(-3.7, -0.9, s), 0.3, [1, 0, 0], lerp(3.4, 3.2, s));
const F1 = (s) => [nb(lerp(2.4, 1.75, s), lerp(-3.5, -0.4, s), lerp(1.6, 1.3, s), [0.7, 0, 0.7], lerp(3.6, 3.6, s)), nb(0, lerp(-3.3, 0.0, s), lerp(2.3, 1.85, s), [0, 0, 1], lerp(3.9, 4.5, s)), nb(lerp(-2.3, -1.75, s), lerp(-3.2, -0.3, s), lerp(1.7, 1.3, s), [-0.7, 0, 0.7], lerp(3.7, 3.6, s))];
const R2 = (s) => nb(lerp(-3.1, -2.2, s), lerp(-3.1, -0.7, s), 0.2, [-1, 0, 0], lerp(3.2, 2.9, s));
const UPB = (s) => [nb(lerp(-1.2, -0.8, s), lerp(-2.4, -0.3, s), lerp(-1.8, -1.35, s), [-0.2, 0, -1], lerp(2.6, 2.1, s)), nb(0, lerp(1.4, 1.6, s), lerp(-2.1, -1.6, s), [0, 0.1, -1], lerp(2.4, 1.6, s)), nb(0.0, lerp(3.2, 2.95, s), lerp(-1.4, -1.0, s), [0, 0.8, -0.6], lerp(2.2, 1.6, s)), nb(0.0, lerp(3.3, 2.85, s), lerp(0.3, 0.2, s), [0, 0.95, 0.3], lerp(2.2, 1.6, s)), nb(0, lerp(1.5, 1.2, s), lerp(1.5, 1.15, s), [0, 0.35, 1], lerp(2.5, 2.1, s))];
const DOWN = (s) => [nb(0, lerp(-1.2, -0.4, s), lerp(1.6, 1.22, s), [0, 0, 1], lerp(2.8, 2.4, s)), nb(0, lerp(-3.4, -1.6, s), lerp(1.5, 1.2, s), [0, 0, 1], lerp(3, 2.8, s)), nb(0, lerp(-6.0, -3.6, s), lerp(1.4, 1.1, s), [0, 0, 1], lerp(3.6, 3.8, s)), nb(0, lerp(-9.5, -7, s), 1.0, [0, 0, 1], lerp(6.5, 5.6, s)), nb(0, -16, 0.7, [0, 0, 1]), nb(0, -30, 0.3, [0, 0, 1]), nb(0, -70, 0.1, [0, 0, 1])];
const hang = (x, y, z, n = [0, 0, 1], dx = 0) => [nb(x + dx * 0.4, y - 4, z, n, 7), nb(x + dx * 0.8, y - 10, z, n), nb(x + dx, y - 20, z, n), nb(x + dx, y - 70, z, n)];
const wide = (c) => even(dense(c), WIDE, WP), slimmer = (s) => even(dense(slim(s)), SLIM, SP);
const A0 = () => [...neck(1, 0), nb(3.6, -2.5, 0.2, [0.1, 0, 1], 4.5), ...hang(4.0, -5, 0.3)];
const A1 = () => [...T1(0), nb(-2.4, -4.2, 1.1, [-0.2, 0, 1], 4), ...hang(-4.4, -6.5, 1.1, [-0.15, 0, 1], -2)];
const A2 = () => [...T1(0), R1(0), B1(0), nb(2.9, -5.2, -0.8, [0, 0, -1], 4), ...hang(5, -7, -0.7, [0, 0, -1], 2)];
const A3 = () => [...T1(0), R1(0), B1(0), S1(0), ...F1(0).slice(0, 2), nb(-2.7, -4.6, 2.3, [-0.2, 0, 1], 4.4), ...hang(-4.8, -7, 2.0, [-0.15, 0, 1], -2)];
const round3 = () => [...T1(0), R1(0), B1(0), S1(0), ...F1(0), R2(0)];
const solve = (lie) => { let lo = 0, hi = WIDE; for (let i = 0; i < 15; i++) { const h = (lo + hi) / 2; if (lengthOf(lie(h)) < WIDE) lo = h; else hi = h; } return wide(lie(lo)); };
const MID = (s) => nb(lerp(-2.7, -1.85, s), lerp(-3.3, -0.7, s), lerp(-1.0, -0.8, s), [-0.7, 0, -0.7], lerp(3, 2.6, s));
const piece = (d, a, b) => cut(cut(d, b).reverse(), b - a).reverse();
const onto = (head, q) => [...dense([...head, q[0], q[Math.min(q.length - 1, 10)]], head.length), ...q];          // points, then a line that is already smooth
const OVER = [nb(0, -1.6, 3.4, [0, 0, 1], 4.5), nb(0, -5, 3.8, [0, 0, 1], 7), nb(0, -20, 3.5, [0, 0, 1]), nb(0, -80, 3, [0, 0, 1])];
// The end goes up behind: it hangs on the left in a J whose short side grows until the tip is up through the loop.
const [RISE, ROSE] = (() => { const c = Array.from({ length: 27 }, (_, i) => nb(-3.9, -60 + i * 2, 0.6, [1, 0, 0], 6)), d = dense([...c, nb(-3.8, -5.2, -1.3, [0.97, 0, -0.25], 2.2), nb(-2.8, -3.4, -1.8, [0.3, 0, -0.95], 2.1), ...UPB(0), ...OVER]); let l = 0; return [d, d.map((p, i) => (l += i ? len(sub(p, d[i - 1])) : 0))]; })();
const rose = (y) => { const i = RISE.findIndex((p) => p[1] > y); return ROSE[i - 1] + ((y - RISE[i - 1][1]) / (RISE[i][1] - RISE[i - 1][1])) * (ROSE[i] - ROSE[i - 1]); }, ENTER = rose(-2.4);
const jay = (h, tip) => {                                        // h: how far it hangs;  tip: how far up the other side it is (null: just turned up)
  const f = ease(h / 6), y = -3.4 - h, e = 1 - ease((h - 3) / 4), a = lerp(rose(Math.min(-7.5, y + 0.9)), ENTER, e), m = MID(0), P = (q, n, w, k) => [...mix(m, [...q, ...n, w], k).slice(0, 3), ...unit(mix(m.slice(3, 6), n, k)), lerp(m[6], w, k)];
  // nearly through, what is left sticks out to the side and is drawn in; before that it hangs down
  const g = clamp(h / 1.6), r2 = R2(0), E = (q, n, w) => (A) => [...mix(A, [...q, ...unit(n), w], e).slice(0, 3), ...unit(mix(A.slice(3, 6), unit(n), e)), lerp(A[6], w, e)], c0 = P([-4.9, y, 0.8], [0, -1, 0], lerp(2.4, 9, part(h, 5, 11)), f);
  const p0 = E([-3.1 - 0.3 * h, -3.1 - 0.15 * h, 0.2 + 1.2 * g], [-1 + 0.8 * g, 0, 0.1 + 0.8 * g], 3)(r2), p1 = E([-3.2 - 0.5 * h, -3.2 - 0.25 * h, 0.1], [-1, 0, 0], 3)(P([-5.0, y + h * 0.75, 1.9], [-1, 0, 0], 3, clamp(f * 1.6))), p3 = E([-2.8 - 0.34 * h, -3.3 - 0.2 * h, -1.0 - 0.4 * g], [-0.7 + 0.4 * g, 0, -0.8], 2.8)(c0);
  const w = ease(part(h, 5, 9)), p2 = mix(mix(p1, p3, 0.5), P([-5.7, y + h * 0.3, 1.1], [-1, 0, 0], FREE, f), w);
  return onto([...round3().slice(0, -1), p0, ...(h > 0.5 ? [p1] : []), ...(h > 5 ? [p2] : []), p3], piece(RISE, a, Math.max(a + 0.3, tip ?? a + 0.3)));
};
const START = (() => { let lo = 5, hi = 50; for (let i = 0; i < 24; i++) { const h = (lo + hi) / 2; if (lengthOf(jay(h)) < WIDE) lo = h; else hi = h; } return rose(-2.5 - lo) + 0.3; })();
const END = (() => { let lo = START, hi = START + 90; for (let i = 0; i < 24; i++) { const t = (lo + hi) / 2; if (lengthOf(jay(0, t)) < WIDE) lo = t; else hi = t; } return lo; })();
const up4 = (k) => solve((h) => jay(h, lerp(START, END, k)));
// Down through the front: the slack stands up in an arch over the loop and is drawn in.
const down5 = (k) => {
  const u = UPB(0), top = u.pop(), t = dense([top, ...DOWN(0)]), q = cut(t, lerp(1, lengthOf(t), k)), D = unit([0, 0.62, 0.78]), O = unit([0, -0.78, 0.62]);
  const P = (d, o, n, w) => nb(...add(add([0, 2.9, 1.0], D, d), O, o), n, w), arch = (h) => { const o = clamp(h / 3); return h > 1 ? [P(h * 0.5, -0.75 * o, [0, 0.78, -0.62], 5), P(h, -0.6 * o, [0, 1, 0], 7), P(h, 0.6 * o, [0, 0.3, 1], 7), P(h * 0.5, 0.75 * o, [0, -0.78, 0.62], 5)] : []; };
  return solve((h) => onto([...round3(), MID(0), ...u, ...arch(h)], q));
};
const drape = () => wide([...round3(), MID(0), ...UPB(0), ...OVER]), lift = () => wide([...round3(), MID(0), ...UPB(0).slice(0, 4), nb(0, 3.4, 4, [0, 1, 0.1], 5), nb(0, 3.2, 9, [0, 1, 0.3], 7), nb(0, 1.5, 12.5, [0, 0.5, 1], 7), nb(0, -3, 13.5, [0, 0, 1]), nb(0, -60, 13.5, [0, 0, 1])]);
const tight = (s) => wide([...T1(s), R1(s), B1(s), S1(s), ...F1(s), R2(s), MID(s), ...UPB(s), ...DOWN(s)]);
const TIE = {
  states: ["loose", "crossed", "behind", "front", "up", "down", "done"], len: WIDE,
  strands: { narrow: { thick: 0.22, len: SLIM }, wide: { thick: 0.26, len: WIDE } },
  // width of the cloth, cm from the neck
  width: { wide: (s) => (s > WIDE - 5 ? Math.max(0.1, (WIDE - s) * 1.8) : lerp(3.4, 9, part(s, 18, WIDE - 5))), narrow: (s) => (s > SLIM - 2.4 ? Math.max(0.1, (SLIM - s) * 1.8) : lerp(3.4, 4.6, part(s, 14, SLIM - 3))) },
  at: {
    "loose>crossed": (k) => ({ narrow: slimmer(0), wide: through([wide(A0()), wide([...neck(1, 0), nb(1.9, -2, 1.6, [0, 0, 1], 5), ...hang(0.6, -5, 3)]), wide(A1())], k), hold: { right: [["wide", 27, 0, 0.5]], left: [["wide", 30, 0.6, 1]] } }),
    "crossed>behind": (k) => ({ narrow: slimmer(0), wide: through([wide(A1()), wide([...T1(0), R1(0), nb(-0.9, -4.6, -1.3, [0, 0, -1], 5), ...hang(-0.2, -7, -1.7, [0, 0, -1])]), wide(A2())], k), hold: { right: [["wide", 33, 0.62, 1]], left: [["wide", 32, 0, 0.36]] } }),
    "behind>front": (k) => ({ narrow: slimmer(0), wide: through([wide(A2()), wide([...T1(0), R1(0), B1(0), nb(3.9, -4.6, 0.6, [1, 0, 0], 4), ...hang(6.4, -7, 1.4, [1, 0, 0], 1)]), wide([...T1(0), R1(0), B1(0), S1(0), nb(1.0, -4.4, 2.6, [0, 0, 1], 5), ...hang(0.4, -7, 3.4)]), wide(A3())], k), hold: { right: [["wide", 36, 0, 0.5]], left: [["wide", 38, 0.7, 1]] } }),
    "front>up": (k) => ({ narrow: slimmer(0), wide: k < 0.25 ? blend(wide(A3()), up4(0), ease(k / 0.25)) : k < 0.95 ? up4(ease((k - 0.25) / 0.7)) : blend(up4(1), drape(), ease((k - 0.95) / 0.05)), hold: { right: [["wide", WIDE - 3, 0.62, 1]], left: [["wide", WIDE - 3, 0, 0.44]] } }),
    "up>down": (k) => ({ narrow: slimmer(0), wide: k < 0.42 ? through([drape(), lift(), down5(0)], k / 0.42) : k < 0.95 ? down5(ease((k - 0.42) / 0.53)) : blend(down5(1), tight(0), ease((k - 0.95) / 0.05)), hold: { right: [["wide", WIDE - 3, 0, 0.3], ["wide", WIDE - 3, 0.64, 1, 2.3]] } }),       // lets go while the end goes through, so the band can be seen
    "down>done": (k) => ({ narrow: slimmer(ease(k)), wide: tight(ease(k)), hold: { right: [["wide", "knot", 0, 0.75]], left: [["narrow", 31, 0, 1]] } }),
  },
};

export const KNOTS = { bow: BOW, tie: TIE };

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
  if (where === "knot") { const p = at(26.5); return [p[0] + 2.9, p[1] + 0.3, p[2] - 0.7]; } if (where !== "loop") return at(where);
  let b = 40, best = -1; for (let i = 40; i < 150; i++) { const g = len(sub(l[i], [0, 1.5, 1])); if (g > best && i < l.length - 60) { best = g; b = i; } } return l[b].slice(0, 3);
}

const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
// a tie's two edges, [left, right] at every point of its line, seen with the good side towards you and the tip down
export function ribbon(name, id, line) {
  const w = KNOTS[name].width[id], n = line.length, L = KNOTS[name].strands[id].len; let was = null;
  const h0 = line.map((p, i) => Math.min(w((i / (n - 1)) * L), p[6]) / 2), R = Math.round(1.6 / (L / (n - 1))), soft = h0.map((h, i) => { let a = 0, m = 0; for (let j = Math.max(0, i - R); j <= Math.min(n - 1, i + R); j++) { const g = R + 1 - Math.abs(i - j); a += h0[j] * g; m += g; } return Math.min(a / m, w((i / (n - 1)) * L) / 2); });
  return line.map((p, i) => {
    const t = unit(sub(line[Math.min(n - 1, i + 1)], line[Math.max(0, i - 1)])); let f = [p[3], p[4], p[5]]; f = add(f, t, -dot(f, t)); if (len(f) < 0.15 && was) f = add(was, t, -dot(was, t)); f = unit(f); was = f;
    const s = cross(f, t), h = soft[i]; return [add(p, s, h), add(p, s, -h), f];
  });
}
