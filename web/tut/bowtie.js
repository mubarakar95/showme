// A bow tie: a shoelace bow in flat cloth that widens, narrows and widens again towards each end.
import { rise } from "./knots-ties.js";
import { FREE, blend, dense, ease, even, len, lerp, mix, nb, part, through, unit } from "./lines.js";

const SHORT = 35.1, LONG = 47, SP = 135, LP = 189;
const at = (a, b) => (s) => { const m = mix(a, b, s); return [...m.slice(0, 3), ...unit(m.slice(3, 6)), m[6]]; };
const P = (x, y, z, n, w, X = x, Y = y, Z = z, M = n, U = w) => at(nb(x, y, z, n, w), nb(X, Y, Z, M, U));
const neck = (sg) => [P(sg * 6.3, 6.2, -8.2, [sg, 0.3, 0], 2.2), P(sg * 5.7, 5.0, -4.4, [sg * 0.8, 0, 0.6], 2.2, sg * 5.4, 5.2, -4.4), P(sg * 3.8, 3.4, -1.7, [sg * 0.35, 0.1, 1], 2.0, sg * 2.6, 4.4, -2.0)];
// the first half knot. h: 0 loose, 1 tight
const A = { neck: neck(-1), under: [P(-1.75, 1.09, -0.22, [-0.1, 0, 1], 1.5, -0.89, 4.21, -1.48, [-0.1, 0, 1], 1.26), P(-0.64, -1.18, -0.08, [0, 0, 1], 1.27, 0.43, 3.03, -1.7, [0, 0, 1], 1.48)] };
const B = {
  neck: neck(1), over: [P(1.56, 0.72, 0.38, [0.1, 0, 1], 1.72, 0.98, 3.9, -0.94, [0.1, 0, 1], 1.88), P(-0.1, -1.02, 0.29, [0, 0, 1], 2.07, 0.05, 3.23, -1.01, [0, 0, 1], 1.44)],
  left: [P(-2.24, -1.48, 0.1, [-1, 0, 0], 2.27, -1.14, 2.56, -1.39, [-1, 0, 0], 1.36)],
  behind: [P(-1.55, -0.04, -1.14, [-0.2, 0, -0.98], 1.87, -0.74, 3.38, -2.27, [-0.2, 0, -0.98], 1.53), P(0.12, 2.58, -1.61, [0, 0.1, -1], 2.13, 0, 4.38, -2.15, [0, 0.1, -1], 1.55), P(-0.18, 3.54, -0.7, [0, 0.8, -0.6], 1.93, 0.28, 5.13, -1.52, [0, 0.8, -0.6], 1.15)],
};
const run = (o, h, keys) => keys.flatMap((k) => o[k].map((f) => f(h)));
// the bow. b: 0 loose, 1 tight
const FOLD = [P(0.54, 1.7, -0.31, [0, 0, 1], 1.83, 0.9, 1.88, -0.6, [0, 0, 1], 1.33), P(-0.39, 1.53, 0.44, [0, 0, 1], 2.22, -0.48, 2.75, 0.18, [0, 0, 1], 1.16), P(-2.72, 2.54, 1.11, [0, 0, 1], 2.77, -1.4, 3.82, 0.08, [0, 0, 1], 1.67), P(-5, 3.5, 0.65, [0, 0, 1], FREE, -4.4, 3.6, 0.45, [0, 0, 1], FREE), P(-7.4, 3.6, 1.15, [1, 0, 0], FREE, -6.7, 3.6, 0.85, [1, 0, 0], FREE), P(-5, 3.6, 1.85, [0, 0, -1], FREE, -4.4, 3.6, 1.35, [0, 0, -1], FREE), P(-1.72, 3.61, 2.06, [0, 0, -1], 2.32, -1.28, 3.5, 1.15, [0, 0, -1], 1.77), P(0.61, 3.52, 2.25, [0, 0, -1], 2.97, -0, 3.85, 0.75, [0, 0, -1], 1.41), P(2.2, 3.6, 1.95, [0, 0, -1], 3, 1.8, 3.6, 1.25, [0, 0, -1], 2.4), P(5, 3.6, 1.75, [0, 0, -1], FREE, 4.6, 3.6, 1.35, [0, 0, -1], FREE), P(20.15, 2.94, 1.36, [0, 0, -1], 11.95, 20.14, 3.69, 1.74, [0, 0, -1], 11.91)];
const DROP = [P(0.17, 5.92, 0.51, [0, 0.91, 0.41], 1.5, 0.01, 4.98, -0.24, [0, 0.91, 0.41], 1.12), P(-0.29, 5.03, 2.23, [0, 0.37, 0.93], 2.37, 0.11, 4.61, 1.59, [0, 0.37, 0.93], 1.97), P(-0.47, 3.52, 3.09, [0, 0, 1], 2.55, -0.08, 3.15, 1.48, [0, 0, 1], 2.18), P(-0.9, 1.76, 2.87, [0, -0.29, 0.96], 1.88, -0.05, 2.9, 1.49, [0, -0.37, 0.93], 1.56)];
const WRAP = [P(-0.71, 0.32, 0.88, [0, -1, 0.1], 2.06, -0.46, 1.44, 0.72, [0, -1, 0.1], 1.55), P(-1.18, 0.68, -0.08, [0, -0.45, -0.89], 1.22, -1.33, 2.36, -0.09, [0, -0.45, -0.89], 1.4)];
// where the fold of the long end goes, behind the bow, from left to right: its middle, and half the way between its two layers
const TRACK = [[P(-0.4, 2.76, -0.31, [0, 0, 1], 1.49, -0.76, 3.27, -0.33, [0, 0, 1], 1.26), 0.18], [P(0.32, 3.41, -0.04, [0, 0, 1], 1.87, 0.38, 3.66, -0.59, [0, 0, 1], 1.17), 0.2], [P(2.53, 3.54, 0.28, [0, 0, 1], 2.18, 1.84, 3.52, -0.29, [0, 0, 1], 1.85), 0.25], [P(4.8, 3.6, 0.45, [0, 0, 1], FREE, 4.4, 3.6, 0.35, [0, 0, 1], FREE), 0.4], [P(7.2, 3.6, 0.45, [0, 0, 1], FREE, 6.6, 3.6, 0.35, [0, 0, 1], FREE), 0.4]];
const TAIL = [P(-2.7, 3.48, -0.53, [0, 0, 1], 2.65, -1.96, 3.59, -0.09, [0, 0, 1], 2.09), P(-5, 3.6, -0.35, [0, 0, 1], FREE, -4.6, 3.6, -0.35, [0, 0, 1], FREE), P(-20, 3.6, -0.05, [0, 0, 1], FREE, -20, 3.6, -0.05, [0, 0, 1], FREE)];
function bight(b, depth = 1) {
  const pos = depth * (TRACK.length - 1), pt = (x) => { const i = Math.min(TRACK.length - 2, Math.floor(x)), k = x - i; return [mix(TRACK[i][0](b), TRACK[i + 1][0](b), k), lerp(TRACK[i][1], TRACK[i + 1][1], k)]; }, out = [], back = [];
  const tip = Math.max(0, pos - 0.4), both = (x) => { const [q, o] = pt(x); out.push(nb(q[0], q[1], q[2] + o, [0, 0, -1], q[6])); back.unshift(nb(q[0] - (x ? 0 : 0.5), q[1], q[2] - o, [0, 0, 1], q[6])); };
  for (let i = 0; i < tip - 0.35; i++) both(i); both(tip);          // the fold is round: its two layers stay apart until just before the tip
  const [e] = pt(pos); return [...out, nb(e[0], e[1], e[2], [-1, 0, 0], e[6]), ...back];
}
// width of the cloth, by how far it is from the end
const w = (e) => { const T = [[0, 5.4], [1.5, 5.6], [6.8, 2.7], [13.2, 5.8], [19, 2.1], [99, 2.1]]; let i = 0; while (e > T[i + 1][0]) i++; return lerp(T[i][1], T[i + 1][1], ease(part(e, T[i][0], T[i + 1][0]))); };
const width = { short: (s) => w(SHORT - s), long: (s) => w(LONG - s) };
const short = (c) => even(dense(c), SHORT, SP), long = (c) => even(dense(c), LONG, LP);
const shortDone = (b) => [...run(A, 1, ["neck", "under"]), ...FOLD.map((f) => f(b))], longDone = (b, d = 1) => [...run(B, 1, ["neck", "over", "left", "behind"]), ...DROP.map((f) => f(b)), ...WRAP.map((f) => f(b)), ...bight(b, d), ...TAIL.map((f) => f(b))];

