// Things the library has no model for, built from simple parts that a language model describes (shape "custom").
//
//   build   [{id, form, size, at, turn, color, finish, ...}]: sizes in cm, `at` is the middle of the part, y = 0 the table
//             form   box, cylinder, cone, ball, ring, cup (open at the top), sheet (points: its outline, seen from
//                    above), cord (path: the points it runs through) or ribbon (the same, but flat)
//             or dome, capsule, tube (a pipe), slab (a thick outline), hex (a nut), screw, coil (a spring), and row (many
//             small pieces along a path: a zip, a bicycle chain, stitches, keys)
//             or label (text, printed in ink on a flat piece, or round a can of radius bend)
//             of     the named part it belongs to ("hinge"): a step can point at that, and it moves as one piece
//             face   which way that part faces, so that a tool comes at it from the right side
//   looks   {name: {change: [parts], gone: [ids], move: [{ids, about, axis, deg, by, lift}]}}: `move` says that these parts
//             travel as one stiff piece (server/showme/moves.py works out where to), so a door swings and doesn't melt.
//             Otherwise how the thing looks later on. Each look starts from the one before
//             it and lists only the parts that differ. `cut` divides a sheet along new creases first, which can't be
//             seen until the pieces move (server/showme/folding.py works them out). A step moves the thing from one look to the next, and every
//             part glides to its new place, size and turn: a sheet folds, a cord goes round, a peel comes off.
//
// Other models change by parts with fixed states; this one has a single part, "look", whose states are the looks.
import * as T from "../vendor/three.bundle.js";
export const WATER = /\b(kettle|watering can)\b/i;                     // what comes out is water, whatever colour the thing has

const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), D = T.MathUtils.degToRad, lerp = T.MathUtils.lerp, CM = 0.1;
const POINTS = 28;
const num = (x, d) => (Number.isFinite(x) ? x : d), tri = (a, d) => (Array.isArray(a) && a.length === 3 ? a.map((x, i) => num(x, d[i])) : [...d]);

function clean(p) {
  return { ...p, form: p.form || "box", size: tri(p.size, [5, 5, 5]).map((x) => Math.max(0.05, Math.abs(x))), at: tri(p.at, [0, 0, 0]), turn: tri(p.turn, [0, 0, 0]), color: /^#[0-9a-f]{6}$/i.test(p.color || "") ? p.color : "#9aa1ab", k: 1 };
}

// every look in full, from the lists of what changes
export function looksOf(o) {
  let now = (o.build || []).map(clean), was = "start"; const out = { start: now }, pre = {};
  for (const [name, l] of Object.entries(o.looks || {})) {
    const by = Object.fromEntries((l.change || []).map((p) => [p.id, p])), gone = new Set(l.gone || []);
    if (l.cut?.length) { now = pre[was + ">" + name] = now.filter((p) => !gone.has(p.id)).concat(l.cut.map(clean)); }
    now = now.filter((p) => !gone.has(p.id)).map((p) => (by[p.id] ? clean({ ...p, ...by[p.id] }) : p));
    for (const p of l.change || []) if (!now.some((q) => q.id === p.id) && p.form && !gone.has(p.id)) now.push(clean(p));
    out[name] = now; was = name;
  }
  return { looks: out, pre };
}

// ------------------------------------------------------------ materials
function material(p, mat) {
  const c = p.color, dark = "#" + new T.Color(c).multiplyScalar(0.55).getHexString(), two = (m) => { m.side = T.DoubleSide; return m; };
  const thin = ["sheet", "ribbon", "cup", "tube", "dome"].includes(p.form);
  const m = { wood: () => mat.wood(c, dark), metal: () => mat.steel(c, 0.26), plastic: () => mat.gloss(c), rubber: () => mat.rubber(c), glass: () => mat.glass(c, 0.32), cloth: () => mat.cloth(c, null, 3, 3),
    paper: () => mat.matt(c), leather: () => mat.paint(c, 0.6), food: () => mat.paint(c, 0.5), skin: () => mat.paint(c, 0.7), chrome: () => mat.steel(c, 0.1), brass: () => mat.brass(),
    foam: () => mat.matt(c), clear: () => mat.glass(c, 0.16), screen: () => mat.lit(c), denim: () => mat.cloth(c, null, 9, 9) }[p.finish]?.() || mat.paint(c);
  if (p.form === "label") return two(mat.printed(p.text || "", c, p.ink || "#23272d", p.size[0] / p.size[1]));
  if (p.form === "screw") m.vertexColors = true;
  return thin ? two(m) : m;
}

// ------------------------------------------------------------ shapes
const curve = (path, closed = false) => new T.CatmullRomCurve3(path.map((q) => V(...q).multiplyScalar(CM)), closed, "centripetal");
const spread = (path) => { const c = curve(path); return Array.from({ length: POINTS }, (_, i) => c.getPointAt(i / (POINTS - 1)).divideScalar(CM).toArray()); };

// a flat strip along a path; lying down it faces up, hanging it faces the viewer
function strip(path, width, thick) {
  const c = curve(path), n = 72, w = (width * CM) / 2, t = Math.max(0.012, thick * CM) / 2, pos = [], idx = [], pts = c.getSpacedPoints(n);
  const lo = V(1e9, 1e9, 1e9), hi = V(-1e9, -1e9, -1e9); pts.forEach((p) => { lo.min(p); hi.max(p); }); const s = hi.clone().sub(lo), face = s.y > 0.6 * Math.max(s.x, s.z) || (s.y > 0.3 * s.x && s.z < 0.3 * s.y) ? V(0, 0, 1) : V(0, 1, 0);
  let side = null;
  pts.forEach((p, i) => {
    const d = pts[Math.min(n, i + 1)].clone().sub(pts[Math.max(0, i - 1)]).normalize(), v = d.clone().cross(face);
    if (v.length() < 0.15 && side) v.copy(side); else if (v.length() < 0.15) v.set(1, 0, 0); v.normalize(); if (side && v.dot(side) < 0) v.negate(); side = side ? side.clone().lerp(v, 0.5).normalize() : v;
    const up = side.clone().cross(d).normalize();
    for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) pos.push(...p.clone().addScaledVector(side, a * w).addScaledVector(up, b * t).toArray());
    if (i < n) for (let k = 0; k < 4; k++) { const a = i * 4 + k, b = i * 4 + ((k + 1) % 4); idx.push(a, b, a + 4, b, b + 4, a + 4); }
  });
  idx.push(0, 2, 1, 0, 3, 2); const e = n * 4; idx.push(e, e + 1, e + 2, e, e + 2, e + 3);
  let g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g = g.toNonIndexed(); g.computeVertexNormals();
  const q = g.attributes.position, uv = new Float32Array(q.count * 2); for (let i = 0; i < q.count; i++) { uv[i * 2] = q.getX(i) * 0.6 + q.getZ(i) * 0.2; uv[i * 2 + 1] = q.getY(i) * 0.6 + q.getZ(i) * 0.6; } g.setAttribute("uv", new T.BufferAttribute(uv, 2));
  return g;
}

