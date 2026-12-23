// Ties: flat cloth, a line that also knows which way its good side faces and how wide it may lie.
import { FREE, add, blend, clamp, cut, dense, ease, even, len, lengthOf, lerp, mix, nb, part, slack, sub, through, unit } from "./lines.js";

// ------------------------------------------------------------ two moves that every tie is made of
const piece = (d, a, b) => cut(cut(d, b).reverse(), b - a).reverse();
const onto = (head, q) => [...dense([...head, q[0], q[Math.min(q.length - 1, 10)]], head.length), ...q];          // points, then a line that is already smooth
export const lay = (c, total, n) => even(dense(c), total, n);
const OVER = [nb(0, -1.6, 3.4, [0, 0, 1], 4.5), nb(0, -5, 3.8, [0, 0, 1], 7), nb(0, -20, 3.5, [0, 0, 1]), nb(0, -80, 3, [0, 0, 1])];
const shift = (p, o) => [p[0] + o[0], p[1] + o[1], p[2] + o[2], ...p.slice(3)];
// The end goes up behind and out over the top: it hangs on the left in a J whose short side grows until the tip is up through the loop.
//   head   the way so far;  side, mid   the last bend on the left, and the first point behind;  way   up behind and over the top
//   o      how far all that lies from where it lies in the four-in-hand;  deep  how far down it may hang
export function rise({ head, side, mid, way, total, n = 161, o = [0, 0, 0], over = OVER, deep = 60 }) {
  const O = (q) => [q[0] + o[0], q[1] + o[1], q[2] + o[2]], c = Array.from({ length: deep / 2 - 3 }, (_, i) => nb(-3.9 + o[0], -deep + i * 2, 0.6 + o[2], [1, 0, 0], 6));
  const RISE = dense([...c, shift(nb(-3.8, -5.2, -1.3, [0.97, 0, -0.25], 2.2), o), shift(nb(-2.8, -3.4, -1.8, [0.3, 0, -0.95], 2.1), o), ...way(), ...over]); let l = 0; const ROSE = RISE.map((p, i) => (l += i ? len(sub(p, RISE[i - 1])) : 0));
  const rose = (y) => { y += o[1]; const i = RISE.findIndex((p) => p[1] > y); return ROSE[i - 1] + ((y - RISE[i - 1][1]) / (RISE[i][1] - RISE[i - 1][1])) * (ROSE[i] - ROSE[i - 1]); }, ENTER = rose(-2.4);
  const jay = (h, tip) => {                                      // h: how far it hangs;  tip: how far up the other side it is (null: just turned up)
    const f = ease(h / 6), y = -3.4 - h, e = 1 - ease((h - 3) / 4), a = lerp(rose(Math.min(-7.5, y + 0.9)), ENTER, e), m = mid(), P = (q, n, w, k) => { q = O(q); return [...mix(m, [...q, ...n, w], k).slice(0, 3), ...unit(mix(m.slice(3, 6), n, k)), lerp(m[6], w, k)]; };
    // nearly through, what is left sticks out to the side and is drawn in; before that it hangs down
    const g = clamp(h / 1.6), r2 = side(), E = (q, n, w) => (A) => [...mix(A, [...O(q), ...unit(n), w], e).slice(0, 3), ...unit(mix(A.slice(3, 6), unit(n), e)), lerp(A[6], w, e)], c0 = P([-4.9, y, 0.8], [0, -1, 0], lerp(2.4, 9, part(h, 5, 11)), f);
    const p0 = E([-3.1 - 0.3 * h, -3.1 - 0.15 * h, 0.2 + 1.2 * g], [-1 + 0.8 * g, 0, 0.1 + 0.8 * g], 3)(r2), p1 = E([-3.2 - 0.5 * h, -3.2 - 0.25 * h, 0.1], [-1, 0, 0], 3)(P([-5.0, y + h * 0.75, 1.9], [-1, 0, 0], 3, clamp(f * 1.6))), p3 = E([-2.8 - 0.34 * h, -3.3 - 0.2 * h, -1.0 - 0.4 * g], [-0.7 + 0.4 * g, 0, -0.8], 2.8)(c0);
    const w = ease(part(h, 5, 9)), p2 = mix(mix(p1, p3, 0.5), P([-5.7, y + h * 0.3, 1.1], [-1, 0, 0], FREE, f), w);
    return onto([...head().slice(0, -1), p0, ...(h > 0.5 ? [p1] : []), ...(h > 5 ? [p2] : []), p3], piece(RISE, a, Math.max(a + 0.3, tip ?? a + 0.3)));
  };
  const START = (() => { let lo = 5, hi = deep - 10; for (let i = 0; i < 24; i++) { const h = (lo + hi) / 2; if (lengthOf(jay(h)) < total) lo = h; else hi = h; } return rose(-2.5 - lo) + 0.3; })();
  const END = (() => { let lo = START, hi = START + deep * 1.5; for (let i = 0; i < 24; i++) { const t = (lo + hi) / 2; if (lengthOf(jay(0, t)) < total) lo = t; else hi = t; } return lo; })();
  return { at: (k) => { const lie = (h) => jay(h, lerp(START, END, k)); return lay(lie(slack(lie, total, total)), total, n); } };
}
// The end goes down through something: the slack stands up in an arch at `from` and is drawn in.
//   D  the way the arch stands up;  O  from its near side to its far side;  top  how the good side faces up there
export function dive({ head, track, from, total, n = 161, D = unit([0, 0.62, 0.78]), O = unit([0, -0.78, 0.62]), top = [[0, 1, 0], [0, 0.3, 1]] }) {
  const t = dense(track()), L = lengthOf(t), nD = [-O[0], -O[1], -O[2]];
  const P = (d, o, m, w) => nb(...add(add(from, D, d), O, o), m, w), arch = (h) => { const o = clamp(h / 3); return h > 1 ? [P(h * 0.5, -0.75 * o, nD, 5), P(h, -0.6 * o, top[0], 7), P(h, 0.6 * o, top[1], 7), P(h * 0.5, 0.75 * o, O.map((x) => x), 5)] : []; };
  return (k) => { const q = cut(t, lerp(1, L, k)), lie = (h) => onto([...head(), ...arch(h)], q); return lay(lie(slack(lie, total, total)), total, n); };
}

