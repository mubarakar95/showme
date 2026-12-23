// Proves the knots in web/tut/knots.js. At many moments of every stage: does each cord or tie keep its length, does it keep clear
// of itself and of the other one, does it move without a jump? And is what comes out the knot it is called? The last is
// read off the line itself: its ends are joined far away and its Jones polynomial is worked out, which tells a bow that
// holds (a reef knot, slipped) from the one that comes undone (a granny).
//
//   node tools/check_knots.mjs [moments per stage] [knot] [stage it ends in]
import { KNOTS, frame, ribbon, util } from "../web/tut/knots.js";
const { sub, add, len, dot, unit } = util, N = +(process.argv[2] || 40), only = process.argv[3], stage = process.argv[4], bad = [], say = (x) => bad.push(x);
const crossp = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], c01 = (x) => Math.max(0, Math.min(1, x));

// ---------------------------------------------------------------- which knot is it?
// c: a closed line in space, as points. Returns its Jones polynomial, {power of t: coefficient}.
export function jones(c) {
  let best = null;
  for (let v = 0; v < 90; v++) {                                  // look from many sides and keep the plainest picture
    const y = 1 - (2 * (v + 0.5)) / 90, r = Math.sqrt(1 - y * y), a = v * 2.399963, d = [r * Math.cos(a), y, r * Math.sin(a)], u = unit(crossp(d, [0.31, 0.52, 0.79])), w = crossp(d, u), q = c.map((p) => [dot(p, u), dot(p, w), dot(p, d)]), X = [], n = q.length;
    for (let i = 0; i < n && X.length <= (best ? best.X.length : 99); i++) for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue; const A = q[i], B = q[i + 1], C = q[j], D = q[(j + 1) % n];
      if (Math.max(A[0], B[0]) < Math.min(C[0], D[0]) || Math.max(C[0], D[0]) < Math.min(A[0], B[0]) || Math.max(A[1], B[1]) < Math.min(C[1], D[1]) || Math.max(C[1], D[1]) < Math.min(A[1], B[1])) continue;
      const e = [B[0] - A[0], B[1] - A[1]], f = [D[0] - C[0], D[1] - C[1]], z = e[0] * f[1] - e[1] * f[0]; if (Math.abs(z) < 1e-12) continue;
      const s = ((C[0] - A[0]) * f[1] - (C[1] - A[1]) * f[0]) / z, t = ((C[0] - A[0]) * e[1] - (C[1] - A[1]) * e[0]) / z; if (s < 0 || s >= 1 || t < 0 || t >= 1) continue;
      const over = A[2] + s * (B[2] - A[2]) > C[2] + t * (D[2] - C[2]); X.push({ at: [i + s, j + t], over: over ? 0 : 1, sign: Math.sign(z) * (over ? 1 : -1) });
    }
    if (!best || X.length < best.X.length) best = { X };
  }
  const X = best.X, m = X.length; if (m > 18) throw new Error(`${m} crossings are too many to work out`); if (!m) return { 0: 1 };
  const stops = X.flatMap((x, i) => x.at.map((s, h) => ({ s, i, h }))).sort((a, b) => a.s - b.s), E = stops.length, ends = X.map(() => [null, null]);
  stops.forEach((s, k) => { ends[s.i][s.h] = [k, (k + 1) % E]; });     // the bit of line that comes in, and the one that goes out
  const D = X.map((x, i) => { const [ui, uo] = ends[i][1 - x.over], [oi, oo] = ends[i][x.over]; return x.sign > 0 ? [ui, oo, uo, oi] : [ui, oi, uo, oo]; });          // round the crossing, anticlockwise from the one that goes in under
  const br = {}, up = new Int32Array(E);
  for (let s = 0; s < 1 << m; s++) {
    for (let i = 0; i < E; i++) up[i] = i; const f = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; let loops = E, a = 0;
    const join = (p, q) => { p = f(p); q = f(q); if (p !== q) { up[p] = q; loops--; } };
    for (let i = 0; i < m; i++) { const [p, q, r, t] = D[i]; if ((s >> i) & 1) { a--; join(p, t); join(q, r); } else { a++; join(p, q); join(r, t); } }
    let poly = { [a]: 1 }; for (let i = 1; i < loops; i++) { const o = {}; for (const [e, k] of Object.entries(poly)) { o[+e + 2] = (o[+e + 2] || 0) - k; o[+e - 2] = (o[+e - 2] || 0) - k; } poly = o; }
    for (const [e, k] of Object.entries(poly)) br[e] = (br[e] || 0) + k;
  }
  const wr = X.reduce((s, x) => s + x.sign, 0), out = {}; for (const [e, k] of Object.entries(br)) if (k) out[(+e - 3 * wr) / -4] = k * (wr % 2 ? -1 : 1); return out;
}
const text = (p) => Object.entries(p).map(([e, k]) => [+e, k]).sort((a, b) => a[0] - b[0]).map(([e, k]) => `${k > 0 ? "+" : "-"}${Math.abs(k)}t^${e}`).join(" "), flip = (p) => Object.fromEntries(Object.entries(p).map(([e, k]) => [-e || 0, k]));
const times = (p, q) => { const o = {}; for (const [a, x] of Object.entries(p)) for (const [b, y] of Object.entries(q)) o[+a + +b] = (o[+a + +b] || 0) + x * y; for (const e of Object.keys(o)) if (!o[e]) delete o[e]; return o; };
// from the tables
const RIGHT3 = { 1: 1, 3: 1, 4: -1 }, FIGURE8 = { "-2": 1, "-1": -1, 0: 1, 1: -1, 2: 1 }, NONE = { 0: 1 }, both = (n, p) => [[text(p), n], [text(flip(p)), n]];
const NAMES = new Map([[text(NONE), "no knot"], ...both("trefoil", RIGHT3), ...both("figure eight", FIGURE8), ...both("granny", times(RIGHT3, RIGHT3)), [text(times(RIGHT3, flip(RIGHT3))), "reef"], ...both("5_1", { 2: 1, 4: 1, 5: -1, 6: 1, 7: -1 }), ...both("6_3", { "-3": -1, "-2": 2, "-1": -2, 0: 3, 1: -2, 2: 2, 3: -1 }), ...both("5_2", { 1: 1, 2: -1, 3: 2, 4: -1, 5: 1, 6: -1 })]);
const pierce = (p, q, a, b, c) => { const e1 = sub(b, a), e2 = sub(c, a), d = sub(q, p), h = crossp(d, e2), z = dot(e1, h); if (Math.abs(z) < 1e-10) return false; const s = sub(p, a), u = dot(s, h) / z; if (u < 0 || u > 1) return false; const k = crossp(s, e1), v = dot(d, k) / z; if (v < 0 || u + v > 1) return false; const t = dot(e2, k) / z; return t >= 0 && t <= 1; };
// a corner may be cut off when nothing goes through the triangle it leaves: that cannot change the knot, and leaves far less to work out
function plain(c) {
  for (let n = 0; n !== c.length; ) {
    n = c.length;
    for (let i = 0; i < c.length && c.length > 4; i++) {
      const m = c.length, a = c[(i + m - 1) % m], b = c[i], e = c[(i + 1) % m], of = (p) => p === a || p === b || p === e;
      if (!c.some((p, j) => { const q = c[(j + 1) % m]; return !of(p) && !of(q) && pierce(p, q, a, b, e); })) { c = c.filter((p) => p !== b); i--; }
    }
  }
  return c;
}
const which = (c) => { const j = text(jones(plain(c))); return NAMES.get(j) || `one without a name here, ${j}`; };
// two lines that start side by side, joined behind their starts and, far off, at their ends
function closed(a, b, back) {
  const R = 90, far = (p) => { const u = unit(p.slice(0, 3)); return u.map((x) => x * R); }, e = far(a[a.length - 1]), f = far(b[b.length - 1]), arc = [];
  let mid = add(e, f); if (len(mid) < 20) mid = [0, 0, R]; const way = [e, unit(mid).map((x) => x * R), f];
  for (let i = 0; i < 2; i++) for (let k = 0; k <= 12; k++) arc.push(unit(util.mix(way[i], way[i + 1], k / 12)).map((x) => x * R));
  return [...a, ...arc, ...[...b].reverse(), ...back].map((p, i) => [p[0] + 1e-5 * Math.sin(i * 7.1), p[1] + 1e-5 * Math.sin(i * 3.3), p[2] + 1e-5 * Math.cos(i * 5.7)]);
}

