// More knots, in the same terms as knots.js.
import { DATA, LEN, POINTS, RADIUS, STAGES as MOMENTS, STEP } from "./bowline.js";
import { clamp, dense, even, mix } from "./lines.js";

// ------------------------------------------------------------ a bowline
// A rope round a post. How it runs was worked out beforehand by tying it (tools/tie_rope.mjs); this only plays it back.
const shots = (() => {                                           // the first moment, then what moves from each to the next
  const b = atob(DATA), byte = (i) => (b.charCodeAt(i) << 24) >> 24, m = 3 * Math.ceil(POINTS / 2), at = Array.from({ length: m }, (_, j) => b.charCodeAt(2 * j) | (byte(2 * j + 1) << 8)), out = [];
  for (let o = m; ; o += m) { out.push(Array.from({ length: m / 3 }, (_, i) => at.slice(3 * i, 3 * i + 3).map((x) => x * STEP))); if (o + m >= b.length) return out; for (let j = 0; j < m; j++) at[j] += byte(o + m + j); }
})();
const STAGES = Object.keys(MOMENTS), FIRST = Object.fromEntries(STAGES.map((s, i) => [s, STAGES.slice(0, i).reduce((a, x) => a + MOMENTS[x], 0)]));
const kept = new Map(), shot = (i) => { let l = kept.get(i); if (!l) { l = even(dense(shots[i]), LEN, POINTS); kept.set(i, l); } return l; };
const play = (stage, k) => { const x = clamp(k) * MOMENTS[stage], i = Math.min(MOMENTS[stage] - 1, Math.floor(x)), o = FIRST[stage] + i; return even(mixAll(shot(o), shot(o + 1), x - i), LEN, POINTS); };
const mixAll = (a, b, k) => a.map((q, i) => mix(q, b[i], k));
const HOLD = {                                                   // the left hand keeps the small loop, the right one works the end
  hole: { left: [["rope", 17, 0, 1]], right: [["rope", 38, 0, 0.9]] },
  up: { left: [["rope", 52, 0, 1]], right: [["rope", LEN - 1.6, 0, 0.55], ["rope", LEN - 1.2, 0.84, 1, 1.6]] },
  round: { left: [["rope", 52, 0, 0.3], ["rope", LEN - 1.2, 0.72, 1, 1.4]], right: [["rope", LEN - 1.6, 0, 0.42]] },          // the end changes hands behind the long part
  down: { left: [["rope", LEN - 1.2, 0, 0.3], ["rope", 52, 0.62, 1, 1.4]], right: [["rope", LEN - 1.6, 0.7, 1, 1.8]] },
  done: { left: [["rope", 13, 0, 1]], right: [["rope", 78, 0, 1]] },
};
export const BOWLINE = {
  len: LEN, states: ["loose", ...STAGES], strands: { rope: { radius: RADIUS } },
  at: Object.fromEntries(STAGES.map((s, i) => [`${i ? STAGES[i - 1] : "loose"}>${s}`, (k) => ({ rope: play(s, k), hold: HOLD[s] })])),
};