// ------------------------------------------------------------ a tie, four-in-hand
// Seen as in a mirror: x to the right, y up from the throat, z towards the viewer; the chest is behind z = -2.4. "wide" comes round
// the neck on the right, "narrow" on the left. Points carry the way the good side faces and how wide the cloth may lie there.
const WIDE = 64, SLIM = 40, WP = 161, SP = 101;
// s: 0 loose, 1 pulled tight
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
const MID = (s) => nb(lerp(-2.7, -1.85, s), lerp(-3.3, -0.7, s), lerp(-1.0, -0.8, s), [-0.7, 0, -0.7], lerp(3, 2.6, s));
const UP1 = rise({ head: round3, side: () => R2(0), mid: () => MID(0), way: () => UPB(0), total: WIDE }), up4 = UP1.at;
const down5 = dive({ head: () => [...round3(), MID(0), ...UPB(0).slice(0, 4)], track: () => [UPB(0)[4], ...DOWN(0)], from: [0, 2.9, 1.0], total: WIDE });
const drape = () => wide([...round3(), MID(0), ...UPB(0), ...OVER]), lift = () => wide([...round3(), MID(0), ...UPB(0).slice(0, 4), nb(0, 3.4, 4, [0, 1, 0.1], 5), nb(0, 3.2, 9, [0, 1, 0.3], 7), nb(0, 1.5, 12.5, [0, 0.5, 1], 7), nb(0, -3, 13.5, [0, 0, 1]), nb(0, -60, 13.5, [0, 0, 1])]);
const tight = (s) => wide([...T1(s), R1(s), B1(s), S1(s), ...F1(s), R2(s), MID(s), ...UPB(s), ...DOWN(s)]);
export const TIE = {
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

