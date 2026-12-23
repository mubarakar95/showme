// Things the library has no model for, built from simple parts that a language model describes (shape "custom").
//
//   build   [{id, form, size, at, turn, color, finish, ...}]: sizes in cm, `at` is the middle of the part, y = 0 the table
//             form   box, cylinder, cone, ball, ring, cup (open at the top), sheet (points: its outline, seen from
//                    above), cord (path: the points it runs through) or ribbon (the same, but flat)
//   looks   {name: {change: [parts], gone: [ids]}}: how the thing looks later on. Each look starts from the one before
//             it and lists only the parts that differ. `cut` divides a sheet along new creases first, which can't be
//             seen until the pieces move (server/showme/folding.py works them out). A step moves the thing from one look to the next, and every
//             part glides to its new place, size and turn: a sheet folds, a cord goes round, a peel comes off.
//
// Other models change by parts with fixed states; this one has a single part, "look", whose states are the looks.
import * as T from "../vendor/three.bundle.js";

const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), D = T.MathUtils.degToRad, lerp = T.MathUtils.lerp, CM = 0.1;
const POINTS = 28;
const num = (x, d) => (Number.isFinite(x) ? x : d), tri = (a, d) => (Array.isArray(a) && a.length === 3 ? a.map((x, i) => num(x, d[i])) : [...d]);

