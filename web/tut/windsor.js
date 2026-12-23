// A Windsor: the wide end goes round both sides of the loop, so the knot comes out thick and even.
import { FREE, add, blend, dense, ease, even, lerp, mix, nb, part, through, unit } from "./lines.js";
import { dive, lay, rise } from "./knots-ties.js";

const WIDE = 94, SLIM = 28, WP = 283, SP = 85;
const at = (a, b) => (s) => { const m = mix(a, b, s); return [...m.slice(0, 3), ...unit(m.slice(3, 6)), m[6]]; };          // loose, tight
const neck = (sg) => [at(nb(sg * 6.3, 6.2, -8.2, [sg, 0.3, 0], 3), nb(sg * 6.3, 6.2, -8.2, [sg, 0.3, 0], 3)), at(nb(sg * 5.7, 5.0, -4.4, [sg * 0.8, 0, 0.6], 3.2), nb(sg * 5.4, 5.2, -4.4, [sg * 0.8, 0, 0.6], 3.2)), at(nb(sg * 4.2, 2.6, -1.6, [sg * 0.35, 0.1, 1], 2.6), nb(sg * 2.9, 3.25, -1.6, [sg * 0.35, 0.1, 1], 2.2))];
const N = [...neck(-1), at(nb(-1.8, -1.0, 0.2, [-0.1, 0, 1], 1.9), nb(-0.9, 0.6, -0.1, [-0.1, 0, 1], 1.5)), at(nb(-0.3, -3.6, 0.5, [0, 0, 1], 2.2), nb(-0.1, -1.8, 0.2, [0, 0, 1], 1.9)), at(nb(0, -7, 0.5, [0, 0, 1], 3), nb(0, -5, 0.1, [0, 0, 1], 2.6)), at(nb(0, -12, 0, [0, 0, 1]), nb(0, -12, -0.4, [0, 0, 1])), at(nb(0, -40, -0.6, [0, 0, 1]), nb(0, -40, -0.8, [0, 0, 1]))];
const P = (x, y, z, n, w, X, Y, Z, M = n, U = w) => at(nb(x, y, z, n, w), nb(X, Y, Z, M, U));
// the way of the wide end, in the order it is laid
const W = {
  neck: neck(1),
  li: [P(1.9, -0.8, 0.9, [0.1, 0, 1], 2.4, 0.9, 0.7, 0.35, [0.1, 0, 1], 1.7), P(-0.4, -3.0, 1.35, [0, 0, 1], 2.8, -0.3, -1.0, 0.55, [0, 0, 1], 2.4)],
  left: [P(-2.7, -3.8, 0.55, [-1, 0, 0], 2.5, -1.6, -1.35, 0.1, [-1, 0, 0], 2.1)],
  co: [P(-1.7, -1.6, -0.45, [-0.2, 0, -1], 2.0, -0.95, -0.05, -0.55, [-0.2, 0, -1], 1.7), P(-0.2, 1.0, -0.8, [0, 0.1, -1], 2.2, 0, 1.4, -0.9, [0, 0.1, -1], 1.7), P(0.5, 2.6, -0.3, [0, 0.8, -0.6], 1.9, 0.15, 2.5, -0.6, [0, 0.8, -0.6], 1.4), P(0.7, 2.6, 1.0, [0, 0.95, 0.3], 1.8, 0.35, 2.45, 0.5, [0, 0.95, 0.3], 1.5)],
  ri: [P(1.9, 0.4, 1.9, [0.1, 0.2, 1], 2.3, 1.2, 0.9, 0.95, [0.1, 0.2, 1], 1.9), P(2.9, -2.2, 1.8, [0.4, 0, 1], 2.6, 1.6, -0.6, 0.85, [0.4, 0, 1], 2.2)],
  right: [P(3.5, -3.9, 0.6, [1, 0, 0], 2.8, 1.7, -1.4, 0.15, [1, -0.3, 0], 2.2)],
  lo: [P(2.7, -4.4, -0.5, [0.7, 0, -1], 2.9, 1.4, -1.6, -0.65, [0.7, 0, -1], 2.0), P(0.2, -4.6, -0.9, [0, 0, -1], 3.0, 0.1, -1.5, -0.85, [0, 0, -1], 2.1), P(-2.5, -4.6, -1.1, [-0.6, 0, -1], 2.7, -1.6, -1.6, -1.0, [-0.6, 0, -1], 2.0)],
  left2: [P(-3.7, -3.9, 0.5, [-1, 0, 0], 2.8, -2.05, -1.3, 0.1, [-1, -0.3, 0], 2.2)],
  ci: [P(-2.6, -1.4, 2.0, [-0.3, 0, 1], 2.6, -1.5, -0.1, 1.05, [-0.3, 0, 1], 2.1), P(-1.1, 1.6, 2.2, [-0.1, 0.3, 1], 2.2, -0.7, 1.7, 1.15, [-0.1, 0.3, 1], 1.7), P(-0.5, 3.3, 1.1, [0, 0.95, 0.3], 1.9, -0.3, 2.95, 0.55, [0, 0.95, 0.3], 1.5), P(-0.3, 3.3, -0.5, [0, 0.8, -0.6], 1.9, -0.2, 2.9, -0.8, [0, 0.8, -0.6], 1.5)],
  ro: [P(0.5, 0.7, -1.4, [0, 0, -1], 2.2, 0.4, 1.1, -1.25, [0, 0, -1], 1.9), P(2.2, -2.4, -1.5, [0.2, 0, -1], 2.6, 1.3, -0.6, -1.25, [0.2, 0, -1], 2.2), P(3.7, -3.4, -1.0, [0.8, 0, -1], 2.8, 2.2, -1.1, -0.8, [0.8, 0, -1], 2.4)],
  right2: [P(4.4, -3.7, 0.3, [1, 0, 0], 2.9, 2.6, -0.7, 0.15, [1, -0.3, 0], 2.9)],
  band: [P(2.7, -3.0, 2.7, [0.6, 0, 1], 3.3, 1.75, -0.1, 1.5, [0.6, -0.2, 1], 3.7), P(0, -2.7, 3.2, [0, 0, 1], 3.8, 0, 0.25, 1.95, [0, -0.05, 1], 4.4), P(-2.8, -3.0, 2.6, [-0.6, 0, 1], 3.3, -1.75, 0, 1.5, [-0.6, -0.2, 1], 3.7)],
  left3: [P(-4.6, -3.3, 0.3, [-1, 0, 0], 2.9, -2.8, -0.4, 0.1, [-1, -0.3, 0], 2.9)],
  up: [P(-3.8, -3.0, -1.2, [-0.8, 0, -1], 2.8, -2.4, -0.7, -0.95, [-0.8, 0, -1], 2.4), P(-2.4, -2.4, -1.9, [-0.3, 0, -1], 2.6, -1.4, -0.4, -1.4, [-0.3, 0, -1], 2.2), P(0, 0.9, -2.0, [0, 0.1, -1], 2.4, 0, 1.6, -1.6, [0, 0.1, -1], 1.8), P(0, 3.8, -1.1, [0, 0.8, -0.6], 2.1, 0, 3.4, -1.1, [0, 0.8, -0.6], 1.6), P(0, 3.95, 1.3, [0, 0.95, 0.3], 2.1, 0, 3.4, 0.75, [0, 0.95, 0.3], 1.6), P(0, 1.9, 2.7, [0, 0.35, 1], 2.4, 0, 1.6, 1.6, [0, 0.35, 1], 2.0)],
  t: [P(0, -0.6, 2.6, [0, 0, 1], 2.7, 0, 0, 1.5, [0, 0, 1], 2.4), P(0, -3.2, 2.5, [0, 0, 1], 2.9, 0, -1.6, 1.3, [0, 0, 1], 2.2), P(0, -6.2, 2.3, [0, 0, 1], 3.6, 0, -3.8, 1.2, [0, 0, 1], 3.0), P(0, -10, 1.6, [0, 0, 1], 6, 0, -7.4, 1.0, [0, 0, 1], 5.4), P(0, -17, 0.9, [0, 0, 1], FREE, 0, -16, 0.7), P(0, -30, 0.4, [0, 0, 1], FREE, 0, -30, 0.3), P(0, -90, 0.2, [0, 0, 1], FREE, 0, -90, 0.1)],
};
const ORDER = Object.keys(W);
const upto = (name, s) => ORDER.slice(0, ORDER.indexOf(name) + 1).flatMap((k) => W[k].map((f) => f(s)));
const slim = (s) => even(dense(N.map((f) => f(s))), SLIM, SP), wide = (c) => even(dense(c), WIDE, WP);
const width = { wide: (s) => (s > WIDE - 5 ? Math.max(0.1, (WIDE - s) * 1.8) : lerp(3.4, 9, part(s, 40, WIDE - 5))), narrow: (s) => (s > SLIM - 2.4 ? Math.max(0.1, (SLIM - s) * 1.8) : lerp(3.4, 4.6, part(s, 14, SLIM - 3))) };