// many copies of one small piece as a single mesh; at: [[place, turn], ...]
function copies(g, at) {
  g = g.index ? g.toNonIndexed() : g; const n = g.attributes.position.count, P = new Float32Array(n * 3 * at.length), N = new Float32Array(P.length), U = new Float32Array(n * 2 * at.length), v = V();
  at.forEach(([p, q], k) => { for (let i = 0; i < n; i++) { v.fromBufferAttribute(g.attributes.position, i).applyQuaternion(q).add(p).toArray(P, (k * n + i) * 3); v.fromBufferAttribute(g.attributes.normal, i).applyQuaternion(q).toArray(N, (k * n + i) * 3); if (g.attributes.uv) { U[(k * n + i) * 2] = g.attributes.uv.getX(i); U[(k * n + i) * 2 + 1] = g.attributes.uv.getY(i); } } });
  const out = new T.BufferGeometry(); out.setAttribute("position", new T.BufferAttribute(P, 3)); out.setAttribute("normal", new T.BufferAttribute(N, 3)); out.setAttribute("uv", new T.BufferAttribute(U, 2)); return out;
}
const NONE = new T.Quaternion(), about = (x, y, z, d) => new T.Quaternion().setFromAxisAngle(V(x, y, z), D(d));
// pieces of size [along, up, across] in a row along a path, every `gap`
function row(p) {
  if (!(p.path?.length > 1)) return new T.SphereGeometry(0.02, 4, 4);
  const [l, h, w] = p.size.map((x) => x * CM), c = curve(p.path, p.closed), n = Math.min(400, Math.max(1, Math.round(c.getLength() / ((p.gap || p.size[0] * 1.4) * CM)))), at = [], way = p.up || p.face, up = way ? V(...way).normalize() : V(0, 1, 0);
  for (let i = 0; i < n; i++) { const u = (i + 0.5) / n, x = c.getTangentAt(u).normalize(), z = x.clone().cross(up).normalize(), y = z.clone().cross(x), m = new T.Matrix4().makeBasis(x, y, z); at.push([c.getPointAt(u), new T.Quaternion().setFromRotationMatrix(m)]); }
  return copies(p.piece === "round" ? new T.CylinderGeometry(l / 2, l / 2, h, 14) : new T.RoundedBoxGeometry(l, h, w, 2, Math.min(l, h, w) * 0.22), at);
}
// a screw with its slot upwards: head, shank and a real thread
function screw(p) {
  const [w, h] = p.size.map((x) => x * CM), R = w / 2, hh = Math.min(h * 0.3, R * 0.75), r = R * 0.48, top = h / 2, s = (x, y) => new T.Vector2(x, y);
  const body = new T.LatheGeometry([s(0, -h / 2), s(r * 0.5, -h / 2 + r), s(r * 0.82, -h / 2 + r * 2.4), s(r * 0.82, top - hh), s(R * 0.96, top - hh * 0.35), s(R, top - hh * 0.2), s(R * 0.8, top - 0.002), s(R * 0.62, top)], 40).toNonIndexed();
  const slot = [new T.BoxGeometry(R * 1.15, hh * 0.1, R * 0.26).translate(0, top - hh * 0.04, 0), new T.BoxGeometry(R * 0.26, hh * 0.1, R * 1.15).translate(0, top - hh * 0.04, 0)], disc = new T.CylinderGeometry(R * 0.7, R * 0.7, 0.002, 32).translate(0, top - 0.002, 0);
  const turns = Math.max(3, Math.round((h - hh) / (r * 0.75))), pts = Array.from({ length: turns * 10 + 1 }, (_, i) => { const a = (i / 10) * 2 * Math.PI, k = i / (turns * 10); return V(Math.cos(a), 0, Math.sin(a)).multiplyScalar(r * (k < 0.12 ? 0.5 + 3 * k : 0.86)).setY(-h / 2 + r + k * (h - hh - r * 1.6)); });
  return merge([[body, 1], [disc, 1], [slot[0], 0.22], [slot[1], 0.22], [new T.TubeGeometry(new T.CatmullRomCurve3(pts), turns * 14, r * 0.17, 6), 1]]);
}
// several shapes as one, each in its own shade
function merge(list) {
  const gs = list.map(([g, k]) => [g.index ? g.toNonIndexed() : g, k]), n = gs.reduce((s, [g]) => s + g.attributes.position.count, 0), out = new T.BufferGeometry(), C = new Float32Array(n * 3); let at = 0;
  for (const name of ["position", "normal", "uv"]) { const w = name === "uv" ? 2 : 3, a = new Float32Array(n * w); let o = 0; for (const [g] of gs) { if (g.attributes[name]) a.set(g.attributes[name].array, o); o += g.attributes.position.count * w; } out.setAttribute(name, new T.BufferAttribute(a, w)); }
  for (const [g, k] of gs) { C.fill(k, at, at + g.attributes.position.count * 3); at += g.attributes.position.count * 3; } out.setAttribute("color", new T.BufferAttribute(C, 3)); return out;
}