function clean(p) {
  return { ...p, size: tri(p.size, [5, 5, 5]).map((x) => Math.max(0.05, Math.abs(x))), at: tri(p.at, [0, 0, 0]), turn: tri(p.turn, [0, 0, 0]), color: /^#[0-9a-f]{6}$/i.test(p.color || "") ? p.color : "#9aa1ab", k: 1 };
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
  const thin = ["sheet", "ribbon", "cup"].includes(p.form);
  const m = { wood: () => mat.wood(c, dark), metal: () => mat.steel(c, 0.26), plastic: () => mat.gloss(c), rubber: () => mat.rubber(c), glass: () => mat.glass(c, 0.32), cloth: () => mat.cloth(c, null, 3, 3),
    paper: () => mat.matt(c), leather: () => mat.paint(c, 0.6), food: () => mat.paint(c, 0.5), skin: () => mat.paint(c, 0.7) }[p.finish]?.() || mat.paint(c);
  return thin ? two(m) : m;
}

// ------------------------------------------------------------ shapes
const curve = (path) => new T.CatmullRomCurve3(path.map((q) => V(...q).multiplyScalar(CM)), false, "centripetal");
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

function geometry(p) {
  const [w, h, d] = p.size.map((x) => x * CM), r = Math.min(w, h, d);
  switch (p.form) {
    case "cylinder": { const b = Math.min(r * 0.12, 0.05), pts = [[0, -h / 2], [0.5 - b / w, -h / 2], [0.5, -h / 2 + b], [0.5, h / 2 - b], [0.5 - b / w, h / 2], [0, h / 2]].map(([x, y]) => new T.Vector2(x * w, y)); return new T.LatheGeometry(pts, 64).scale(1, 1, d / w); }
    case "cone": return new T.CylinderGeometry(w * 0.04, w / 2, h, 56).scale(1, 1, d / w);
    case "ball": return new T.SphereGeometry(0.5, 56, 36).scale(w, h, d);
    case "ring": { const t = Math.min(h, w * 0.45) / 2; return new T.TorusGeometry(Math.max(0.02, w / 2 - t), t, 18, 72).rotateX(Math.PI / 2).scale(1, 1, d / w); }
    case "cup": { const t = Math.min(0.05, w * 0.07), R = w / 2, y = h / 2; return new T.LatheGeometry([[0, -y], [R * 0.92, -y], [R * 0.97, -y + t], [R, y - t / 2], [R - t / 2, y], [R - t, y - t / 2], [R * 0.97 - t, -y + 2 * t], [0, -y + t]].map(([a, b]) => new T.Vector2(a, b)), 72).scale(1, 1, d / w); }
    case "sheet": { const s = new T.Shape(), q = p.points?.length > 2 ? p.points : [[-p.size[0] / 2, -p.size[2] / 2], [p.size[0] / 2, -p.size[2] / 2], [p.size[0] / 2, p.size[2] / 2], [-p.size[0] / 2, p.size[2] / 2]]; q.forEach(([x, z], i) => (i ? s.lineTo(x * CM, -z * CM) : s.moveTo(x * CM, -z * CM))); s.closePath(); const t = Math.max(p.size[1] < 0.06 ? 0.004 : 0.012, Math.min(h, 0.3)), g = new T.ExtrudeGeometry(s, { depth: t, bevelEnabled: false }); return g.rotateX(-Math.PI / 2).translate(0, -t / 2, 0); }
    case "cord": return p.path?.length > 1 ? new T.TubeGeometry(curve(p.path), 90, Math.max(0.012, (p.thick || 0.6) * CM / 2), 12) : new T.SphereGeometry(0.02, 4, 4);
    case "ribbon": return p.path?.length > 1 ? strip(p.path, p.width || 4, p.thick || 0.15) : new T.SphereGeometry(0.02, 4, 4);
    default: return new T.RoundedBoxGeometry(w, h, d, 4, Math.min(0.06, r * 0.18));
  }
}
const CREASE = new T.LineBasicMaterial({ color: "#2c3440", transparent: true, opacity: 0.35 });          // so that folded layers can be told apart
const lined = (p) => p.form === "cord" || p.form === "ribbon";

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
  const m = { g: G, custom: true, looks, anchors: { main: { p: V() } }, parts: {} };

  const show = (a, b, k) => {                       // draws the thing k of the way from look a to look b
    const from = (k > 0 && pre[a + ">" + b]) || looks[a] || looks.start, to = looks[b] || from, ids = new Set([...from, ...to].map((p) => p.id)), seen = new Set(), other = !to.some((p) => from.some((q) => q.id === p.id));
    for (const id of ids) {
      const p = between(from.find((q) => q.id === id), to.find((q) => q.id === id), k, other); if (!p || p.k < 0.02) continue; seen.add(id);
      const key = JSON.stringify([p.form, p.size, p.path, p.points, p.thick, p.width]), skin = p.form + p.finish + p.color;
      let e = kids[id]; if (!e) { e = kids[id] = new T.Mesh(); e.castShadow = e.receiveShadow = true; body.add(e); }
      if (e.userData.key !== key) { e.geometry.dispose(); e.geometry = geometry(p); e.userData.key = key; if (p.form === "sheet" && p.size[1] < 0.06) { e.children[0]?.geometry.dispose(); e.clear(); e.add(new T.LineSegments(new T.EdgesGeometry(e.geometry, 30), CREASE)); } }
      if (e.userData.skin !== skin) { e.material = material(p, mat); e.userData.skin = skin; e.castShadow = p.finish !== "glass"; }
      if (lined(p)) { e.position.set(0, 0, 0); e.rotation.set(0, 0, 0); if (p.k < 1) e.position.y = 0.7 * (1 - p.k); } else { e.position.set(...p.at).multiplyScalar(CM); p.q ? e.quaternion.copy(p.q) : e.rotation.set(...p.turn.map(D)); }
      e.scale.setScalar(p.k); e.visible = true;
    }
    for (const [id, e] of Object.entries(kids)) if (!seen.has(id)) e.visible = false;
  };
  const box = (name) => { show(name, name, 0); body.updateMatrixWorld(true); const b = new T.Box3(); for (const e of Object.values(kids)) if (e.visible) b.expandByObject(e); return b.isEmpty() ? new T.Box3(V(-0.2, 0, -0.2), V(0.2, 0.2, 0.2)) : b; };
  const boxes = Object.fromEntries(Object.keys(looks).map((n) => [n, box(n)])), b0 = boxes.start, all = Object.values(boxes).reduce((a, b) => a.union(b), new T.Box3());
  const w = b0.max.x - b0.min.x, d = b0.max.z - b0.min.z;
  m.r = Math.max(0.12, Math.hypot(Math.max(-all.min.x, all.max.x), Math.max(-all.min.z, all.max.z)) * 0.85); m.h = Math.max(0.03, b0.max.y);

  // what lies on it, or is done to it, is on top of the middle of what is there now: a ray down finds the top there
  const ray = new T.Raycaster(), top = (x, z, fall) => { ray.set(V(x, 50, z), V(0, -1, 0)); const hit = ray.intersectObjects(Object.values(kids).filter((e) => e.visible), false)[0]; return hit ? hit.point.y : fall; };
  const main = {}; for (const n of Object.keys(looks)) { box(n); const c = boxes[n].getCenter(V()); main[n] = V(c.x, top(c.x, c.z, boxes[n].max.y), c.z); }
  const places = {}; for (const n of Object.keys(looks)) places[n] = Object.fromEntries(looks[n].map((p) => { const c = spot(p); box(n); return [p.id, V(c.x, Math.max(c.y, top(c.x, c.z, c.y)), c.z)]; }));
  for (const id of new Set(Object.values(looks).flat().map((p) => p.id))) if (id !== "main") m.anchors[id] = { p: V() };

  const pose = (a, b, k) => {
    body.rotation.y = 0; show(a, b, k); m.h = lerp(boxes[a].max.y, boxes[b].max.y, k); m.anchors.main.p.lerpVectors(main[a], main[b], k);
    for (const [id, q] of Object.entries(m.anchors)) if (id !== "main") { const x = places[a][id], y = places[b][id]; q.p.lerpVectors(x || y || main[a], y || x || main[b], k); }
  };
  m.parts.look = { o: new T.Group(), now: "start", states: Object.fromEntries(Object.keys(looks).map((n) => [n, { p: V(), q: new T.Quaternion() }])), morph: pose };
  G.add(m.parts.look.o);

  // turns one part about its own upright axis, or the whole thing
  m.spin = (id, deg) => { const e = kids[id]; if (e) e.quaternion.multiply(new T.Quaternion().setFromAxisAngle(V(0, 1, 0), D(deg))); else body.rotation.y = D(deg); };

  // which parts move most between two looks, and where each is on the way: that is what the hands take hold of
  m.movers = (a, b, A = pre[a + ">" + b] || looks[a]) => looks[b].concat(A.filter((p) => !looks[b].some((q) => q.id === p.id))).map((p) => {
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
  if (looks.start.some((p) => p.form === "cup")) { const p = looks.start.find((q) => q.form === "cup"), R = (p.size[0] * CM) / 2, y = p.at[1] * CM; m.area = { y: y + p.size[1] * CM * 0.36, low: y - p.size[1] * CM * 0.42, rx: R * 0.86, rz: ((p.size[2] * CM) / 2) * 0.86, deep: true }; m.mouth = V(-R, y + (p.size[1] * CM) / 2, 0); m.liquid = null; }
  pose("start", "start", 0); return m;
}