// ---------------------------------------------------------------- does it keep clear?
function near(p1, q1, p2, q2) {
  const d1 = sub(q1, p1), d2 = sub(q2, p2), r = sub(p1, p2), a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r), c = dot(d1, r), b = dot(d1, d2), D = a * e - b * b; let s = D > 1e-9 ? c01((b * f - c * e) / D) : 0, t = (b * s + f) / e;
  if (t < 0) { t = 0; s = c01(-c / a); } else if (t > 1) { t = 1; s = c01((b - c) / a); } return len(sub(add(p1, d1, s), add(p2, d2, t)));
}
function cords(F, ids, skip) {                                    // the closest two bits come; bits of one lace less than 4 thicknesses apart along it do not count
  const all = []; let w = [9]; for (const id of ids) F[id].forEach((p, i) => i && all.push([id, i, F[id][i - 1], p]));
  for (let a = 0; a < all.length; a++) for (let b = a + 1; b < all.length; b++) { const A = all[a], B = all[b]; if (A[0] === B[0] && B[1] - A[1] < skip) continue; const g = sub(A[2], B[2]); if (dot(g, g) > 4) continue; const d = near(A[2], A[3], B[2], B[3]); if (d < w[0]) w = [d, `${A[0]} ${A[1]} / ${B[0]} ${B[1]}`]; } return w;
}
function cloth(name, F, ids) {                                    // where one bit of cloth goes through another
  const Q = []; for (const id of ids) { const r = ribbon(name, id, F[id]); for (let i = 1; i < r.length; i++) { const v = [r[i - 1][0], r[i - 1][1], r[i][0], r[i][1]].map((x) => x.slice(0, 3)); Q.push({ id, i, v, lo: [0, 1, 2].map((k) => Math.min(...v.map((x) => x[k]))), hi: [0, 1, 2].map((k) => Math.max(...v.map((x) => x[k]))) }); } }
  const hits = []; for (let a = 0; a < Q.length; a++) for (let b = 0; b < Q.length; b++) {
    const A = Q[a], B = Q[b]; if (A.id === B.id && Math.abs(A.i - B.i) < 5) continue; if (A.lo[0] > B.hi[0] || B.lo[0] > A.hi[0] || A.lo[1] > B.hi[1] || B.lo[1] > A.hi[1] || A.lo[2] > B.hi[2] || B.lo[2] > A.hi[2]) continue;
    const [p, q, r, s] = B.v; for (const [x, y] of [[A.v[0], A.v[2]], [A.v[1], A.v[3]], [A.v[0], A.v[1]]]) if (pierce(x, y, p, q, r) || pierce(x, y, q, s, r)) { hits.push([A.id, A.i, B.id, B.i, x.map((e) => +e.toFixed(1)).join(",")]); break; }
  } return hits;
}