function geometry(p) {
  const [w, h, d] = p.size.map((x) => x * CM), r = Math.min(w, h, d);
  switch (p.form) {
    case "cylinder": { const b = Math.min(r * 0.12, 0.05), t = 0.5 * (p.taper ?? 1), pts = [[0, -h / 2], [0.5 - b / w, -h / 2], [0.5, -h / 2 + b], [t, h / 2 - b], [Math.max(0, t - b / w), h / 2], [0, h / 2]].map(([x, y]) => new T.Vector2(x * w, y)); return new T.LatheGeometry(pts, 64).scale(1, 1, d / w); }
    case "cone": return new T.CylinderGeometry(w * 0.04, w / 2, h, 56).scale(1, 1, d / w);
    case "ball": return new T.SphereGeometry(0.5, 56, 36).scale(w, h, d);
    case "ring": { const t = Math.min(h, w * 0.45) / 2; return new T.TorusGeometry(Math.max(0.02, w / 2 - t), t, 18, 72).rotateX(Math.PI / 2).scale(1, 1, d / w); }
    case "cup": { const t = Math.min(0.05, w * 0.07), R = w / 2, y = h / 2; return new T.LatheGeometry([[0, -y], [R * 0.92, -y], [R * 0.97, -y + t], [R, y - t / 2], [R - t / 2, y], [R - t, y - t / 2], [R * 0.97 - t, -y + 2 * t], [0, -y + t]].map(([a, b]) => new T.Vector2(a, b)), 72).scale(1, 1, d / w); }
    case "sheet": { const s = new T.Shape(), q = p.points?.length > 2 ? p.points : [[-p.size[0] / 2, -p.size[2] / 2], [p.size[0] / 2, -p.size[2] / 2], [p.size[0] / 2, p.size[2] / 2], [-p.size[0] / 2, p.size[2] / 2]]; q.forEach(([x, z], i) => (i ? s.lineTo(x * CM, -z * CM) : s.moveTo(x * CM, -z * CM))); s.closePath(); const t = Math.max(p.size[1] < 0.06 ? 0.004 : 0.012, Math.min(h, 0.3)), g = new T.ExtrudeGeometry(s, { depth: t, bevelEnabled: false }); return g.rotateX(-Math.PI / 2).translate(0, -t / 2, 0); }
    case "dome": return new T.SphereGeometry(0.5, 56, 24, 0, 2 * Math.PI, 0, Math.PI / 2).translate(0, -0.25, 0).scale(w, h * 2, d);
    case "capsule": { const a = Math.min(w, d) / 2; return new T.CapsuleGeometry(a, Math.max(0.001, h - 2 * a), 12, 32).scale(w / (2 * a), 1, d / (2 * a)); }
    case "tube": { const t = Math.max(0.012, (p.thick || p.size[0] * 0.12) * CM) / w, y = h / 2; return new T.LatheGeometry([[0.5 - t, -y], [0.5, -y], [0.5, y], [0.5 - t, y], [0.5 - t, -y]].map(([a, b]) => new T.Vector2(a * w, b)), 56).scale(1, 1, d / w); }
    case "hex": { const g = new T.CylinderGeometry(w / 2, w / 2, h, 6).toNonIndexed(); g.computeVertexNormals(); return g; }
    case "slab": { const s = new T.Shape(), q = p.points?.length > 2 ? p.points : [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [(a * p.size[0]) / 2, (b * p.size[2]) / 2]), cut = (o, l) => l.forEach(([x, z], i) => (i ? o.lineTo(x * CM, -z * CM) : o.moveTo(x * CM, -z * CM))); if (p.smooth) { const c = new T.CatmullRomCurve3(q.map(([x, z]) => V(x * CM, -z * CM, 0)), true, "centripetal"); s.setFromPoints(c.getPoints(96).map((v) => new T.Vector2(v.x, v.y))); } else { cut(s, q); s.closePath(); } if (p.hole?.length > 2) { const o = new T.Path(); cut(o, p.hole); o.closePath(); s.holes.push(o); }
      const b = Math.min((p.round ?? 0.3) * CM, h * 0.45), g = new T.ExtrudeGeometry(s, { depth: Math.max(0.004, h - 2 * b), bevelEnabled: b > 0.002, bevelThickness: b, bevelSize: b, bevelOffset: -b, bevelSegments: 4, curveSegments: 24 }); g.translate(0, 0, -h / 2 + b); g.rotateX(-Math.PI / 2); const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * 0.4, u.getY(i) * 0.4); return g; }
    case "coil": { const t = (p.thick || 0.3) * CM / 2, n = p.turns || Math.max(3, Math.round(h / (t * 5))), R = w / 2 - t; return new T.TubeGeometry(new T.CatmullRomCurve3(Array.from({ length: n * 12 + 1 }, (_, i) => V(R * Math.cos((i / 6) * Math.PI), -h / 2 + t + (i / (n * 12)) * (h - 2 * t), R * Math.sin((i / 6) * Math.PI)))), n * 20, t, 8); }
    case "label": { const R = (p.bend || 0) * CM; if (!R) return new T.PlaneGeometry(w, h).translate(0, 0, 0.006); const a = Math.min(w / R, 5.6); return new T.CylinderGeometry(R, R, h, 40, 1, true, -a / 2, a).translate(0, 0, -R); }      // printed words, flat or round a can
    case "screw": return screw(p);
    case "row": return row(p);
    case "cord": return p.path?.length > 1 ? new T.TubeGeometry(curve(p.path, p.closed), p.closed ? 160 : 90, Math.max(0.012, (p.thick || 0.6) * CM / 2), 12, !!p.closed) : new T.SphereGeometry(0.02, 4, 4);
    case "ribbon": return p.path?.length > 1 ? strip(p.path, p.width || 4, p.thick || 0.15) : new T.SphereGeometry(0.02, 4, 4);
    default: return new T.RoundedBoxGeometry(w, h, d, p.round ? 8 : 4, p.round ? Math.min(p.round * CM, r * 0.499) : Math.min(0.06, r * 0.18));
  }
}
const CREASE = new T.LineBasicMaterial({ color: "#2c3440", transparent: true, opacity: 0.35 });          // so that folded layers can be told apart
const lined = (p) => p.form === "cord" || p.form === "ribbon" || p.form === "row";

