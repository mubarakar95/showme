// The things with a knot in them: a trainer with its laces, a rope round a post, and a shirt with a tie on a dress form. Their `knot` part is drawn
// from the exact lines in knots.js; knots.js works in cm, a model in tenths of a metre.
import * as T from "../vendor/three.bundle.js";
import { KNOTS, frame, ribbon, heldAt, LACE } from "./knots.js";

const clamp = T.MathUtils.clamp, lerp = T.MathUtils.lerp, smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
// a table of rows [at, ...values] read at any place, without corners
function table(rows) {
  return (x) => {
    let i = 0; while (i < rows.length - 2 && x > rows[i + 1][0]) i++; const a = rows[i], b = rows[i + 1], k = clamp((x - a[0]) / (b[0] - a[0]), 0, 1), h = b[0] - a[0], p = rows[i - 1] || a, n = rows[i + 2] || b;
    return a.slice(1).map((v, j) => { j++; const s0 = p === a ? (b[j] - a[j]) / h : (b[j] - p[j]) / (b[0] - p[0]), s1 = n === b ? (b[j] - a[j]) / h : (n[j] - a[j]) / (n[0] - a[0]), k2 = k * k, k3 = k2 * k; return v * (2 * k3 - 3 * k2 + 1) + s0 * h * (k3 - 2 * k2 + k) + b[j] * (3 * k2 - 2 * k3) + s1 * h * (k3 - k2); });
  };
}
// a surface from f(u, v) -> [x, y, z] in cm
function sheet(f, nu, nv, flip = false) {
  const g = new T.BufferGeometry(), pos = [], uv = [], ix = [];
  for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { const p = f(i / nu, j / nv); pos.push(p[0] / 10, p[1] / 10, p[2] / 10); uv.push(i / nu, j / nv); }
  for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const a = i * (nv + 1) + j, b = a + nv + 1; flip ? ix.push(a, a + 1, b, b, a + 1, b + 1) : ix.push(a, b, a + 1, b, b + 1, a + 1); }
  g.setAttribute("position", new T.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new T.Float32BufferAttribute(uv, 2)); g.setIndex(ix); g.computeVertexNormals(); return g;
}