for (const [name, K] of Object.entries(KNOTS)) {
  if (only && name !== only) continue;
  const ids = Object.keys(K.strands), rope = 2 * K.strands[ids[0]].radius || 0; let closest = [9], stretch = 0; const steps = [];
  const L0 = Object.fromEntries(ids.map((id) => [id, K.strands[id].len || K.len]));
  for (let i = 1; i < K.states.length; i++) {
    const [a, b] = [K.states[i - 1], K.states[i]], hit = []; if (stage && b !== stage) continue; let step = 0;
    for (let j = 0; j <= N; j++) {
      const k = j / N, F = j === N ? K.at[`${a}>${b}`](1) : frame(name, a, b, k || 1e-9), at = `${name} ${a}>${b} ${k.toFixed(2)}`;
      for (const id of ids) { const l = F[id].reduce((s, p, x) => (x ? s + len(sub(p, F[id][x - 1])) : 0), 0) / L0[id] - 1; if (Math.abs(l) > Math.abs(stretch)) stretch = l; if (F[id].some((p) => p.some((x) => !Number.isFinite(x)))) say(`${at}: ${id} has no place`); }
      if (rope) { const w = cords(F, ids, Math.ceil((4 * rope) / (L0[ids[0]] / (F[ids[0]].length - 1)))); if (w[0] < closest[0]) closest = [...w, at]; if (w[0] < rope * 0.8) hit.push(`${k.toFixed(2)} ${w[1]} ${w[0].toFixed(2)}`); } else { const h = cloth(name, F, ids); if (h.length) hit.push(`${k.toFixed(2)} (${h.length}) ${h[0].join(" ")}`); }
    }
    for (let j = 0; j < 200; j++) { const F = frame(name, a, b, j / 200 || 1e-9), G = j === 199 ? frame(name, b, b, 0) : frame(name, a, b, (j + 1) / 200); for (const id of ids) step = Math.max(step, ...F[id].map((p, x) => len(sub(G[id][x], p)))); }
    if (hit.length) say(`${name} ${a}>${b}: passes through at ${hit.length} moments: ${hit.slice(0, 6).join(" | ")}`); if (step > 5) say(`${name} ${a}>${b}: jumps ${step.toFixed(1)} cm`); steps.push(step.toFixed(1));
  }
  if (Math.abs(stretch) > 0.03) say(`${name}: stretches by ${(stretch * 100).toFixed(1)}%`);
  console.log(`${name}: ${(K.states.length - 1) * (N + 1)} moments, length within ${(Math.abs(stretch) * 100).toFixed(1)}%${rope ? `, closest ${closest[0].toFixed(2)} cm (it is ${rope} thick)` : ""}, longest move in 1/200 of a stage ${steps.join(" ")} cm`);
}
// the reader itself, on curves whose knots are in every book
const expect = (what, got, want) => { console.log(`${what}: ${got}`); if (got !== want) say(`${what}: ${got}, and it should be ${want}`); };
{
  const c = (f) => Array.from({ length: 160 }, (_, i) => f((i / 160) * 2 * Math.PI)), { sin, cos } = Math, tre = c((t) => [sin(t) + 2 * sin(2 * t), cos(t) - 2 * cos(2 * t), -sin(3 * t)]);
  expect("textbook circle", which(c((t) => [cos(t), sin(t), 0.3 * sin(2 * t)])), "no knot"); expect("textbook trefoil", which(tre), "trefoil"); expect("its mirror image", which(tre.map(([x, y, z]) => [x, y, -z])), "trefoil");
  // two trefoils one after the other on one string: the same way round twice is a granny, one of each a reef
  const cutAt = tre.reduce((b, p, i) => (p[1] < tre[b][1] ? i : b), 0), open = [...tre.slice(cutAt + 1), ...tre.slice(0, cutAt)], two = (m) => [...open, ...open.map(([x, y, z]) => [x + 9, y, m * z])];
  expect("two trefoils alike", which(two(1)), "granny"); expect("a trefoil and its mirror image", which(two(-1)), "reef");
  expect("textbook figure eight", which(c((t) => [(2 + cos(2 * t)) * cos(3 * t), (2 + cos(2 * t)) * sin(3 * t), sin(4 * t)])), "figure eight"); expect("textbook 5_1", which(c((t) => [(2 + cos(5 * t)) * cos(2 * t), (2 + cos(5 * t)) * sin(2 * t), sin(5 * t)])), "5_1");
}
if (!only || only === "bow") {
  const under = [[2.2, -6, -0.2], [0, -7, 0], [-2.2, -6, -0.2]], tip = (id, s) => { const l = frame("bow", "done", "done", 0)[id]; let b = 0; l.forEach((p, i) => { if (i > 45 && i < 150 && s * p[0] > s * l[b][0]) b = i; }); return l.slice(0, b + 1); };
  const pair = (st) => { const F = frame("bow", st, st, 0); return which(closed(F.left, F.right, under)); };
  expect("bow, laces only crossed", pair("crossed"), "no knot"); expect("bow, after the first half", pair("half"), "trefoil"); expect("bow, pulled by its ends", pair("done"), "trefoil"); expect("bow, loops cut at their tips", which(closed(tip("left", -1), tip("right", 1), under)), "reef");
}
if (!only || only === "tie") {
  const nape = [[-5, 9, -12], [0, 10, -14], [5, 9, -12]].reverse(), T = (st) => { const F = frame("tie", st, st, 0); return which(closed(F.narrow, F.wide, nape)); };
  // The published way to tie it is Li Ro Li Co T: to the left in front, to the right behind, to the left in front, up behind and out over the middle, through.
  // Written out as a plain line round a straight one, that must be the same knot.
  const plain = which(closed([[-5, 6, -4], [-1, 0, 0], [0, -3, 0], [0, -30, 0]], [[5, 6, -4], [2, 0, 1], [-2, -2, 1], [-2, -2, -1], [2, -3, -1], [2, -3, 2], [-2, -3, 2], [-3, -3, 0], [-1, 0, -3], [0, 3, -3], [0, 3, 1], [0, 0, 1.5], [0, -5, 1.5], [0, -30, 1.5]], nape));
  expect("tie, before it goes through", T("front"), "no knot"); expect("four-in-hand as published, Li Ro Li Co T", plain, "trefoil"); expect("tie, done", T("done"), plain);
}
if (!only || only === "windsor") {
  const nape = [[-5, 9, -12], [0, 10, -14], [5, 9, -12]].reverse(), T = (st) => { const F = frame("windsor", st, st, 0); return which(closed(F.narrow, F.wide, nape)); };
  // Published as Li Co Ri Lo Ci Ro Li Co T. As a plain line: in front to the left; up behind and out over the middle; down in front to the right; behind to the left; up in front and in over the middle; out behind on the right; in front to the left; up behind and out; through.
  const sides = (last) => which(closed([[-5, 6, -4], [-1, 0, 0], [0, -3, 0], [0, -30, 0]], [[5, 6, -4], [2, 0, 1], [-2, -2, 1], [-2.5, -2, -1], [0, 2, -1], [0, 2.4, 0.6], [0.3, 1, 2], [3, -2, 2], [3, -2.5, -2], [-3, -2.5, -2], [-3, -2, 3], [-0.4, 2, 3], [-0.3, 2.6, 0.3], [-0.2, 2, -3], [3.5, -1.5, -3], [3.5, -1.5, 5], [-3.5, -1.5, 5], [-3.5, -1.5, -4], [0, 2, -4], [0, 3.4, 0], ...last], nape));
  const plain = sides([[0, 2, 4], [0, -5, 4], [0, -30, 4]]);
  expect("windsor, the end over the band and not through it", sides([[0, 2, 6], [0, -5, 6], [0, -30, 6]]), T("over")); expect("windsor, done, against Li Co Ri Lo Ci Ro Li Co T", T("done"), plain); expect("windsor, before it is pulled tight", T("down"), plain);
}
if (!only || only === "bowtie") {          // the shoelace bow's tests once more, on the cloth
  const nape = [[-5, 9, -12], [0, 10, -14], [5, 9, -12]].reverse(), pair = (st) => { const F = frame("bowtie", st, st, 0); return which(closed(F.short, F.long, nape)); }, tip = (id, s) => { const l = frame("bowtie", "done", "done", 0)[id]; let b = 40; l.forEach((p, i) => { if (i > 40 && s * p[0] > s * l[b][0]) b = i; }); return l.slice(0, b + 1); };
  expect("bow tie, ends only crossed", pair("crossed"), "no knot"); expect("bow tie, after the first half", pair("half"), "trefoil"); expect("bow tie, the short end folded", pair("fold"), "trefoil"); expect("bow tie, pulled by its ends", pair("done"), "trefoil"); expect("bow tie, loops cut at their tips", which(closed(tip("short", -1), tip("long", 1), nape)), "reef");
}
if (!only || only === "bowline") {
  // a braid of three strings, closed into a ring: 6_3 as it stands in the tables
  const braid = (word) => { const at = [0, 1, 2], way = at.map(() => []); word.forEach((g, i) => { const j = Math.abs(g) - 1, up = at.indexOf(j), lo = at.indexOf(j + 1); for (let k = 0; k < 8; k++) at.forEach((r, s) => { const t = k / 8, m = s === up ? j + t : s === lo ? j + 1 - t : r, h = (s === up ? 1 : s === lo ? -1 : 0) * Math.sign(g) * Math.sin(Math.PI * t), a = ((i + t) / word.length) * 2 * Math.PI; way[s].push([(3 + m) * Math.cos(a), (3 + m) * Math.sin(a), h]); }); at[up] = j + 1; at[lo] = j; }); const c = []; let s = 0; do { c.push(...way[s]); s = at[s]; } while (s); return c; };
  expect("textbook 6_3, a braid", which(braid([1, 1, -2, 1, -2, -2])), "6_3");
  // The bowline in words: a small loop, the end up through it, behind the long part, down through it again. Written out as a plain line; h: is the side that goes to the post on top?
  const plain = (h) => which([[0, 12, 0], [0, 4, 0], [-1.6, 2, 0], [0, 0, 0], [1.6, 2, 0], [0.3, 4.4, h], [-3, 5, h], [-5, 0, 0], [-4, -8, 0], [3, -8, 0], [1, -2, -1.5], [0.7, 1.6, -1.5], [0.8, 2.2, 1.6], [2, 6, 1.6], [2, 7, -1.5], [-2, 7, -1.5], [-2, 6, 3], [-0.6, 2.4, 3], [-0.5, 2, -1.5], [-0.5, -3, -1.5], [-0.5, -4, 30], [0, 30, 30]].flatMap((p, i, a) => { const q = a[(i + 1) % a.length]; return [0, 0.25, 0.5, 0.75].map((k) => util.mix(p, q, k).map((x, j) => x + 1e-4 * Math.sin(i * 3.1 + j + k))); }));
  const F = frame("bowline", "done", "done", 0).rope, e = F[F.length - 1];
  expect("bowline in words, as a plain line", plain(1), "6_3"); expect("the same with the small loop the wrong way over", plain(-1), "trefoil"); expect("bowline, done", which([...F, [e[0], 30, e[2] - 1], [0, 30, -60], [0, 20, -80]]), "6_3");
}
if (bad.length) { console.log(`\n${bad.length} problems:`); for (const b of bad) console.log(" - " + b); process.exit(1); } console.log("all fine");