const quat = (t) => new T.Quaternion().setFromEuler(new T.Euler(...t.map(D)));
// A fold turns about its crease. From where a flap starts and ends this finds the line it turned about, and gives the
// pose k of the way round it; a flap that turns right over goes over the top, not through the table.
function hinge(a, b, k) {
  const q0 = quat(a.turn), dq = quat(b.turn).multiply(q0.clone().invert()); if (dq.w < 0) dq.set(-dq.x, -dq.y, -dq.z, -dq.w);
  const half = Math.acos(Math.min(1, dq.w)), n = V(dq.x, dq.y, dq.z); if (half < 0.17 || n.length() < 1e-4) return null; n.normalize();
  const p0 = V(...a.at), p1 = V(...b.at), d = p1.clone().sub(p0), along = n.clone().multiplyScalar(d.dot(n)); d.sub(along);
  const c = p0.clone().addScaledVector(d, 0.5).addScaledVector(n.clone().cross(d), 0.5 / Math.tan(half)); if (c.distanceTo(p0) > 80) return null;
  const pose = (ang) => { const r = new T.Quaternion().setFromAxisAngle(n, ang); return { at: p0.clone().sub(c).applyQuaternion(r).add(c).addScaledVector(along, k), q: r.multiply(q0) }; };
  const full = 2 * half, over = pose(full / 2).at.y < Math.min(p0.y, p1.y) - 0.5 && full > 2.8; return pose(over ? -k * (2 * Math.PI - full) : k * full);
}