// ------------------------------------------------------------ from one turn to the next; L: how loosely it is tied (0 loose, 1 tight)
const L = 0.4, HANG = -100, hang = (x, y, z, n = [0, 0, 1], dx = 0) => [nb(x + dx * 0.4, y - 4, z, n, 7), nb(x + dx * 0.8, y - 10, z, n), nb(x + dx, y - 20, z, n), nb(x + dx, y + HANG, z, n)];
const to = (k, i) => { const l = upto(k, L); return i ? l.slice(0, i) : l; }, one = (k, i) => W[k][i](L), all = (k) => W[k].map((f) => f(L));
const A0 = () => [...to("neck"), nb(3.6, -2.5, 0.4, [0.1, 0, 1], 4.5), ...hang(4.0, -5, 0.5)];
const A1 = () => [...to("li"), nb(-2.4, -4.2, 1.4, [-0.2, 0, 1], 4), ...hang(-4.4, -6.5, 1.4, [-0.15, 0, 1], -2)];
const over1 = [nb(0.7, -1.6, 3.6, [0, 0, 1], 4), nb(0.9, -5, 4, [0, 0, 1], 7), nb(1, -20, 3.7, [0, 0, 1]), nb(1, -110, 3.2, [0, 0, 1])], way1 = () => [...all("co"), nb(0.7, 1.0, 2.4, [0, 0.35, 1], 2.4)];
const up1 = rise({ head: () => to("left"), side: () => nb(-2.7, -2.4, 0.9, [-1, 0, 0.3], 2.1), mid: () => nb(-2.4, -2.9, -0.7, [-0.7, 0, -0.7], 2.2), way: way1, total: WIDE, n: WP, deep: 104, o: [0.5, 0.1, 0], over: over1 }).at;
const A2 = () => [...to("left"), ...way1(), ...over1];
const A3 = () => [...to("ri"), nb(3.0, -3.8, 1.8, [0.3, 0, 1], 4), ...hang(4.6, -6.5, 1.8, [0.15, 0, 1], 2)];
const A4 = () => [...to("lo"), nb(-3.0, -5.0, -1.0, [0, 0, -1], 4), ...hang(-5, -7, -0.9, [0, 0, -1], -2)];
const track5 = () => [one("ci", 2), one("ci", 3), ...all("ro"), nb(3.6, -4.4, -1.0, [0.2, 0, -1], 4), ...hang(5, -7, -0.9, [0, 0, -1], 2)];
// the end swings up on the left until it stands above the knot, then bends back over it
const D5 = unit([0, 0.78, 0.62]), O5 = unit([0, 0.62, -0.78]), F5 = [-0.5, 3.4, 1.0], on5 = (d, o, n, w = 7) => nb(...add(add(F5, D5, d), O5, o), n, w), front5 = O5.map((x) => -x);
const down5 = dive({ head: () => to("ci").slice(0, -2), track: track5, from: F5, D: D5, O: O5, top: [[0, 0.3, 1], [0, 1, 0]], total: WIDE, n: WP });
const side5 = () => [...to("left2"), nb(-4.8, -1.8, 2.2, [-0.2, 0, 1], 4), nb(-9, 0.5, 4.5, [0, -0.2, 1], 6), nb(-20, 6, 9, [0, -0.3, 1]), nb(-90, 45, 40, [0, -0.3, 1])], high5 = () => [...to("ci", -2), on5(4, -0.7, front5), on5(10, -0.7, front5), on5(100, -0.7, front5)], back5 = () => [...to("ci", -2), on5(4, -0.7, front5), on5(17, -0.7, front5), on5(20.5, 0.6, D5), on5(21.5, 6, D5), on5(20, 80, D5)];
const A5 = () => [...to("ci").slice(0, -2), ...track5()];
const swing = nb(2.7, -2.4, 2.8, [0.6, 0, 1], 3);
const A6 = () => [...to("right2"), swing, one("band", 1), nb(-3.0, -4.0, 2.9, [-0.2, 0, 1], 4.2), ...hang(-5, -6.6, 2.4, [-0.15, 0, 1], -2)];
const over2 = [nb(0, -1.6, 4.2, [0, 0, 1], 4.5), nb(0, -5, 4.6, [0, 0, 1], 7), nb(0, -20, 4.3, [0, 0, 1]), nb(0, -110, 3.8, [0, 0, 1])];
const up2 = rise({ head: () => to("left3"), side: () => one("left3", 0), mid: () => one("up", 0), way: () => all("up").slice(1), total: WIDE, n: WP, deep: 104, o: [-0.8, 0.8, -0.4], over: over2 }).at;
const A7 = () => [...to("up"), ...over2];
const down8 = dive({ head: () => to("up").slice(0, -1), track: () => [one("up", 5), ...all("t")], from: [0, 3.4, 1.6], total: WIDE, n: WP });
const lift8 = () => [...to("up").slice(0, -1), nb(0, 3.8, 4.4, [0, 1, 0.1], 5), nb(0, 3.5, 9, [0, 1, 0.3], 7), nb(0, 1.5, 12.5, [0, 0.5, 1], 7), nb(0, -3, 13.5, [0, 0, 1]), nb(0, -110, 13.5, [0, 0, 1])];
const settle = (a, b, k) => even(a.map((q, i) => mix(q, b[i], k)), WIDE, WP);          // the same way but for a little
const paced = (keys, stops, k) => { let i = 0; while (i < stops.length - 2 && k > stops[i + 1]) i++; return blend(keys[i], keys[i + 1], ease(part(k, stops[i], stops[i + 1]))); };
const turn = (keys, k) => through(keys.map((c) => wide(c)), k), tight = (s) => wide(upto("t", lerp(L, 1, s))), nar = (s) => slim(lerp(L, 1, s));
export const WINDSOR = {
  states: ["loose", "crossed", "up", "right", "behind", "through", "front", "over", "down", "done"], len: WIDE, knotAt: 48,
  strands: { narrow: { thick: 0.22, len: SLIM }, wide: { thick: 0.26, len: WIDE } }, width,
  at: {
    "loose>crossed": (k) => ({ narrow: nar(0), wide: turn([A0(), [...to("neck"), nb(2.0, -2, 1.9, [0, 0, 1], 5), ...hang(0.6, -5, 3.2)], A1()], k), hold: { right: [["wide", 27, 0, 0.5]], left: [["wide", 31, 0.6, 1]] } }),
    "crossed>up": (k) => ({ narrow: nar(0), wide: k < 0.25 ? blend(wide(A1()), up1(0), ease(k / 0.25)) : k < 0.95 ? up1(ease((k - 0.25) / 0.7)) : settle(up1(1), wide(A2()), ease((k - 0.95) / 0.05)), hold: { right: [["wide", WIDE - 3, 0.66, 1]], left: [["wide", WIDE - 3, 0, 0.5]] } }),
    "up>right": (k) => ({ narrow: nar(0), wide: turn([A2(), [...to("co"), nb(1.4, 0.8, 2.6, [0.1, 0.2, 1], 3), nb(2.4, -3, 3, [0.2, 0, 1], 5), ...hang(3, -5, 3, [0.1, 0, 1], 1)], A3()], k), hold: { right: [["wide", 44, 0, 1]] } }),
    "right>behind": (k) => ({ narrow: nar(0), wide: turn([A3(), [...to("ri"), one("right", 0), nb(4.4, -5.6, 0.2, [1, 0, 0], 4), ...hang(5.6, -8, 0.2, [1, 0, 0], 1)], [...to("right"), one("lo", 0), nb(0.9, -5.0, -1.3, [0, 0, -1], 4.5), ...hang(0.2, -7, -1.7, [0, 0, -1])], A4()], k), hold: { right: [["wide", 47, 0, 0.42]], left: [["wide", 50, 0.62, 1]] } }),
    "behind>through": (k) => ({ narrow: nar(0), wide: k < 0.7 ? paced([wide(A4()), wide([...to("left2"), nb(-4.4, -5.5, 1.6, [-0.6, 0, 1], 5), ...hang(-5.4, -8, 2.4, [-0.4, 0, 1], -1)]), wide(side5()), wide(high5()), wide(back5()), down5(0)], [0, 0.1, 0.38, 0.51, 0.6, 0.7], k) : k < 0.95 ? down5(ease((k - 0.7) / 0.25)) : settle(down5(1), wide(A5()), ease((k - 0.95) / 0.05)), hold: { left: [["wide", 56, 0, 0.12], ["wide", WIDE - 3, 0.14, 0.36]], right: [["wide", WIDE - 3, 0.46, 0.7], ["wide", WIDE - 3, 0.84, 1, 2.3]] } }),
    "through>front": (k) => ({ narrow: nar(0), wide: turn([A5(), [...to("right2"), nb(5.2, -5.4, 1.4, [1, 0, 0.3], 4), ...hang(6.8, -7.5, 2, [1, 0, 0.2], 1)], [...to("right2"), swing, nb(1.0, -4.2, 3.6, [0, 0, 1], 5), ...hang(0.4, -7, 4)], A6()], k), hold: { right: [["wide", 68, 0, 0.5]], left: [["wide", 71, 0.7, 1]] } }),
    "front>over": (k) => ({ narrow: nar(0), wide: k < 0.25 ? blend(wide(A6()), up2(0), ease(k / 0.25)) : k < 0.95 ? up2(ease((k - 0.25) / 0.7)) : settle(up2(1), wide(A7()), ease((k - 0.95) / 0.05)), hold: { right: [["wide", WIDE - 3, 0.62, 1]], left: [["wide", WIDE - 3, 0, 0.44]] } }),
    "over>down": (k) => ({ narrow: nar(0), wide: k < 0.42 ? through([wide(A7()), wide(lift8()), down8(0)], k / 0.42) : k < 0.95 ? down8(ease((k - 0.42) / 0.53)) : settle(down8(1), tight(0), ease((k - 0.95) / 0.05)), hold: { right: [["wide", WIDE - 3, 0, 0.3], ["wide", WIDE - 3, 0.64, 1, 2.3]] } }),
    "down>done": (k) => ({ narrow: nar(ease(k)), wide: tight(ease(k)), hold: { right: [["wide", "knot", 0, 0.75]], left: [["narrow", 22, 0, 1]] } }),
  },
};
