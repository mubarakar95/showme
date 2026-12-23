// Lines of fixed length, the maths behind the knots (knots.js, knots-more.js). All in cm. Nothing here draws.

export const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s], sub = (a, b) => add(a, b, -1);
export const len = (a) => Math.hypot(a[0], a[1], a[2]), unit = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const lerp = (a, b, k) => a + (b - a) * k, mix = (a, b, k) => a.map((x, i) => lerp(x, b[i], k)), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); }, part = (k, a, b) => clamp((k - a) / (b - a));
export const RAD = Math.PI / 180;

// ------------------------------------------------------------ lines
// A smooth line through the points given (centripetal Catmull-Rom), as `n` points a fixed distance apart, `total` long: a
// way that is longer is cut off there, a shorter one goes straight on. A point is [x, y, z, nx, ny, nz, cap]: the last four
// (which way the face looks, how wide it may be there) only matter for a tie.
export function dense(c, last = c.length - 1) {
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
export const lengthOf = (d) => d.reduce((s, v, i) => (i ? s + len(sub(v, d[i - 1])) : 0), 0);
export function cut(d, L) {                                             // the first L cm
  const out = [d[0]]; let s = 0;
  for (let i = 1; i < d.length; i++) { const l = len(sub(d[i], d[i - 1])); if (s + l >= L) { if (L - s > 1e-6) out.push(mix(d[i - 1], d[i], (L - s) / l)); return out; } s += l; out.push(d[i]); }
  return out;
}
export function even(d, total, n) {
  const ds = total / (n - 1), out = [d[0]]; let s = 0, i = 1, next = ds;
  while (out.length < n && i < d.length) { const l = len(sub(d[i], d[i - 1])); if (s + l >= next - 1e-9) { out.push(mix(d[i - 1], d[i], l ? (next - s) / l : 0)); next += ds; } else { s += l; i++; } }
  const e = d[d.length - 1], w = unit(sub(e, d[Math.max(0, d.length - 4)]));
  while (out.length < n) { const q = [...e], u = next - s; for (let j = 0; j < 3; j++) q[j] += w[j] * u; out.push(q); next += ds; }
  return out;
}
// from one way of lying to another: directions turn, lengths stay
export function blend(a, b, k) {
  if (k <= 0) return a; if (k >= 1) return b; const out = [mix(a[0], b[0], k)];
  for (let i = 1; i < a.length; i++) {
    const u = sub(a[i], a[i - 1]), v = sub(b[i], b[i - 1]), l = lerp(len(u), len(v), k), w = unit(add(u.map((x) => x * (1 - k)), v, k)), q = mix(a[i], b[i], k);
    for (let j = 0; j < 3; j++) q[j] = out[i - 1][j] + w[j] * l; out.push(q);
  }
  return out;
}
export const through = (keys, k) => { const n = keys.length - 1, i = Math.min(n - 1, Math.floor(k * n)); return blend(keys[i], keys[i + 1], ease(k * n - i)); };
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
// a point of a tie: where, which way the good side faces, how wide the cloth may lie there
export const FREE = 12, nb = (x, y, z, n, cap = FREE) => [x, y, z, ...unit(n), cap];
// the h (between lo and hi) at which a line that grows with h is `total` long
export const slack = (lie, total, hi, n = 15) => { let lo = 0; for (let i = 0; i < n; i++) { const h = (lo + hi) / 2; if (lengthOf(lie(h)) < total) lo = h; else hi = h; } return lo; };