// a part on its way from a to b; k 0..1. Either may be missing: it shrinks away, or grows in.
function between(a, b, k, other) {
  if (!a || !b) { const p = a || b, s = a ? 1 - k : k; return { ...p, k: s, at: a ? [p.at[0], p.at[1] + (other ? 0 : 7 * k), p.at[2]] : p.at }; }
  if (k <= 0 || a === b) return a; if (k >= 1) return b;
  const mix = (x, y) => x.map((v, i) => lerp(v, y[i], k)), swing = Math.max(...a.turn.map((t, i) => Math.abs(t - b.turn[i])));
  const out = { ...(k < 0.5 ? a : b), size: mix(a.size, b.size), at: mix(a.at, b.at), turn: mix(a.turn, b.turn), k: 1, color: a.color === b.color ? a.color : "#" + new T.Color(a.color).lerp(new T.Color(b.color), k).getHexString() };
  const h = swing > 20 && !lined(a) ? hinge(a, b, k) : null; if (h) { out.at = h.at.toArray(); out.q = h.q; }
  else if (swing > 60) out.at[1] += Math.sin(Math.PI * k) * Math.max(a.size[0], a.size[2]) * 0.45;             // a fold goes over, not through
  if (lined(a) && lined(b) && a.path?.length > 1 && b.path?.length > 1) { const p = (a.fine ??= spread(a.path)), q = (b.fine ??= spread(b.path)); out.path = p.map((v, i) => mix(v, q[i])); out.thick = lerp(a.thick || 0.6, b.thick || 0.6, k); out.width = lerp(a.width || 4, b.width || 4, k); }
  if (a.points?.length && a.points.length === b.points?.length) out.points = a.points.map((v, i) => mix(v, b.points[i]));
  return out;
}
// where a part is, in the thing's own frame: a line's middle, or its end when that is what moves
const spot = (p, i = null) => (lined(p) && p.path?.length > 1 ? V(...(p.fine ??= spread(p.path))[i ?? POINTS >> 1]).multiplyScalar(CM) : V(...p.at).multiplyScalar(CM));