// ------------------------------------------------------------ from one step to the next
const B0 = 0.6, hangS = (h) => [...run(A, h, ["neck", "under"]), nb(lerp(0.2, 0.3, h), lerp(-4, 0.6, h), lerp(0, -0.9, h), [0, 0, 1], 3), nb(0.3, lerp(-9, -5, h), lerp(0, -0.8, h), [0, 0, 1]), nb(0.3, -20, -0.8, [0, 0, 1]), nb(0.3, -60, -0.8, [0, 0, 1])];
const S1 = () => [...run(A, 1, ["neck", "under"]), ...FOLD.slice(0, 4).map((f) => f(B0)), nb(-9, 3.8, 0.9, [0, 0, 1]), nb(-14, 3.8, 1.6, [0, 0, 1]), nb(-40, 3.6, 5, [0, 0, 1])], S0 = () => [...run(A, 1, ["neck", "under"]), ...FOLD.slice(0, 2).map((f) => f(B0)), nb(-3.4, 0.4, 0.6, [0, 0, 1], 3), nb(-6.5, -3, 1, [0, 0, 1]), nb(-20, -18, 3, [0, 0, 1])];
const S2 = () => [...run(A, 1, ["neck", "under"]), ...FOLD.slice(0, 5).map((f) => f(B0)), nb(-7.0, 3.7, 3.5, [1, 0, 0]), nb(-6.6, 3.7, 9, [1, 0, 0]), nb(-5, 3.7, 40, [1, 0, 0])];
const L0 = () => [...run(B, 0, ["neck"]), nb(3.6, -2.5, 0.2, [0.1, 0, 1], 3), nb(3.8, -8, 0.3, [0, 0, 1]), nb(4, -20, 0.2, [0, 0, 1]), nb(4, -80, 0.2, [0, 0, 1])];
const L1 = () => [...run(B, 0, ["neck", "over"]), nb(-2.2, -2.4, 0.9, [-0.2, 0, 1], 3), nb(-4.2, -7, 1.1, [-0.1, 0, 1]), nb(-5.6, -16, 1.1, [0, 0, 1]), nb(-6.5, -80, 1.1, [0, 0, 1])];
const SIDE = nb(-2.6, -1.0, 0.5, [-1, 0, 0.3], 1.9), over = [nb(0.7, 3.4, 1.5, [0, 0.3, 1], 2.4), nb(0.9, 0, 2.6, [0, 0, 1], 4), nb(1, -6, 2.6, [0, 0, 1]), nb(1, -80, 2.6, [0, 0, 1])];
const wound = (h) => run(B, h, ["neck", "over", "left", "behind"]), front = (h) => [...wound(h), ...over.map((p) => mix(p, [0.4, p[1] + 1.2, ...p.slice(2)], h))];
const up = rise({ head: () => run(B, 0, ["neck", "over", "left"]), side: () => SIDE, mid: () => nb(-2.2, -1.5, -1.1, [-0.7, 0, -0.7], 1.9), way: () => run(B, 0, ["behind"]).slice(1), over, total: LONG, n: LP, o: [0.7, 1.6, 0] }).at;
const down = () => [...run(B, 0, ["neck", "over"]), SIDE, nb(-3.9, -4.4, 0.8, [-1, 0, 0], 3), nb(-4.2, -9, 0.7, [-1, 0, 0]), nb(-4.2, -80, 0.7, [-1, 0, 0])];
const shoulder = (h) => [...wound(h), nb(1.8, 5.6, -0.6, [0.2, 1, 0.2], 1.9), nb(5.2, 5.0, -0.9, [0.3, 0.9, 0.5], 2.4), nb(9.5, 4.4, -4.2, [0.4, 0.9, 0.3], 4), nb(14, 2.6, -8, [0.6, 0.8, 0.2]), nb(18.5, -1.5, -10.5, [0.9, 0.5, 0.2]), nb(20.5, -6, -11, [1, 0.1, 0.1]), nb(21, -40, -11, [1, 0, 0])];
const beside = (h) => [...wound(h), nb(1.8, 5.8, -0.2, [0.1, 1, 0], 1.9), nb(5.5, 5.8, 1.6, [0, 1, 0], 3), nb(12, 6.0, 3.4, [0, 1, 0]), nb(50, 6, 14, [0, 1, 0])];
const high = () => [...wound(1), nb(0.6, 7, -0.6, [0, 0.3, -1], 2), nb(1.2, 11, 2.5, [0, 0.5, -1], 4), nb(2, 20, 9, [0, 0.6, -1]), nb(5, 60, 38, [0, 0.6, -1])];
const ahead = () => [...wound(1), DROP[0](B0), nb(-0.2, 5.6, 4, [0, 1, 0.2], 3), nb(-0.2, 5, 10, [0, 1, 0]), nb(-0.2, 4, 50, [0, 1, 0])];
const dropped = () => [...wound(1), ...DROP.map((f) => f(B0)), nb(-0.4, 0.2, 2.2, [0, 0, 1], 2.6), nb(-0.4, -5, 2.1, [0, 0, 1]), nb(-0.4, -60, 1.8, [0, 0, 1])];
const aside = () => [...wound(1), ...DROP.map((f) => f(B0)), nb(-1.0, 0.3, 1.6, [0, -0.2, 1], 2), nb(-3.4, -2.6, 0.8, [0, -0.2, 1], 4), nb(-8, -8, 0, [0, -0.2, 1]), nb(-40, -40, -2, [0, -0.2, 1])];
const D0 = 0.03, pushed = (d) => long(longDone(B0, d)), S = (c) => short(c), G = (c) => long(c);
const settle = (a, b, k) => even(a.map((q, i) => mix(q, b[i], k)), LONG, LP), paced = (keys, stops, k) => { let i = 0; while (i < stops.length - 2 && k > stops[i + 1]) i++; return blend(keys[i], keys[i + 1], ease(part(k, stops[i], stops[i + 1]))); };
export const BOWTIE = {
  states: ["loose", "crossed", "up", "half", "fold", "drop", "through", "done"], len: LONG,
  strands: { short: { thick: 0.16, len: SHORT }, long: { thick: 0.16, len: LONG } }, width,
  at: {
    "loose>crossed": (k) => ({ short: S(hangS(0)), long: through([L0(), [...run(B, 0, ["neck"]), nb(2.0, -1.5, 1.4, [0, 0, 1], 3), nb(0.6, -7, 2.2, [0, 0, 1]), nb(0.4, -80, 2.2, [0, 0, 1])], L1()].map(G), k), hold: { right: [["long", 24, 0, 0.5]], left: [["long", 27, 0.6, 1]] } }),
    "crossed>up": (k) => ({ short: S(hangS(0)), long: k < 0.3 ? paced([G(L1()), G(down()), up(0)], [0, 0.18, 0.3], k) : k < 0.92 ? up(ease((k - 0.3) / 0.62)) : settle(up(1), G(front(0)), ease((k - 0.92) / 0.08)), hold: { right: [["long", LONG - 3, 0.66, 1]], left: [["long", LONG - 3, 0, 0.5]] } }),
    "up>half": (k) => { const h = ease(part(k, 0.35, 1)); return { short: S(hangS(h)), long: paced([G(front(h)), G(beside(h)), G(shoulder(h))], [0, 0.35, 0.75], k), hold: { right: [["long", LONG - 8, 0, 1]], left: [["short", 25, 0.3, 1]] } }; },
    "half>fold": (k) => ({ short: through([hangS(1), S0(), S1(), S2(), shortDone(B0)].map(S), k), long: G(shoulder(1)), hold: { left: [["short", SHORT - 2, 0, 0.56], ["short", 20.5, 0.72, 1]], right: [["short", SHORT - 1.5, 0.88, 1]] } }),
    "fold>drop": (k) => ({ short: S(shortDone(B0)), long: through([shoulder(1), high(), ahead(), dropped()].map(G), k), hold: { left: [["short", 20.5, 0, 1]], right: [["long", LONG - 4, 0, 0.3], ["long", LONG - 4, 0.8, 1, 1.6]] } }),
    "drop>through": (k) => ({ short: S(shortDone(B0)), long: k < 0.45 ? paced([G(dropped()), G(aside()), pushed(D0)], [0, 0.2, 0.45], k) : pushed(lerp(D0, 1, ease((k - 0.45) / 0.55))), hold: { left: [["long", LONG - 3, 0, 0.5], ["short", 20.5, 0.64, 1]], right: [["long", 34.5, 0.92, 1]] } }),
    "through>done": (k) => { const b = lerp(B0, 1, ease(k)); return { short: S(shortDone(b)), long: G(longDone(b)), hold: { left: [["short", 20.3, 0, 1]], right: [["long", 34.5, 0, 1]] } }; },
  },
};