export function knots({ M, V, D, canvasTex, tex, mat, phys, mesh, lathe, cyl, tube, group, part, at, OVER }) {
  const strip = { type: "pinch", r: 0.03, axis: V(-1, 0, 0.1) };
  // what every knotted thing can do: its line at any moment, and where the hands are
  const knotted = (name, G, draw, off, states = KNOTS[name].states) => {
    const S = Object.fromEntries(states.map((s) => [s, at(0, 0, 0)])), o = new T.Group(); G.add(o); o.position.copy(off); let was = "";
    const pt = part(o, S, "loose"); for (const s of Object.values(S)) s.p.copy(off);
    pt.morph = (from, to, k) => { const key = `${from}>${to}@${k.toFixed(4)}`; if (key === was) return; was = key; draw(o, frame(name, from, to, Math.max(1e-6, clamp(k, 0, 1)))); };
    pt.hands = (from, to, k) => { k = clamp(k, 0, 1); const F = frame(name, from, to, Math.max(1e-6, k)), out = {}; for (const [h, l] of Object.entries(F.hold || {})) out[h] = l.map((x) => ({ p: V(...heldAt(name, F, x)).multiplyScalar(0.1).add(off), from: x[2], to: x[3], wide: x[4] ?? 0.8, strand: x })); return out; };
    return pt;
  };

  // ---------------- a trainer, seen by whoever wears it: the toe points away
  const TOP = 7.9;                                                 // height of the knot above the ground, cm
  M.shoe = (o) => {
    const col = o.color || "#2f5d73", G = new T.Group(), lace = [["left", "#e9782f"], ["right", "#f4f1ea"]].map(([id, c]) => [id, phys({ color: c, roughness: 0.85, map: canvasTex("lace", 64, 64, (x, w, h) => { x.fillStyle = "#fff"; x.fillRect(0, 0, w, h); x.strokeStyle = "rgba(0,0,0,.22)"; x.lineWidth = 5; for (let i = -64; i < 128; i += 16) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i + 64, 64); x.moveTo(i + 64, 0); x.lineTo(i, 64); x.stroke(); } }, 90, 2) })]);
    // along the shoe (z, toe at -17): half width at the sole, bulge, half gap at the top, height there, and how the side comes over
    const R = table([[-17, 0, 0, 0, 2.6, 0, 2.6], [-16.4, 2.0, 0.3, 0, 3.4, 1.3, 3.4], [-15, 3.4, 0.4, 0, 4.4, 2.4, 4.4], [-12.5, 4.4, 0.4, 0, 5.1, 3.2, 5.15], [-9.4, 4.8, 0.3, 0.05, 5.7, 3.2, 5.9], [-8.2, 4.8, 0.2, 1.0, 5.85, 3.2, 6.0], [-5, 4.6, 0.1, 1.35, 6.7, 3.2, 6.7], [-0.8, 4.2, 0, 1.5, 7.62, 3.0, 7.3], [0.6, 4.0, 0, 1.75, 7.6, 3.0, 7.1], [2.4, 3.8, 0, 2.7, 7.0, 3.4, 5.6], [5, 3.6, 0, 3.0, 6.3, 3.6, 4.6], [8, 3.5, 0.1, 2.8, 6.9, 3.5, 4.8], [9.6, 3.25, 0.2, 2.3, 7.7, 3.1, 5.4], [10.6, 2.8, 0.2, 1.35, 8.2, 2.5, 5.6], [11.1, 2.35, 0.2, 0, 8.4, 2.0, 5.6], [11.6, 1.5, 0.1, 0, 8.35, 1.2, 5.6], [11.9, 0, 0, 0, 8.2, 0, 5.6]]);
    const Z = (u) => -2.55 - 14.45 * Math.cos(Math.PI * u), SOLE = 2.3, side = (s) => (u, v) => { const z = Z(u), [w, b, g, y, px, py] = R(z), P = [[w, SOLE - 0.3], [w + b + 0.35 * Math.min(1, w / 3), SOLE + (y - SOLE) * 0.45], [px, py], [g, y]], q = 1 - v, c = [q * q * q, 3 * q * q * v, 3 * q * v * v, v * v * v]; return [s * c.reduce((a, k, i) => a + k * P[i][0], 0), c.reduce((a, k, i) => a + k * P[i][1], 0), z + (z > 6 ? (1 - v) * 0.3 : 0)]; };
    const knit = canvasTex("knit" + col, 512, 512, (x, w, h) => { x.fillStyle = col; x.fillRect(0, 0, w, h); for (let i = 0; i < 64; i++) for (let j = 0; j < 64; j++) { x.fillStyle = (i + j) % 2 ? "rgba(255,255,255,.09)" : "rgba(0,0,0,.13)"; x.fillRect(i * 8 + 1, j * 8 + 1, 6, 5); } }, 5, 2), upper = phys({ map: knit, roughness: 0.92, side: T.DoubleSide }), trim = phys({ color: new T.Color(col).multiplyScalar(0.55), roughness: 0.6, side: T.DoubleSide }), rubber = phys({ color: "#f3f0e8", roughness: 0.55 });
    for (const s of [-1, 1]) {
      G.add(mesh(sheet(side(s), 110, 26, s < 0), upper));
      // the stay with the lace holes, the toe cap and the heel counter: a second layer, just proud of the first
      const layer = (u0, u1, v0, v1, m, n = 50) => { const f = side(s), e = 1e-3; G.add(mesh(sheet((a, b) => { const u = lerp(u0, u1, a), v = lerp(typeof v0 === "function" ? v0(a) : v0, v1, b), p = f(u, v), pu = f(u + e, v), pv = f(u, v - e), A = pu.map((x, i) => x - p[i]), B = pv.map((x, i) => x - p[i]), N = [A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]], l = Math.hypot(...N) || 1, k = ((N[0] * s > 0 || Math.abs(N[0]) < 1e-6 ? 1 : -1) * 0.09 * smooth(Math.min(a, 1 - a, b * 0.5 + 0.02) * 24 + 0.2)) / l; return [p[0] + N[0] * k, p[1] + Math.abs(N[1] * k), p[2] + N[2] * k]; }, n, 12, s < 0), m)); };
      const uz = (z) => Math.acos((-2.55 - z) / 14.45) / Math.PI;
      layer(uz(-8.6), uz(1.2), (a) => 0.66 + 0.1 * Math.sin(a * Math.PI), 1, trim); layer(0.02, uz(-12), (a) => 0.02, 1, trim); layer(uz(7), 0.985, 0.02, 0.8, trim);
      // a stripe down the side
      layer(uz(-4.6), uz(-2.2), 0.05, 0.62, rubber, 16); layer(uz(-0.8), uz(1.4), 0.05, 0.6, rubber, 16);
      // the padded edge of the opening
      const edge = []; for (let i = 0; i <= 40; i++) { const z = lerp(0.9, 11.1, 1 - (1 - i / 40) ** 2), [, , g, y] = R(z); edge.push(V((s * (g - 0.02)) / 10, y / 10, z / 10)); } G.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3(edge), 80, 0.035, 10), trim));
    }
    // the sole: the outline of the shoe, a little wider, standing on the ground
    const out = (k) => (u, v) => { const a = u * 2, s = a < 1 ? 1 : -1, t = a < 1 ? a : 2 - a, z = Z(t), w = R(z)[0] + 0.42 * smooth(Math.min(t, 1 - t) * 30) + k(v)[0]; return [s * Math.max(0.02, w), k(v)[1] + (z < -11 ? 0.5 * ((-11 - z) / 6) ** 2 * (1 - v * 0.6) : 0), z + (t < 0.5 ? -1 : 1) * (0.42 + k(v)[0]) * Math.abs(Math.cos(Math.PI * t)) ** 3]; };
    G.add(mesh(sheet(out((v) => { const p = table([[0, -0.5, 0.02], [0.15, -0.05, 0.12], [0.5, 0.08, 1.1], [0.85, 0, SOLE - 0.1], [1, -0.55, SOLE + 0.02]])(v); return p; }), 160, 14, true), Object.assign(rubber.clone(), { side: T.DoubleSide })));
    G.add(mesh(sheet(out((v) => [0.1, 0.75 + v * 0.16]), 160, 1, true), phys({ color: col, side: T.DoubleSide, roughness: 0.6 })));
    G.add(mesh(sheet((u, v) => { const z = lerp(-15, 11.4, u), w = R(z)[0] * 0.94; return [lerp(-w, w, v), SOLE + 0.4 + 0.5 * smooth((z + 4) / 12), z]; }, 40, 8), phys({ color: "#6d737a", roughness: 1, side: T.DoubleSide })));
    // the tongue under the laces
    G.add(mesh(sheet((u, v) => { const z = lerp(-9.6, 2.5, u), [, , , y] = R(Math.min(z, -0.4)), x = lerp(-1, 1, v), w = lerp(1.7, 2.35, u) * (u > 0.9 ? Math.sqrt(1 - ((u - 0.9) / 0.1) ** 2 * 0.75) : 1); return [x * w, y - 0.2 - 0.55 * x * x - (u > 0.8 ? 0.1 * ((u - 0.8) / 0.2) : 0), z]; }, 50, 14), upper));
    // holes, and the laces up to the last pair
    const hole = (s, z) => { const [, , g, y] = R(z), x = g + 0.7; return V((s * x) / 10, (y - 0.12) / 10, z / 10); }, rows = [-7.4, -5.2, -3.0].map((z) => [-1, 1].map((s) => hole(s, z))), last = [-1, 1].map((s) => V(s * 0.22, 0.755, -0.025)), ring = phys({ color: "#c7cbd0", metalness: 0.9, roughness: 0.3 });
    for (const h of [...rows.flat(), ...last]) G.add(mesh(new T.TorusGeometry(0.036, 0.012, 8, 24), ring, [h.x, h.y + 0.012, h.z], [90 - 14, 0, h.x > 0 ? 0 : 0]));
    const bar = (a, b, m, up) => { const c = a.clone().lerp(b, 0.5); c.y += up; const d = V(0, -0.05, 0); G.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3([a.clone().add(d), a.clone().add(V((b.x - a.x) * 0.06, 0.028, 0)), c, b.clone().add(V((a.x - b.x) * 0.06, 0.028, 0)), b.clone().add(d)]), 40, LACE / 10, 10), m)); };
    const [L, Rr] = [lace[0][1], lace[1][1]]; bar(rows[0][0], V(0, rows[0][0].y + 0.01, rows[0][0].z), L, 0.02); bar(V(0, rows[0][0].y + 0.01, rows[0][0].z), rows[0][1], Rr, 0.02);
    const col3 = [...rows, last]; for (let i = 0; i < 3; i++) { const A = col3[i], B = col3[i + 1], sw = i % 2; bar(A[sw ? 1 : 0], B[sw ? 0 : 1], sw ? L : Rr, 0.0 + 0.015); bar(A[sw ? 0 : 1], B[sw ? 1 : 0], sw ? Rr : L, 0.05); }
    // the two loose laces
    const tip = phys({ color: "#dfe3e6", roughness: 0.15, clearcoat: 1, transparent: true, opacity: 0.85 });
    const draw = (g, F) => { g.traverse((x) => x.isMesh && x.geometry.dispose()); g.clear(); for (const [id, m] of lace) { const p = F[id].map((q) => V(q[0] / 10, Math.max(q[1], -TOP + 0.24) / 10, q[2] / 10)); g.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3(p), p.length * 2, LACE / 10, 10), m)); g.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3(p.slice(-8)), 12, LACE / 10 + 0.003, 10), tip)); } };
    const off = V(0, TOP / 10, 0), pt = knotted("bow", G, draw, off), pinch = { ...strip, arm: V(0.95, 0.4, 0.2) };
    G.scale.setScalar(1.35); G.position.set(0, 0, 0);
    return { g: G, big: true, r: 1.9, h: 1.15, view: [-6, 54], knot: "bow", pinch, parts: { knot: pt }, grip: OVER(0.4), anchors: { main: { p: V(0, 0.8, 0) }, knot: { p: V(0, 0.9, 0.08) }, laces: { p: V(0, 0.75, 0.5) } } };
  };

  // ---------------- a rope round a post, seen from above: it comes from the far side, its free end (red) is on the right
  M.mooring = (o) => {
    const G = new T.Group(), R = KNOTS.bowline.strands.rope.radius / 10, col = o.color || "#e2cfa4";
    const lay = (c) => canvasTex("rope" + c, 128, 128, (x, w, h) => {          // three strands, twisted
      const im = x.createImageData(w, h), q = new T.Color(c).convertLinearToSRGB(); for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) { const a = ((i + j) / w * 3) % 1, d = Math.sin(Math.PI * a) ** 0.6, f = 0.94 + 0.12 * (((i * 3 - j * 5 + 1024) % 11) / 11), v = (0.32 + 0.72 * d) * f, k = 4 * (j * w + i); im.data[k] = Math.min(255, q.r * 255 * v); im.data[k + 1] = Math.min(255, q.g * 255 * v * (0.97 + 0.03 * d)); im.data[k + 2] = Math.min(255, q.b * 255 * v * (0.9 + 0.1 * d)); im.data[k + 3] = 255; } x.putImageData(im, 0, 0); }, KNOTS.bowline.len / 3.4, 1);
    const hemp = phys({ map: lay(col), roughness: 0.9 }), tape = phys({ color: "#d0342c", roughness: 0.45, clearcoat: 0.3 }), wood = phys({ map: tex.wood("#9a6a40", "#55341b"), roughness: 0.6 }), brass = phys({ color: "#c9a35a", metalness: 0.9, roughness: 0.3 });
    G.add(mesh(cyl(0.24, 0.24, 0.92, 64), wood, [0, 0, 1.25]), mesh(lathe([[0, 0], [0.3, 0], [0.33, 0.03], [0.33, 0.1], [0.27, 0.16], [0, 0.17]], 64), wood, [0, 0.92, 1.25]), mesh(lathe([[0.24, 0], [0.255, 0.01], [0.255, 0.05], [0.24, 0.06]], 64), brass, [0, 0.8, 1.25]));
    const draw = (g, F) => {
      g.traverse((x) => x.isMesh && x.geometry.dispose()); g.clear(); const p = F.rope.map((q) => V(q[0] / 10, q[1] / 10, q[2] / 10)), n = p.length, c = new T.CatmullRomCurve3(p), e = new T.CatmullRomCurve3(p.slice(-6));
      g.add(mesh(new T.TubeGeometry(c, n * 3, R, 16), hemp), mesh(new T.TubeGeometry(e, 16, R + 0.003, 16), tape)); const end = mesh(new T.SphereGeometry(R + 0.003, 20, 12), tape, p[n - 1].toArray()); end.scale.setScalar(1); g.add(end);
    };
    const pt = knotted("bowline", G, draw, V());
    return { g: G, big: true, r: 2.2, h: 1.1, view: [0, 60], knot: "bowline", pinch: { ...strip, arm: V(0.8, 0.3, 0.75) }, parts: { knot: pt }, grip: OVER(0.4), anchors: { main: { p: V(0.2, 0.1, 0.2) }, knot: { p: V(0.1, 0.1, -0.25) }, post: { p: V(0, 1.0, 1.25) } } };
  };

  // ---------------- a shirt and tie on a dress form, seen as in a mirror
  M.windsor = (o) => M.necktie(o, "windsor", 86);
  M.bowtie = (o) => M.necktie(o, "bowtie");
  M.necktie = (o, knot = "tie", UPY = 50) => {          // UPY: the throat's height above the ground, so that the tie can hang free, cm
    const G = new T.Group(), off = V(0, UPY / 10, 0), body = new T.Group(); body.position.copy(off); G.add(body);
    const col = o.color || "#7c1f33", c2 = "#e4c98a", silk = canvasTex("silk" + col, 512, 512, (x, w, h) => { x.fillStyle = col; x.fillRect(0, 0, w, h); x.lineWidth = 26; for (let i = -512; i < 1024; i += 128) { x.strokeStyle = c2; x.lineWidth = 15; x.beginPath(); x.moveTo(i - 64, -64); x.lineTo(i + 576, 576); x.stroke(); x.strokeStyle = "rgba(255,255,255,.18)"; x.lineWidth = 5; x.beginPath(); x.moveTo(i - 38, -64); x.lineTo(i + 602, 576); x.stroke(); } for (let i = 0; i < h; i += 4) { x.fillStyle = "rgba(255,255,255,.05)"; x.fillRect(0, i, w, 2); } });
    const front = phys({ map: silk, roughness: 0.5, sheen: 1, sheenRoughness: 0.4, sheenColor: new T.Color("#ffffff").multiplyScalar(0.25), side: T.FrontSide }), back = phys({ color: new T.Color(col).lerp(new T.Color("#39405c"), 0.75), roughness: 0.75 });
    const shirt = phys({ map: canvasTex("poplin", 256, 256, (x, w, h) => { x.fillStyle = "#dfe8f1"; x.fillRect(0, 0, w, h); x.fillStyle = "rgba(110,140,180,.20)"; for (let i = 0; i < w; i += 32) x.fillRect(i, 0, 5, h); for (let i = 0; i < h; i += 4) { x.fillStyle = "rgba(255,255,255,.25)"; x.fillRect(0, i, w, 1); } }, 14, 1), roughness: 0.85, side: T.DoubleSide }), plain = phys({ color: "#e6edf4", roughness: 0.85, side: T.DoubleSide }), linen = phys({ map: tex.weave("#d9c7a8", null, 6, 6), roughness: 0.95, side: T.DoubleSide }), wood = phys({ map: tex.wood("#8a5a34", "#4a2c16"), roughness: 0.4, clearcoat: 0.4 });
    // the body, from the hem up: half width, half depth, middle
    const B = table([[-39, 14.2, 8.0, -11], [-30, 14.4, 8.2, -11.1], [-18, 16.6, 8.5, -11.2], [-8, 18.4, 8.5, -11.1], [-3, 18.0, 8.2, -10.8], [0, 15.4, 7.7, -10.4], [2.2, 11.0, 7.0, -9.9], [4, 7.2, 6.3, -9.3], [6, 5.7, 5.7, -9.0], [13, 5.3, 5.3, -9.0]]), skin = (y0, y1) => (u, v) => { const y = lerp(y0, y1, v), [w, d, c] = B(y), a = u * Math.PI * 2, e = lerp(0.8, 1, smooth((y + 2) / 5)), sg = Math.sign; return [w * sg(Math.sin(a)) * Math.abs(Math.sin(a)) ** e, y, c - d * sg(Math.cos(a)) * Math.abs(Math.cos(a)) ** e]; };
    body.add(mesh(sheet(skin(-39, 4.6), 120, 60), shirt), mesh(sheet(skin(4, 13), 72, 20), linen), mesh(lathe([[0, 0], [0.5, 0.01], [0.54, 0.08], [0.4, 0.16], [0, 0.2]], 48), wood, [0, 1.29, -0.9]), mesh(new T.SphereGeometry(0.16, 32, 20), wood, [0, 1.56, -0.9]));
    body.add(mesh(sheet((u, v) => { const [w, d, c] = B(-39), a = u * Math.PI * 2; return [w * v * Math.sign(Math.sin(a)) * Math.abs(Math.sin(a)) ** 0.8, -39, c - d * v * Math.sign(Math.cos(a)) * Math.abs(Math.cos(a)) ** 0.8]; }, 72, 4), plain));
    const pole = UPY / 10 - 3.9; G.add(mesh(cyl(0.13, 0.13, pole, 28), wood, [0, 0.07 + pole / 2, -1.1]), mesh(lathe([[0, 0], [1.05, 0], [1.08, 0.06], [0.9, 0.12], [0.25, 0.2], [0.16, 0.34], [0, 0.34]], 64), wood, [0, 0, -1.1]));
    // the buttoned front, sleeves' seams, buttons
    const chest = (x, y) => { const [w, d, c] = B(y), q = clamp(Math.abs(x) / w, 0, 1); return c + d * (1 - q ** (2 / 0.8)) ** (0.4) ; };
    body.add(mesh(sheet((u, v) => { const x = lerp(-1.6, 1.6, u), y = lerp(-39, 3.2, v); return [x, y, chest(x, y) + 0.1 - 0.12 * Math.abs(u - 0.5) ** 6 * 64]; }, 8, 60), plain)); for (let y = -4; y > -38; y -= 8) body.add(mesh(cyl(0.055, 0.055, 0.025, 24), mat.gloss("#fbfaf5"), [0, y / 10, (chest(0, y) + 0.22) / 10], [90, 0, 0]));
    for (const s of [-1, 1]) body.add(mesh(sheet((u, v) => { const a = u * Math.PI * 2, r = 4.6 + 0.4 * Math.sin(a * 3); return [s * (lerp(16.4, 19.6, v) + (v > 0.9 ? 0 : 0)), -6.6 + (r + 1.6) * Math.cos(a) * (1 - 0.12 * v) - 1.2 * v, -10.9 + r * Math.sin(a) * (1 - 0.1 * v)]; }, 48, 6), shirt), mesh(new T.CircleGeometry(0.45, 40).scale(1, 1.25, 1), linen, [s * 1.94, -0.78, -1.09], [0, s * 90, 0]));
    // the collar: a band round the neck, and a leaf that stands up or is folded down over the tie
    const ring = (a) => { const f = smooth((Math.abs(a) - 1.2) / 1.9); return { x: 6.35 * Math.sin(a), z: -9.0 + 6.4 * Math.cos(a), lo: lerp(3.0, 5.4, smooth(Math.abs(a) / 2.6)), hi: lerp(5.6, 9.2, smooth(Math.abs(a) / 2.6)), nx: Math.sin(a), nz: Math.cos(a), f }; }, A0 = 0.1, ang = (u) => (A0 + (Math.PI - A0) * u);
    const leaf = new T.Group(); body.add(leaf);
    for (const s of [-1, 1]) body.add(mesh(sheet((u, v) => { const r = ring(Math.PI * u); return [s * r.x, lerp(r.lo, r.hi, v), r.z + (s > 0 ? 0.05 : 0)]; }, 48, 6), plain)); body.add(mesh(cyl(0.05, 0.05, 0.025, 24), mat.gloss("#fbfaf5"), [0, 0.43, -0.248], [90, 0, 0]));
    // how far the leaf is turned over at m cm from its fold. Behind a bow tie there is no room to swing it down: there it is rolled down, tip first
    const roll = knot === "bowtie", bend = (m, l, up) => (roll ? Math.PI * (0.06 + 0.87 * smooth((m - lerp(0, l + 0.2, up)) / 2.3)) * smooth(m / 2.3) : Math.PI * lerp(0.93, 0.06, up) * smooth(m / 2.3));
    const fold = (g, up) => {                                      // up: 1 standing, 0 folded down
      g.traverse((x) => x.isMesh && x.geometry.dispose()); g.clear();
      for (const s of [-1, 1]) for (const lay of [0, 0.14]) g.add(mesh(sheet((u, v) => {
        const a = ang(u), r = ring(a), pt = smooth((1.15 - a) / 1.15), l = lerp(5.2, 8.2, pt), n = roll ? 28 : 14; let y = r.hi, o = lay * (up > 0.5 ? 1 : 1), d = v * l;
        for (let i = 0; i < n; i++) { const m = ((i + 0.5) / n) * d, t = bend(m, l, up); y += (Math.cos(t) * d) / n; o += (Math.sin(t) * d) / n; }
        const spread = pt * v * lerp(3.9, 1.6, up);                // the points lean outwards
        return [s * (r.x + r.nx * o + spread * Math.cos(a)), y - (lay ? 0 : 0), r.z + r.nz * o - spread * Math.sin(a) * 0.5];
      }, 60, 20), plain));
    };
    const cp = part(leaf, { up: at(0, 0, 0), down: at(0, 0, 0) }, "up"); let was = ""; cp.morph = (from, to, k) => { const a = from === "up" ? 1 : 0, b = to === "up" ? 1 : 0, x = lerp(a, b, from === to ? 0 : k), key = x.toFixed(3); if (key !== was) { was = key; fold(leaf, x); } };
    cp.hands = (from, to, k) => { const x = lerp(from === "up" ? 1 : 0, to === "up" ? 1 : 0, k), e = (s) => { const a = ang(0.13), r = ring(a), t = Math.PI * lerp(0.93, 0.06, x), l = 7; if (roll) { let y = r.hi, o = 0; for (let i = 0; i < 28; i++) { const b = bend(((i + 0.5) / 28) * 6.5, 7.2, x); y += (Math.cos(b) * 6.5) / 28; o += (Math.sin(b) * 6.5) / 28; } return V((s * (r.x + r.nx * o + 2)) / 10, y / 10, (r.z + o) / 10).add(off); } return V((s * (r.x + 2.2 + r.nx * Math.sin(t) * l * 0.8)) / 10, (r.hi + Math.cos(t) * l * 0.85) / 10, (r.z + 0.6 + Math.sin(t) * l * 0.8) / 10).add(off); }; return { left: [{ p: e(-1), from: 0, to: 1 }], right: [{ p: e(1), from: 0, to: 1 }] }; };
    // a bow tie is the same cloth on both sides; its two halves have their own colours here, so that you can tell them apart
    const spots = (c) => phys({ map: canvasTex("spots" + c, 256, 256, (x, w, h) => { x.fillStyle = c; x.fillRect(0, 0, w, h); for (let i = 0; i < h; i += 4) { x.fillStyle = "rgba(255,255,255,.05)"; x.fillRect(0, i, w, 2); } x.fillStyle = "#f3ead6"; for (const [a, b] of [[64, 64], [192, 192]]) { x.beginPath(); x.arc(a, b, 17, 0, 7); x.fill(); } }, 4, 4), roughness: 0.5, sheen: 1, sheenRoughness: 0.4, sheenColor: new T.Color("#ffffff").multiplyScalar(0.25) }), dots = knot === "bowtie" ? { short: spots(col), long: spots("#1f3d63") } : null;
    // the tie: a soft flat tube with a good side and a back
    const N = 6, draw = (g, F) => {
      g.traverse((x) => x.isMesh && x.geometry.dispose()); g.clear();
      for (const id of Object.keys(KNOTS[knot].strands)) {
        const rb = ribbon(knot, id, F[id]), n = rb.length, L = KNOTS[knot].strands[id].len;
        for (const sd of [1, -1]) g.add(mesh(sheet((u, v) => { const [a, b, f] = rb[Math.round(u * (n - 1))], c = 2 * v - 1, w = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), t = Math.min(dots ? 0.1 : 0.15, w * 0.1) * sd * (1 - c ** 4); return [lerp(a[0], b[0], v) + f[0] * t, lerp(a[1], b[1], v) + f[1] * t, lerp(a[2], b[2], v) + f[2] * t]; }, n - 1, N, sd > 0), dots ? dots[id] : sd > 0 ? front : back));
        for (const m of g.children.slice(-2, dots ? undefined : -1)) { const uv = m.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) { const [a, b] = rb[Math.floor(i / (N + 1))], w = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]); uv.setXY(i, ((i % (N + 1)) / N - 0.5) * w * 0.075, (Math.floor(i / (N + 1)) / (n - 1)) * L * -0.075); } }
      }
    };
    const pt = knotted(knot, G, draw, off), pinch = { ...strip, arm: V(0.95, -0.3, 0.12), low: true };
    const y = (v) => V(0, UPY / 10 + v, 0);
    return { g: G, big: true, r: 2.2, h: UPY / 10 + 1.5, view: [10, 6], knot, pinch, parts: { knot: pt, collar: cp }, grip: OVER(0.4), look: UPY > 50 ? { c: y(-1.5), r: 3.1 } : dots ? { c: y(-0.95), r: 2.7 } : null, anchors: { length: { p: y(-3.3) }, main: { p: y(-0.4) }, knot: { p: y(-0.25).setZ(0.1) }, collar: { p: dots ? V(0.38, UPY / 10 + 0.66, -0.2) : y(0.3) }, ...(dots ? { gap: { p: V(0.2, UPY / 10 + 0.56, -0.02) } } : {}), bow: { p: y(0.33).setZ(0.1) }, ends: { p: dots ? V(0.4, UPY / 10 - 2.05, 0.05) : y(-1.6).setZ(0.05) } } };
  };
}