export function custom(o, { mat, grips }) {
  const { looks, pre } = looksOf(o), G = new T.Group(), body = new T.Group(), kids = {}; G.add(body);
  const stiff = {}; { let was = "start"; for (const [n, l] of Object.entries(o.looks || {})) { for (const v of l.move || []) for (const id of v.ids) (stiff[was + ">" + n] ||= {})[id] = v; was = n; } }
  const carried = (v, p, q, k) => {                 // where a piece at p, turned q, is when its move is k done
    const r = about(...v.axis, v.deg * k), c = V(...v.about).multiplyScalar(CM); return { p: p.clone().sub(c).applyQuaternion(r).add(c).addScaledVector(V(...v.by).multiplyScalar(CM), k).add(V(0, (v.lift || 0) * CM * Math.sin(Math.PI * k), 0)), q: r.multiply(q) };
  };
  const fades = (b) => new Set(o.looks?.[b]?.fade || []);
  const m = { g: G, custom: true, looks, anchors: { main: { p: V() } }, parts: {} };

  const show = (a, b, k) => {                       // draws the thing k of the way from look a to look b
    const from = (k > 0 && pre[a + ">" + b]) || looks[a] || looks.start, to = looks[b] || from, ids = new Set([...from, ...to].map((p) => p.id)), seen = new Set(), other = !to.some((p) => from.some((q) => q.id === p.id)), mv = (k > 0 && k < 1 && stiff[a + ">" + b]) || {}, fade = fades(b);
    for (const id of ids) {
      const was = from.find((q) => q.id === id), p = mv[id] ? was : between(was, to.find((q) => q.id === id), k, other || fade.has(id)); if (!p || p.k < 0.02) continue; seen.add(id);
      const key = JSON.stringify([p.form, p.size, p.path, p.points, p.thick, p.width, p.round, p.taper, p.closed, p.gap, p.hole, p.bend]), skin = p.form + p.finish + p.color + (p.text || "") + (p.ink || "");
      let e = kids[id]; if (!e) { e = kids[id] = new T.Mesh(); e.castShadow = e.receiveShadow = true; body.add(e); }
      if (e.userData.key !== key) { e.geometry.dispose(); e.geometry = geometry(p); e.userData.key = key; if (p.form === "sheet" && p.size[1] < 0.06) { e.children[0]?.geometry.dispose(); e.clear(); e.add(new T.LineSegments(new T.EdgesGeometry(e.geometry, 30), CREASE)); } }
      if (e.userData.skin !== skin) { e.material = material(p, mat); e.userData.skin = skin; e.castShadow = p.finish !== "glass"; }
      if (lined(p)) { e.position.set(0, 0, 0); e.rotation.set(0, 0, 0); if (p.k < 1) e.position.y = 0.7 * (1 - p.k); } else { e.position.set(...p.at).multiplyScalar(CM); p.q ? e.quaternion.copy(p.q) : e.rotation.set(...p.turn.map(D)); }
      if (mv[id]) { const w = carried(mv[id], e.position, e.quaternion, k); e.position.copy(w.p); e.quaternion.copy(w.q); }
      e.userData.of = p.of || id; e.userData.form = p.form; e.scale.setScalar(p.k); e.visible = true;
    }
    for (const [id, e] of Object.entries(kids)) if (!seen.has(id)) e.visible = false;
  };
  const box = (name) => { show(name, name, 0); body.updateMatrixWorld(true); const b = new T.Box3(); for (const e of Object.values(kids)) if (e.visible) b.expandByObject(e); return b.isEmpty() ? new T.Box3(V(-0.2, 0, -0.2), V(0.2, 0.2, 0.2)) : b; };
  const boxes = Object.fromEntries(Object.keys(looks).map((n) => [n, box(n)])), b0 = boxes.start, all = Object.values(boxes).reduce((a, b) => a.union(b), new T.Box3());
  const w = b0.max.x - b0.min.x, d = b0.max.z - b0.min.z;
  m.mid = b0.getCenter(V()); m.near = Math.max(0.12, Math.hypot(w, d, b0.max.y - b0.min.y) / 2);                                       // how large it is itself, without what comes off it
  m.r = Math.max(0.12, Math.hypot(Math.max(-all.min.x, all.max.x), Math.max(-all.min.z, all.max.z)) * 0.85); m.h = Math.max(0.03, b0.max.y);

  // what lies on it, or is done to it, is on top of the middle of what is there now: a ray down finds the top there
  const ray = new T.Raycaster(), sizeOf = (e) => { if (!e.geometry.boundingBox) e.geometry.computeBoundingBox(); return new T.Box3().copy(e.geometry.boundingBox).applyMatrix4(e.matrixWorld); };
  // the tallest first, so that the ray only has to be tried on what could still be higher than what it has hit
  const tallest = () => Object.values(kids).filter((e) => e.visible).map((e) => ({ e, b: sizeOf(e) })).sort((p, q) => q.b.max.y - p.b.max.y); let shown = null;
  const top = (x, z, fall) => {
    let y = -Infinity; ray.set(V(x, 50, z), V(0, -1, 0));
    for (const { e, b } of shown || tallest()) { if (b.max.y <= y) break; if (x < b.min.x - 1e-4 || x > b.max.x + 1e-4 || z < b.min.z - 1e-4 || z > b.max.z + 1e-4) continue; const hit = ray.intersectObject(e, false)[0]; if (hit) y = Math.max(y, hit.point.y); }
    return y > -Infinity ? y : fall;
  };
  const main = {}, places = {};
  for (const n of Object.keys(looks)) {
    box(n); shown = tallest(); const c = boxes[n].getCenter(V()); main[n] = V(c.x, top(c.x, c.z, boxes[n].max.y), c.z);
    places[n] = Object.fromEntries(looks[n].map((p) => { const q = spot(p); return [p.id, V(q.x, Math.max(q.y, top(q.x, q.z, q.y)), q.z)]; }));
  }
  shown = null;
  for (const id of new Set(Object.values(looks).flat().map((p) => p.id))) if (id !== "main") m.anchors[id] = { p: V() };
  // the named parts: a tool comes at them from the side they face, on the first piece of each
  const named = [...new Set(Object.values(looks).flat().map((p) => p.of).filter(Boolean))], faces = {}, sizes = {}, mids = {};
  for (const n of Object.keys(looks)) {
    faces[n] = {}; mids[n] = {}; if (!named.length) continue; box(n);
    for (const g of named) {
      const mine = looks[n].filter((p) => p.of === g); if (!mine.length) continue; const first = mine[0], ax = V(...(first.face || [0, 1, 0])).normalize(), at = first.spot ? V(...first.spot).multiplyScalar(CM) : spot(first), e = kids[first.id];
      ray.set(at.clone().addScaledVector(ax, 40), ax.clone().negate()); const hit = first.spot ? null : ray.intersectObjects(first.face ? [e] : mine.map((p) => kids[p.id]), false)[0]; places[n][g] = hit ? hit.point : at; faces[n][g] = ax; if (first.face) ax.own = true;
      const b = new T.Box3(); for (const p of mine) b.expandByObject(kids[p.id]); sizes[g] ??= b.getSize(V()).length() / 2; mids[n][g] = b.getCenter(V());
    }
  }
  m.anchors.in_front = { p: V(0, 0.02, b0.max.z + 0.25), axis: V(0, 1, 0) };                                        // on the floor before it: a bowl under a tap or a filter
  m.anchors.under = { p: V((b0.min.x + b0.max.x) / 2, 0, (b0.min.z + b0.max.z) / 2), axis: V(0, 1, 0) };             // a towel it is laid on
  for (const g of named) m.anchors[g] = { p: V(), axis: V(0, 1, 0), name: g.replaceAll("_", " "), size: sizes[g] };

  const pose = (a, b, k) => {
    body.rotation.y = 0; show(a, b, k); if (m.basin && m.top) { const e = kids[m.basin.id]; m.top.position.set(e.position.x, e.position.y - m.basin.at[1] * CM, e.position.z); m.top.visible = e.visible; }          // what is in it goes where it goes
    m.mid.lerpVectors(boxes[a].getCenter(V()), boxes[b].getCenter(V()), k); m.h = lerp(boxes[a].max.y, boxes[b].max.y, k); m.anchors.main.p.lerpVectors(main[a], main[b], k);
    for (const [id, q] of Object.entries(m.anchors)) if (!["main", "in_front", "under"].includes(id)) {
      q.mid = mids[b][id] || mids[a][id];
      const x = places[a][id], y = places[b][id], v = k > 0 && a !== b && q.name && x && Object.entries(stiff[a + ">" + b] || {}).find(([n]) => kids[n]?.userData.of === id)?.[1]; if (v) q.p.copy(carried(v, x, NONE, k).p); else q.p.lerpVectors(x || y || main[a], y || x || main[b], k);
      if (q.name && (faces[a][id] || faces[b][id])) { q.axis.copy(faces[a][id] || faces[b][id]); if (v && faces[a][id]?.own) q.axis.applyQuaternion(about(...v.axis, v.deg * k)); else if (k > 0.5 && faces[b][id]) q.axis.copy(faces[b][id]); }
    }
  };
  m.parts.look = { o: new T.Group(), now: "start", states: Object.fromEntries(Object.keys(looks).map((n) => [n, { p: V(), q: new T.Quaternion() }])), morph: pose };
  G.add(m.parts.look.o);

  m.over = (p) => { const l = G.worldToLocal(p.clone()); return G.localToWorld(V(l.x, Math.max(l.y, top(l.x, l.z, l.y)), l.z)); };       // the top of whatever is there

  // turns one part about its own upright axis, or the whole thing
  m.spin = (id, deg) => {
    const n = m.anchors[id]; if (n?.name) {
      const one = Object.values(kids).find((e) => e.visible && e.userData.of === id); if (!one || !/^(cylinder|cone|ring|cup|dome|ball|tube|capsule|screw|hex)$/.test(one.userData.form) || Math.abs(V(0, 1, 0).applyQuaternion(one.quaternion).dot(n.axis)) < 0.9) return;      // only what is round turns
      const r = new T.Quaternion().setFromAxisAngle(n.axis, D(deg)); for (const e of Object.values(kids)) if (e.visible && e.userData.of === id) { if (!/^(screw|hex)$/.test(e.userData.form)) e.position.sub(n.p).applyQuaternion(r).add(n.p); e.quaternion.premultiply(r); } return; }
    const e = kids[id]; if (e) e.quaternion.multiply(new T.Quaternion().setFromAxisAngle(V(0, 1, 0), D(deg))); else body.rotation.y = D(deg);
  };
  // a whole thing that is carried or turned over is held on both sides; a named part, where it is worked on
  const known = {}, stiffly = (a, b) => (known[a + ">" + b] === undefined ? (known[a + ">" + b] = holds(a, b)) : known[a + ">" + b]);
  const holds = (a, b) => {
    const L = stiff[a + ">" + b]; if (!L) return null; const list = [...new Set(Object.values(L))]; box(a);
    return list.flatMap((v) => {
      const mine = looks[a].filter((p) => v.ids.includes(p.id)), all = mine.length === looks[a].length, B = new T.Box3(); for (const p of mine) if (kids[p.id]) B.expandByObject(kids[p.id]);
      const c = B.getCenter(V()), wide = all || (B.max.x - B.min.x > 2.2 && Math.abs(v.deg) < 20), far = (q) => carried(v, q, NONE, 1).p.distanceTo(q) + Math.abs(v.deg) / 200;
      const turn = V(...v.axis), hub = V(...v.about).multiplyScalar(CM), out = c.clone().sub(hub); out.addScaledVector(turn, -out.dot(turn));      // a door is pulled at the edge away from its hinge
      const edge = !all && Math.abs(v.deg) > 20 && Math.hypot(...v.by) < 2 && out.length() > 0.12 ? hub.clone().addScaledVector(turn, c.clone().sub(hub).dot(turn)).addScaledVector(out, 1.8) : null;
      return (edge ? [edge] : wide ? [V(B.max.x, c.y, c.z), V(B.min.x, c.y, c.z)] : [v.grab ? V(...v.grab).multiplyScalar(CM) : places[a][mine[0].of] || c]).map((q) => ({ id: mine[0].of || mine[0].id, far: far(q), whole: all, at: (k) => carried(v, q, NONE, k).p }));
    }).filter((x) => x.far > 0.04).sort((x, y) => y.far - x.far);
  };

  // which parts move most between two looks, and where each is on the way: that is what the hands take hold of
  m.movers = (a, b, A = pre[a + ">" + b] || looks[a]) => stiffly(a, b) || looks[b].concat(A.filter((p) => !looks[b].some((q) => q.id === p.id))).map((p) => {
    const f = A.find((q) => q.id === p.id), t = looks[b].find((q) => q.id === p.id); if (f === t) return null; let i = null, far = 0;
    if (!f || !t) return { id: p.id, far: 0.35, at: (k) => { const q = between(f, t, k); return spot(q).add(V(0, lined(q) ? 0.7 * (1 - q.k) : 0, 0)); } };
    if (lined(p) && f.path && t.path) for (const j of [0, 5, 9, 14, 18, 22, POINTS - 1]) { const e = spot(f, j).distanceTo(spot(t, j)); if (e > far + 0.02) { far = e; i = j; } } else far = spot(f).distanceTo(spot(t)) + f.turn.reduce((s, x, j) => s + Math.abs(x - t.turn[j]), 0) / 400 + Math.max(...f.size.map((x, j) => Math.abs(x - t.size[j]))) * CM * 0.4;
    return { id: p.id, far, at: (k) => { if (lined(p)) return spot(f, i).lerp(spot(t, i), k); const q = between(f, t, k); return spot(q).add(V(0, (q.size[1] * CM) / 2, 0)); } };
  }).filter((x) => x && x.far > 0.04).sort((x, y) => y.far - x.far);

  // how one hand picks it up: round something upright, by the edge if it is flat, from above otherwise
  const c = b0.getCenter(V()), slim = Math.min(w, d);
  if (m.h < 0.3) m.grip = { ...grips.PINCH, r: Math.min(0.12, m.h / 2), p: V(c.x + (w > d ? w * 0.28 : 0), m.h * 0.5, b0.max.z - Math.min(0.1, d * 0.2)) };
  else if (slim < 0.95 && m.h > 0.7) m.grip = { ...grips.ROUND, r: slim / 2, p: V(c.x, Math.min(m.h * 0.55, m.h - 0.35), c.z) };
  else if (slim < 1.3) m.grip = { ...grips.OVER(slim / 2), p: V(c.x, m.h * 0.62, c.z) };
  else m.grip = { ...grips.OVER(0.16), p: V(b0.max.x - 0.12, m.h * 0.72, c.z + d * 0.12) };
  m.big = m.r > 1.15; m.tip = V(c.x, 0, c.z); m.size = V(w, m.h, d);
  if (looks.start.some((p) => p.form === "cup")) { const cups = looks.start.filter((q) => q.form === "cup"), p = cups.filter((q) => Math.hypot(q.at[0] - cups[0].at[0], q.at[2] - cups[0].at[2]) < 1 && q.size[0] <= cups[0].size[0]).pop(), R = (p.size[0] * CM) / 2, y = p.at[1] * CM; m.area = { y: y + p.size[1] * CM * 0.36, low: y - p.size[1] * CM * 0.42, rx: R * 0.86, rz: ((p.size[2] * CM) / 2) * 0.86, deep: true }; m.basin = p; m.mouth = V(p.at[0] * CM - R, y + (p.size[1] * CM) / 2, p.at[2] * CM); m.liquid = null; }
  if (WATER.test(o.name || "")) m.liquid = "#cfe6ee";
  if (o.tool) {                                      // a tool is drawn standing on its tip; it lies on the table until it is picked up
    const t = o.tool, at = (q) => V(...(q || [0, 0, 0])).multiplyScalar(CM), R = ((t.thick || 2.4) * CM) / 2, hold = { power: () => grips.HANDLE(at(t.grip), V(...(t.along || [0, 1, 0])), R), upright: () => grips.UPRIGHT(at(t.grip), R), pinch: () => ({ ...grips.PINCH, p: at(t.grip), local: true }), wide: () => ({ ...grips.ROUND, r: R, p: at(t.grip) }), flat: () => ({ ...grips.FLAT, p: at(t.grip) }) }[t.hold || "upright"];
    Object.assign(m, { tool: true, big: false, tip: at(t.tip), grip: hold(), r: Math.min(m.r, 0.55), ...(t.tilt && { tilt: t.tilt }), ...(t.yaw !== undefined && { useYaw: t.yaw }) });
    if (t.mouth) Object.assign(m, { mouth: at(t.mouth), liquid: "#a9d3e2" });
    if (t.nozzle) m.nozzle = { p: at(t.nozzle), dir: V(...(t.spray || [-1, 0, 0])).normalize() };
    if (!t.stands) { m.lay = { q: new T.Quaternion().setFromAxisAngle(V(1, 0, 0), Math.PI / 2), y: Math.max(0.02, b0.max.z) }; if (m.h > 1.2) m.long = m.h; }
  }
  for (const k of Object.keys(stiff)) stiffly(...k.split(">"));                                             // worked out now: finding the holds redraws the thing
  m.stiff = (a, b) => { const L = stiff[a + ">" + b]; return L ? Object.values(L)[0] : null; }; m.refit = (b) => !!o.looks?.[b]?.back; m.fades = (a, b) => fades(b).size > 0;
  pose("start", "start", 0); return m;
}
