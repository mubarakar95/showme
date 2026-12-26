// Acts a tutorial out as a 3D scene: a worktop with everything on it, a camera that moves in on the work, and a pair
// of hands that pick each thing up, use it, and leave the result behind. draw(step, p) is a pure function of the step
// and how far through it is (0..1), so any moment can be shown, replayed or tested.
import * as T from "../vendor/three.bundle.js";
import { build, V, euler, tex, mat, mesh, rng, canvasTex } from "./models.js";
import { Hand, loadHands } from "./hand.js";
import { timeline, flesh } from "./timeline.js";
import { place } from "./place.js";

const tutPumps = (S) => S.tl.objects.filter((o) => S.m[o.id].stand).map((o) => o.id);

const UP = V(0, 1, 0), D = T.MathUtils.degToRad, clamp = T.MathUtils.clamp, lerp = T.MathUtils.lerp;
const ease = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
export const seg = (p, a, b) => ease((p - a) / (b - a));
const lin = (p, a, b) => clamp((p - a) / (b - a), 0, 1);
const pose = (p, q) => ({ p: p.clone(), q: q.clone() });
const mixPose = (a, b, k, lift = 0) => ({ p: a.p.clone().lerp(b.p, k).add(V(0, lift * Math.sin(Math.PI * k), 0)), q: a.q.clone().slerp(b.q, k) });
const toAxis = (axis) => new T.Quaternion().setFromUnitVectors(UP, axis.clone().normalize());
const turn = (axis, deg) => new T.Quaternion().setFromAxisAngle(axis.clone().normalize(), D(deg));
const BLUE = "#2f6bff";

let env = null, renderer = null;
async function setup() {
  if (!renderer) {
    renderer = new T.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance", preserveDrawingBuffer: true });
    renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFShadowMap; renderer.localClippingEnabled = true;
    renderer.domElement.className = "tut-canvas";
  }
  if (!env) { env = new T.EXRLoader().loadAsync(new URL("../vendor/room.exr", import.meta.url).href); }
  const [e, hands] = await Promise.all([env, loadHands()]);
  if (!e.userData.grey) {                                // take most of the room's brown out, so steel looks like steel
    const d = e.image.data, H = T.DataUtils; e.userData.grey = true;
    for (let i = 0; i < d.length; i += 4) { const r = H.fromHalfFloat(d[i]), g = H.fromHalfFloat(d[i + 1]), b = H.fromHalfFloat(d[i + 2]), l = 0.3 * r + 0.59 * g + 0.11 * b; d[i] = H.toHalfFloat(l + (r - l) * 0.25); d[i + 1] = H.toHalfFloat(l + (g - l) * 0.25); d[i + 2] = H.toHalfFloat((l + (b - l) * 0.25) * 1.04); }
    e.needsUpdate = true;
  }
  e.mapping = T.EquirectangularReflectionMapping;
  return { e, hands };
}

/** Other scenes of the page are drawn by the same renderer: a browser has only a few to give. */
export { setup };
export function render(scene, camera, w, h, dpr = 1) {
  const u = renderer.userData || {}; if (u.w !== w || u.h !== h || u.d !== dpr) { renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); renderer.userData = { w, h, d: dpr }; }
  renderer.render(scene, camera); return renderer.domElement;
}

export class Stage {
  /** ``studio``: no room, only shadows on nothing, so that the page's own colour is the backdrop; { sleeve } is the colour of the sleeves. */
  static async create(tut, studio = null) {
    const { e, hands } = await setup();
    return new Stage(tut, e, hands, studio);
  }

  constructor(tut, e, hands, studio) {
    this.studio = studio; this.look = { yaw: 0, tilt: 0, zoom: 1, x: 0, y: 0 };      // how a page moves the camera and where it puts the picture; `one`: { c, r, az, el }, one camera for all steps, in place of one that moves in on each
    this.t = tut; const s = (this.scene = new T.Scene());
    s.environment = e; s.environmentIntensity = 0.72; if (!studio) s.background = new T.Color("#d8d2c6");
    this.camera = new T.PerspectiveCamera(28, 16 / 9, 0.1, 120);
    const sun = (this.sun = new T.DirectionalLight("#fff3e4", 2.2)); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.normalBias = 0.025; sun.shadow.bias = -0.0004; sun.shadow.radius = 5; s.add(sun, sun.target);
    this.m = {}; this.fx = new T.Group(); this.marks = {}; s.add(this.fx);
    this.tl = timeline(tut);
    for (const o of this.tl.objects) { const m = this.tl.models[o.id] ?? build(o); m.o = o; this.m[o.id] = m; s.add(m.g); m.top = new T.Group(); m.g.add(m.top); }
    for (const st of this.tl.steps) {                 // a bag that goes over a part of something is large enough for it
      const m = this.m[st.uses[0]], q = this.m[st.target]?.custom && this.m[st.target].anchors[st.at]; if (st.action !== "place" || m?.o.shape !== "bag" || !q?.size || m.grown) continue;
      const k = clamp((q.size * 0.85) / m.r, 1, 2.4); m.grown = true; m.g.scale.multiplyScalar(k); for (const c of m.g.children) c.scale.z *= 1.8; m.h *= k; m.r *= k; m.mouth?.multiplyScalar(k); m.grip.p?.multiplyScalar(k);
    }
    this.shown = {}; this.layout(); this.room();
    this.right = new Hand(hands[0], "right"); this.left = new Hand(hands[1], "left"); s.add(this.right.root, this.left.root);
    this.arrow = this.makeArrow(); s.add(this.arrow.ring, this.arrow.line);
    if (studio?.arrow) this.arrow.m.color.set(studio.arrow);
    if (studio?.sleeve) for (const h of [this.right, this.left]) { h.sleeve.material.color.set(studio.sleeve); h.sleeve.material.sheenColor.set(studio.sleeve).lerp(new T.Color("#fff"), 0.5); }
  }

  // ------------------------------------------------------------ where everything stands
  layout() {
    const steps = this.tl.steps, big = [], home = {};
    const host = (id) => { let m = this.m[id]; while (m?.o.on) { const on = m.o.on.split(".")[0]; if (!this.m[on]) break; id = on; m = this.m[id]; } return id; };
    for (const st of steps) for (const id of [st.target, ...st.uses]) { if (!id) continue; const h = host(id); if (this.m[h].big && !big.includes(h) && !this.m[h].stand) big.push(h); }
    for (const o of this.tl.objects) if (this.m[o.id].big && !o.on && !big.includes(o.id) && !this.m[o.id].stand) big.push(o.id);
    const pumped = steps.filter((s) => s.action === "pump").map((s) => s.target), pumps = tutPumps(this);
    let last = big[0];
    for (const st of steps) {
      const h = st.target && host(st.target); if (h && this.m[h].big && !this.m[h].stand) last = h;
      for (const id of st.uses) if (!this.m[id].big && !home[id]) home[id] = last;
      if (st.target && !this.m[st.target].big && !this.m[st.target].o.on && !home[st.target]) home[st.target] = last;
    }
    for (const o of this.tl.objects) if (!this.m[o.id].big && !o.on && !home[o.id]) home[o.id] = last;
    this.rest = {}; const walled = Object.values(this.m).some((m) => m.back); let x = 0; const solo = !big.length; if (solo) big.push(null);
    for (const b of big) {
      const m = b ? this.m[b] : { r: 0.6 }, mine = Object.keys(home).filter((k) => home[k] === (b || undefined)).filter((k) => !this.m[k].o.on);
      const deck = b && m.hole, tools = [], back = [];
      for (const id of mine) (this.m[id].long || this.m[id].tool || deck || walled || m.view || m.side || m.r > 2.5 || (m.custom && m.h > 1) ? tools : back).push(id);
      const r = m.r; x += r + (pumped.includes(b) ? 2.4 : 0);
      if (pumps.length && b === pumped[0]) this.rest[pumps[0]] = { p: V(x - r - 1.3, 0, 0.6), q: euler(0, 12, 0) };
      if (b && !m.o.on) this.rest[b] = { p: V(x, 0, m.back ? -1.7 : 0), q: euler(0, m.yaw || 0, 0) };
      const bw = back.reduce((a, id) => a + this.m[id].r * 2 + 0.35, -0.35); let bx = x - bw / 2 + 0.1;
      const depth = Math.max(...back.map((id) => this.m[id].r), 0.3);
      back.forEach((id, i) => { const t = this.m[id]; this.rest[id] = { p: V(bx + t.r, 0, -(r + 0.35 + depth) + (i % 2 ? 0.12 : -0.06)), q: euler(0, (i % 3) * 7 - 7, 0) }; bx += t.r * 2 + 0.35; });
      let tx = x + r + 0.5; const z0 = m.side ? m.side.z + (m.back ? -1.7 : 0) : m.back ? 1.4 : m.view ? 0.9 : 0.1; if (m.side)
      if (m.back || (m.view && !m.flat)) tx = x + 0.75;                                       // tools lie in front of a wall
      if (m.side) tx = x + m.side.x;
      const stack = tools.filter((id) => !this.m[id].long && !this.m[id].lean && !this.m[id].heavy), long = tools.filter((id) => this.m[id].long || this.m[id].lean);
      for (let i = 0; i < stack.length; i += 2) {                               // small things in pairs, one behind the other
        const pr = stack.slice(i, i + 2), w = Math.max(...pr.map((id) => this.m[id].r)); tx += w;
        pr.forEach((id, k) => { const t = this.m[id]; this.rest[id] = { p: V(tx, 0, pr.length > 1 ? z0 + (k ? -0.15 - t.r : 0.35 + t.r) : z0), q: euler(0, k * 9 - 5, 0) }; }); tx += w + 0.3;
      }
      for (const id of long) { const t = this.m[id], w = t.lean ? 1.5 : 0.42; tx += w; this.rest[id] = { p: V(tx, 0, z0 - (t.lean ? 1.6 : (t.long || 2) / 2)), q: euler(0, 4 - (tx % 1) * 8, 0) }; tx += w + 0.12; }
      for (const id of tools.filter((k) => this.m[k].heavy)) { const t = this.m[id]; tx += t.r + 1.2; this.rest[id] = { p: V(tx, 0, z0 - 1), q: euler(0, 12, 0) }; tx += t.r; }          // a spare wheel, out of the way
      x = Math.max(m.back || m.view ? x + r : 0, tx, x + bw / 2) + 0.9;
    }
    for (const o of this.tl.objects) if (!this.rest[o.id]) { this.rest[o.id] = { p: V(x + this.m[o.id].r, 0, 0), q: new T.Quaternion() }; if ((!o.on && !o.start) || this.t.source === "model") x += this.m[o.id].r * 2 + 0.5; }
    for (const [id, r] of Object.entries(this.rest)) { const l = this.m[id].lay; if (l) { r.p.y += l.y; r.q.multiply(l.q); } }
    this.width = x; this.big = big.filter(Boolean); this.host = host;
  }

  // how far everything that lies or stands on the ground reaches, in any step; hung: the front of a piece of wall that a thing brings with it
  reaches() {
    const all = new T.Box3(), b = new T.Box3(), one = new T.Box3(); let hung = null;
    for (let i = 0; i <= this.tl.steps.length; i++) {
      if (i < this.tl.steps.length) this.state(i, 0); else this.state(i - 1, 1); this.at = null;
      for (const m of Object.values(this.m)) { if (!m.g.visible) continue; m.g.updateWorldMatrix(true, true); one.makeEmpty();
        m.g.traverseVisible((o) => { if (!o.isMesh || !o.geometry.attributes.position?.count) return; o.geometry.computeBoundingBox(); one.union(b.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld)); if (o.userData.of === "wall" && !m.tool) hung = Math.max(hung ?? -99, b.max.z); });
        if (one.min.y < 1.2) all.union(one);
        if (m.back) { const c = m.g.position; all.expandByPoint(V(c.x - m.r - 1.5, 0, c.z)).expandByPoint(V(c.x + m.r, m.h + 1.5, c.z)); } }
    }
    if (all.isEmpty()) all.set(V(-2, 0, -2), V(2, 1, 2)); return { x0: all.min.x, x1: all.max.x, z0: all.min.z, z1: all.max.z, y1: all.max.y, hung };
  }

  room() {
    const s = this.scene, wet = Object.values(this.m).filter((m) => m.hole), cooking = this.t.kind === "cooking" || this.t.scene === "kitchen" || wet.length > 0;
    const walls = Object.values(this.m).filter((m) => m.back), fl = Object.values(this.m).find((m) => m.floor)?.floor || { floor: "wood", outdoors: "road" }[this.t.scene], x0 = fl || this.studio ? -40 : -16, x1 = this.width + (fl || this.studio ? 40 : 16), front = fl || this.studio ? 40 : 4.3, back = walls.length ? -1.7 : this.studio ? -60 : fl === "road" ? -34 : -5.2, sh = new T.Shape();
    sh.moveTo(x0, -front); sh.lineTo(x1, -front); sh.lineTo(x1, -back); sh.lineTo(x0, -back); sh.closePath();
    for (const m of wet) { const c = this.rest[m.id].p, h = new T.Path(), w = m.hole.x, z = m.hole.z; for (let i = 0; i <= 64; i++) { const t = (i / 64) * Math.PI * 2, cx = Math.cos(t), sy = Math.sin(t), X = c.x + w * Math.sign(cx) * Math.abs(cx) ** (2 / 7), Y = -c.z + z * Math.sign(sy) * Math.abs(sy) ** (2 / 7); i ? h.lineTo(X, Y) : h.moveTo(X, Y); } sh.holes.push(h); }
    if (this.studio) { s.add((this.place = place(this, this.reaches(), this.studio))); return; }
    const g = new T.ExtrudeGeometry(sh, { depth: 0.4, bevelEnabled: false, curveSegments: 4 }); g.rotateX(-Math.PI / 2); g.translate(0, -0.4, 0);
    const uv = g.attributes.uv, k = fl ? 0.1 : cooking ? 0.16 : 0.12; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * k, uv.getY(i) * k);
    const top = fl ? tex.floor(fl) : cooking ? new T.MeshPhysicalMaterial({ map: tex.stone(), roughness: 0.34, clearcoat: 0.25, clearcoatRoughness: 0.3 }) : new T.MeshPhysicalMaterial({ map: tex.wood("#b98a5a", "#6b4526"), roughness: 0.6 });
    s.add(mesh(g, top));
    if (fl === "road") { this.outdoors(back, x0, x1); return; }
    const wall = new T.PlaneGeometry(x1 - x0, fl ? 30 : 14), w = mesh(wall, cooking && !fl ? new T.MeshPhysicalMaterial({ map: tex.tiles((x1 - x0) / 5, 14 / 2.5), roughness: 0.25, clearcoat: 0.3 }) : mat.paint(walls[0]?.wall || "#a9b3ad", 0.95), [(x0 + x1) / 2, 6.6, back]); s.add(w);
    if (walls.some((m) => m.skirting)) s.add(mesh(new T.BoxGeometry(x1 - x0, 0.5, 0.16), mat.paint("#f7f5ef"), [(x0 + x1) / 2, 0.25, back + 0.08]));
    s.add(mesh(new T.BoxGeometry(x1 - x0, 6, 0.2), mat.paint(cooking ? "#55675f" : "#6a5442", 0.7), [(x0 + x1) / 2, -3.42, front - 0.15]));
  }

  // a road has a hedge and sky behind it
  outdoors(back, x0, x1) {
    const s = this.scene, sky = new T.MeshBasicMaterial({ map: canvasTex("sky", 1024, 512, (x, w, h) => {
      const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, "#a9c4d8"); g.addColorStop(0.62, "#dfe8ea"); x.fillStyle = g; x.fillRect(0, 0, w, h); const r = rng(8);
      for (let i = 0; i < 2600; i++) { const y = h * (0.6 + 0.4 * Math.sqrt(r())), v = 70 + r() * 60; x.fillStyle = `rgba(${v * 0.72},${v},${v * 0.5},.55)`; x.beginPath(); x.arc(r() * w, y + 8 * Math.sin(i), 5 + r() * 13, 0, 7); x.fill(); } }), toneMapped: false });
    const w = new T.Mesh(new T.PlaneGeometry(x1 - x0 + 60, 44), sky); w.position.set((x0 + x1) / 2, 16, back); s.add(w); s.background = new T.Color("#cfdde4");
  }

  makeArrow() {
    const m = new T.MeshBasicMaterial({ color: BLUE, transparent: true, opacity: 0.92, depthTest: false, toneMapped: false }), ring = new T.Group(), line = new T.Group();
    const arc = new T.Mesh(new T.TorusGeometry(1, 0.035, 10, 60, D(250)), m); arc.rotation.x = Math.PI / 2; const h = new T.Mesh(new T.ConeGeometry(0.12, 0.26, 20), m);
    ring.add(arc, h); const sh = new T.Mesh(new T.CylinderGeometry(0.035, 0.035, 0.6, 12).translate(0, 0.3, 0), m), hd = new T.Mesh(new T.ConeGeometry(0.12, 0.26, 20).translate(0, 0.72, 0), m); line.add(sh, hd);
    for (const o of [arc, h, sh, hd]) o.renderOrder = 20;
    return { ring, line, h, arc, m };
  }

  // ------------------------------------------------------------ poses
  partPose(m, name, state) { const s = m.parts[name].states[state];
    if (s.world) {                                    // it stays on the worktop, whatever the part it came off does
      const o = m.parts[name].o; m.g.updateWorldMatrix(true, false); o.parent.updateWorldMatrix(true, false);
      const rel = o.parent.matrixWorld.clone().invert().multiply(m.g.matrixWorld).multiply(new T.Matrix4().compose(s.p, s.q, V(1, 1, 1))), p = V(), q = new T.Quaternion(); rel.decompose(p, q, V()); return { p, q, s: 1, hide: false, world: true };
    }
    return { p: s.p.clone(), q: s.q.clone(), s: s.s || 1, hide: !!s.hide }; }
  anchor(id, where) {                                 // an anchor in the scene's frame, as things stand right now
    const [name, off] = (where || "main").split("@"), m = this.m[id], b = m.anchors[name] || m.anchors.main;      // "main@40,-20": beside it, in hundredths
    const a = off ? { ...b, p: b.p.clone().add(V(off.split(",")[0] / 100, 0, off.split(",")[1] / 100)) } : b, o = a.part ? m.parts[a.part].o : m.g;
    o.updateWorldMatrix(true, false);
    const q = o.getWorldQuaternion(new T.Quaternion());
    const turned = a.fixed ? m.g.getWorldQuaternion(new T.Quaternion()) : q;
    return { p: a.p.clone().applyMatrix4(o.matrixWorld), axis: a.axis.clone().applyQuaternion(turned).normalize(), grip: a.grip, grip2: a.grip2, pull: a.pull, part: a.part, fixed: a.fixed, q, m, name };
  }
  // a towel under something is spread out as far as the thing on it
  spread(id, where) { return where?.endsWith(".under") ? clamp((this.m[where.split(".")[0]].r * 1.15) / this.m[id].r, 1, 4) : 1; }
  placed(id, where) {                                 // where a thing stands: "rest", "hidden" or "board.main"
    if (!where || where === "rest" || where === "hidden") return pose(this.rest[id]?.p || V(), this.rest[id]?.q || new T.Quaternion());
    const [t, n = "main"] = where.split("."), a = this.anchor(t, n), m = this.m[id], part = a.m.custom && a.m.anchors[n]?.name; if (n === "in_front") a.p.z += m.r; if (n === "under") a.p.y = 0;
    if (part && a.axis.y < 0.5 && m.h > 0.35 && !m.tool && !m.wallHung) {               // on something that faces the viewer or the floor
      if (m.o.shape === "bag") return pose(a.m.g.localToWorld(a.m.anchors[n].mid.clone()).add(V(0.08 * a.axis.x, m.base - m.h * 0.5, 0.16 * a.axis.z)), euler(0, m.yaw || 0, 0));      // pulled over it
      return pose(a.p.clone().addScaledVector(a.axis, a.axis.y < -0.5 ? 0 : 0.05 + m.r * 0.5).add(V(0, m.base - m.h * (a.axis.y < -0.5 ? 1 : 0.5), 0)), euler(0, m.yaw || 0, 0));
    }
    const q = m.wallHung ? new T.Quaternion() : toAxis(a.axis).multiply(euler(0, m.yaw || 0, 0));
    return pose(a.p.clone().add(V(0, m.base, 0)).sub((m.placeTip || (m.tool ? m.tip : V())).clone().applyQuaternion(q)), q);
  }
  // what stands on a thing that is carried goes with it
  riders(id) { for (const [k, w] of Object.entries(this.B.place)) if (w.startsWith(id + ".") && this.m[k].g.visible) { this.set(k, this.placed(k, w)); this.riders(k); } }
  set(id, ps) { const g = this.m[id].g; g.position.copy(ps.p); g.quaternion.copy(ps.q); g.updateMatrixWorld(true); }

  // Puts the scene as it stands at the start of a step, or at its end.
  state(i, which = 0) {
    const st = this.tl.states[i + which];
    for (const id of Object.keys(this.m)) {
      const m = this.m[id]; m.g.visible = st.place[id] !== "hidden"; m.g.scale.setScalar(m.scale0 ??= m.g.scale.x); m.top.position.set(0, 0, 0); m.top.quaternion.identity();
      for (const [n, part] of Object.entries(m.parts)) { const ps = this.partPose(m, n, st.parts[id][n]); part.o.position.copy(ps.p); part.o.quaternion.copy(ps.q); part.o.scale.setScalar(ps.s); part.o.visible = !ps.hide; part.morph?.(st.parts[id][n], st.parts[id][n], 0); }
      if (m.load) m.load.visible = true;
      if (m.o.shape === "plunger") m.g.children[0].scale.setScalar(1);
      if (this.at !== i && m.food) m.g.traverse((o) => { if (o.isMesh && !Array.isArray(o.material)) o.material.clippingPlanes = null; });
      if (m.halves) m.halves.forEach((h) => { h.position.set(0, 0, 0); h.rotation.set(0, 0, 0); });
    }
    const done = new Set(), put = (id) => { if (done.has(id)) return; done.add(id); const w = st.place[id]; if (w && w.includes(".")) put(w.split(".")[0]); const k = this.spread(id, w); this.m[id].g.scale.multiply(V(k, 1, k)); this.set(id, this.placed(id, w)); };
    Object.keys(this.m).forEach(put);
    // food is only rebuilt when it changes: here at the start of a step, after that by the action itself
    if (this.at !== i) { this.at = i; this.levels = {}; for (const id of Object.keys(this.m)) { this.food(id, st.marks[id] || [], 1); this.levels[id] = this.m[id].level; } }
    for (const id of Object.keys(this.m)) this.m[id].level = this.levels[id];
  }

  // ------------------------------------------------------------ food and liquid on things
  food(id, marks, k, fresh = null) {
    const key = JSON.stringify([marks, fresh !== null ? Math.round(k * 40) : 1, fresh]);
    const m = this.m[id]; if (this.shown[id] === key) return; this.shown[id] = key;
    const G = m.top; G.traverse((o) => o.isMesh && !o.userData.keep && o.geometry.dispose()); G.clear();
    const A = m.area || { y: m.h, rx: m.r * 0.6, rz: m.r * 0.6 }, low = A.low ?? A.y;
    const n = marks.length, amount = (j) => (fresh !== null && (Array.isArray(fresh) ? fresh[j] : j >= fresh) ? k : 1);
    let level = low, pool = false;
    marks.forEach((q, j) => { if (q.type === "pool") { level = lerp(low, A.y, q.level * (q.from !== undefined && fresh !== null ? lerp(q.from / q.level, 1, k) : amount(j))); pool = true; } });
    let top = pool ? level : low, bread = false; const spots = [], cuts = marks.filter((q) => q.type === "slices" && q.of);
    marks.forEach((q, j) => {
      const a = amount(j);
      if (q.type === "pool") {
        const c = q.was && fresh !== null ? "#" + new T.Color(q.was).lerp(new T.Color(q.color), k).getHexString() : q.color;
        const R = q.oil ? 0.72 : 1, o = mesh(new T.CylinderGeometry(A.foot ? lerp(A.foot, A.rx, clamp((level - low) / (A.y - low), 0, 1) ** 0.6) * R : A.rx * R, A.foot ? A.foot * R : A.rx * R * (A.deep ? 1 : 0.985), Math.max(0.01, level - low), 72).translate(0, (level + low) / 2, 0), mat.liquid(c, q.oil ? 0.42 : q.clear ? 0.5 : 0.94), [0, 0, 0], [0, 0, 0], false); G.add(o);
      } else if (q.type === "item" && q.shape === "bread") {
        for (let b = 0; b < 2; b++) { const it = build({ id: "b", shape: "bread", color: q.color }).slices[0]; it.position.set(b ? 0.62 : -0.62, top, b ? 0.1 : -0.05); it.rotation.y = b ? 0.12 : -0.08; it.scale.setScalar(0.92); G.add(it); }
        bread = true; top += 0.13;
      } else if (q.type === "slices") {
        const layer = q.of ? cuts.indexOf(q) : 0, back = q.of ? cuts.length - 1 - layer : 0;      // several foods: rows on a board, layers in a bowl
        const N = 6, small = (q.round ? 1 : 0.55) * (back && A.rx !== A.rz ? 0.8 : 1), plate = A.rx === A.rz && !bread;
        for (let i = 0; i < Math.ceil(N * a); i++) {
          let x, z, y = top + 0.045, tilt = 0;
          if (bread) { x = -0.62 + (i % 2 ? 0.26 : -0.24) * (i < 4 ? 1 : 0.1); z = -0.27 + Math.floor(i / 2) * 0.26; y += 0.012 * i; }
          else if (plate) { const an = (i / 5) * Math.PI * 2 + 0.3 + layer * 0.63, R = i === 5 ? 0 : A.rx * 0.62 * (pool ? 0.9 : 1); x = R * Math.cos(an); z = R * Math.sin(an); y += i === 5 ? 0.05 : 0; if (A.foot) { x *= 0.42; z *= 0.42; y += 0.12 + 0.05 * i; tilt = 12; } y += layer * 0.09; }
          else { x = 0.98 - i * 0.27; z = 0.12 + 0.05 * Math.sin(i * 2.3) - 0.62 * back; tilt = 14; y += 0.05; }
          const sl = this.slice(q.color, q.round, q.egg); sl.scale.setScalar(q.egg ? 0.52 * (i % 5 ? 1 : 0.86) : (bread ? 0.62 : plate && q.round ? 0.92 : 1) * small); sl.position.set(x, y, z); sl.rotation.set(0, i * 1.3, D(-tilt)); G.add(sl); spots.push([x, z, 0.38 * small, y + 0.05]);
        }
      } else if (q.type === "heap") {
        const h = 0.2 * a; if (a > 0.05) { const R = A.rx * 0.62 * (0.5 + 0.5 * a), g = new T.LatheGeometry([[R, 0], [R * 0.8, h * 0.3], [R * 0.45, h * 0.8], [R * 0.15, h], [0.001, h * 1.02]].map(([x, y]) => new T.Vector2(x, y)), 48), v = g.attributes.position; for (let i = 0; i < v.count; i++) v.setY(i, v.getY(i) * (1 + 0.12 * Math.sin(v.getX(i) * 13) * Math.cos(v.getZ(i) * 11))); g.computeVertexNormals(); const hm = new T.MeshPhysicalMaterial({ color: q.color, roughness: 1, side: T.DoubleSide }); G.add(mesh(g, hm, [0, low, 0])); if (!pool) top = low + h; }
      } else if (q.kind === "pasta") {
        const r = rng(q.seed * 17 + 5), N = Math.round(70 * a), wet = pool, im = new T.InstancedMesh(penne(), new T.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.45, clearcoat: 0.35, side: T.DoubleSide }), Math.max(1, N)), d = new T.Object3D(), c = new T.Color("#eccb78"); im.count = N; im.castShadow = im.receiveShadow = true;
        for (let i = 0; i < N; i++) { const an = r() * 6.283, R = Math.sqrt(r()), y = wet ? level - 0.05 + 0.07 * r() : top + 0.05 + (1 - R) * 0.34 * r() * (0.4 + 0.6 * a) + (A.rx < 0.75 ? 0.25 * R * R : 0); d.position.set(A.rx * 0.88 * R * Math.cos(an), y, A.rz * 0.88 * R * Math.sin(an)); d.rotation.set((r() - 0.5) * (wet ? 0.3 : 0.9), r() * 6.283, (r() - 0.5) * 0.4); d.updateMatrix(); im.setMatrixAt(i, d.matrix); im.setColorAt(i, c.clone().offsetHSL(0, 0, (r() - 0.5) * 0.08)); }
        G.add(im); if (!wet) { spots.push([0, 0, A.rx * 0.5, top + 0.3 * a], [0, 0, A.rx * 0.85, top + 0.15 * a]); }
      } else if (q.type === "specks") {
        const r = rng(q.seed * 31 + 7), shred = q.kind === "shred", flake = q.kind === "flake", N = Math.round((shred ? 90 : 130) * a);
        if (!N) return;
        const g = shred ? new T.CapsuleGeometry(0.022, 0.2, 3, 6).rotateX(Math.PI / 2) : flake ? new T.BoxGeometry(0.05, 0.008, 0.03) : new T.IcosahedronGeometry(q.kind === "fine" ? 0.013 : 0.024, 0);
        const im = new T.InstancedMesh(g, new T.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.75 }), N), d = new T.Object3D(), c = new T.Color(q.color); im.castShadow = im.receiveShadow = true;
        for (let i = 0; i < N; i++) {
          const an = r() * 6.283, R = Math.sqrt(r()) * 0.92, x = bread ? -0.62 + 0.42 * R * Math.cos(an) : A.rx * R * 0.95 * Math.cos(an), z = bread ? 0.42 * R * Math.sin(an) : A.rz * R * 0.95 * Math.sin(an);
          let y = top + 0.012; for (const [sx, sz, sr, sy] of spots) if ((x - sx) ** 2 + (z - sz) ** 2 < sr * sr) y = Math.max(y, sy + 0.005);
          if (shred) y += 0.02 + r() * 0.04;
          d.position.set(x, y, z); d.rotation.set(r() * 0.5, r() * 6.283, r() * 0.5); d.updateMatrix(); im.setMatrixAt(i, d.matrix); im.setColorAt(i, c.clone().offsetHSL(0, 0, (r() - 0.5) * 0.12));
        }
        G.add(im);
      } else if (q.type === "spread") {                  // butter, jam, mashed avocado: a soft layer on the bread, or in the middle of a plate
        const sh = new T.Shape(), X = bread ? (q.other ? 0.62 : -0.62) : 0, R = (bread ? 0.46 : A.rx * 0.6) * (0.25 + 0.75 * a); for (let i = 0; i <= 72; i++) { const an = (i / 72) * 6.2832, e = R * (1 / Math.max(Math.abs(Math.cos(an)), Math.abs(Math.sin(an))) ** (bread ? 0.7 : 0)) * (1 + 0.05 * Math.sin(an * 5 + 1) + 0.03 * Math.sin(an * 9)); i ? sh.lineTo(e * Math.cos(an), e * Math.sin(an)) : sh.moveTo(e, 0); }
        const g = new T.ExtrudeGeometry(sh, { depth: 0.015, bevelEnabled: true, bevelSize: 0.035, bevelThickness: 0.025, bevelSegments: 4 }).rotateX(-Math.PI / 2); if (a > 0.03) G.add(mesh(g, new T.MeshPhysicalMaterial({ color: q.color, roughness: 0.45, clearcoat: 0.5 }), [X, top + 0.02, 0])); spots.push([X, 0, R, top + 0.06]); if (!q.other) top += bread ? 0.045 : 0;
      } else if (q.type === "drizzle") {
        const pts = []; for (let i = 0; i <= 90; i++) { const u = i / 90, z = lerp(-0.62, 0.62, u) * A.rz * 1.15, w = Math.sqrt(Math.max(0, 1 - (z / A.rz) ** 2 * 0.72)), x = A.rx * 0.95 * w * Math.sin(u * 34); let y = top + 0.02; for (const [sx, sz, sr, sy] of spots) if ((x - sx) ** 2 + (z - sz) ** 2 < sr * sr) y = Math.max(y, sy + 0.012); pts.push(V(x, y, z)); }
        const cut = pts.slice(0, Math.max(3, Math.ceil(pts.length * a))); G.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3(cut), cut.length * 3, 0.026, 8), new T.MeshPhysicalMaterial({ color: q.color, roughness: 0.05, clearcoat: 1, transparent: true, opacity: 0.85 }), [0, 0, 0], [0, 0, 0], false));
      } else if (q.type === "egg") {
        const sh = new T.Shape(); for (let i = 0; i <= 60; i++) { const an = (i / 60) * 6.2832, R = 0.62 * (1 + 0.09 * Math.sin(an * 3 + 1) + 0.06 * Math.sin(an * 5)) * (0.55 + 0.45 * a); i ? sh.lineTo(R * Math.cos(an), R * Math.sin(an)) : sh.moveTo(R * Math.cos(an), R * Math.sin(an)); }
        const cooked = q.cooked ? 1 : 0, wh = new T.ExtrudeGeometry(sh, { depth: 0.02, bevelEnabled: true, bevelSize: 0.05, bevelThickness: 0.025, bevelSegments: 5, curveSegments: 40 }); wh.rotateX(-Math.PI / 2);
        G.add(mesh(wh, new T.MeshPhysicalMaterial({ color: cooked ? "#fbf8f0" : "#f1efe2", transparent: !cooked, opacity: cooked ? 1 : 0.62, roughness: 0.3, clearcoat: 0.7 }), [0, top + 0.03, 0]));
        const y = mesh(new T.SphereGeometry(0.23, 40, 24, 0, 6.2832, 0, 1.5), new T.MeshPhysicalMaterial({ color: "#f3a11a", roughness: 0.18, clearcoat: 1 }), [0.04, top + 0.06, 0.02]); y.scale.y = 0.62; G.add(y);
      } else if (q.type === "whole") {                   // a closed sandwich in the pan
        const w = new T.Group(), fill = q.fill || [], sl = (y, n) => { const b = build({ id: "x", shape: "bread", color: q.color }).slices[0]; if (q.brown?.[n]) { const tint = (m) => { const c = m.clone(); c.color.multiply(new T.Color("#d08a45")); return c; }; b.material = Array.isArray(b.material) ? b.material.map(tint) : tint(b.material); } b.position.y = y; b.scale.set(1.05 * a, 1, 1.05 * a); w.add(b); };
        sl(0, 0); fill.forEach((f, i) => { const d = mesh(new T.CylinderGeometry(0.5 * a, 0.5 * a, 0.06, 40), mat.gloss(f), [0, 0.17 + i * 0.06, 0]); d.scale.z = 0.92; w.add(d); }); sl(0.15 + fill.length * 0.06, 1);
        w.position.y = low; G.add(w); m.whole = 0.17 + fill.length * 0.03 + low;
      } else if (q.type === "halves") {
        for (const s of [-1, 1]) { const h = this.sandwich(q, s); h.position.set(s * lerp(0.0, 0.26, a), low, 0); h.rotation.y = s * -0.14 * a; G.add(h); }
      }
    });
    m.level = pool ? level : top;
  }
  slice(color, round, egg = 0) {
    if (typeof round === "string") return this.fruit(color, round);
    const t = canvasTex("slice" + color + round + egg, 256, 256, (x, w, h) => {
      const c = new T.Color(color), css = (k) => "#" + c.clone().lerp(new T.Color(k > 0 ? "#ffffff" : "#000000"), Math.abs(k)).getHexString(); x.fillStyle = css(0); x.fillRect(0, 0, w, h);
      if (egg) { const g = x.createRadialGradient(128, 128, 10, 128, 128, 66); g.addColorStop(0, "#f7b733"); g.addColorStop(0.8, "#f2a51f"); g.addColorStop(1, "#dba23c"); x.fillStyle = g; x.beginPath(); x.arc(128, 128, 66, 0, 7); x.fill(); return; }
      if (!round) { x.strokeStyle = css(0.35); x.lineWidth = 3; for (let r = 20; r < 120; r += 22) { x.beginPath(); x.arc(128, 128, r, 0, 7); x.stroke(); } x.fillStyle = css(0.5); x.globalAlpha = 0.5; x.fillRect(0, 0, w, h); x.globalAlpha = 1; return; }
      x.fillStyle = css(0.14); x.beginPath(); x.arc(128, 128, 112, 0, 7); x.fill();
      for (let k = 0; k < 5; k++) { x.save(); x.translate(128, 128); x.rotate((k * 6.2832) / 5); x.fillStyle = css(-0.18); x.beginPath(); x.ellipse(0, -62, 33, 38, 0, 0, 7); x.fill(); x.fillStyle = "#f0cf8a"; for (let j = 0; j < 7; j++) { x.beginPath(); x.ellipse(-20 + j * 6.6, -62 + (j % 2 ? 15 : -13), 3.4, 6, 0.3, 0, 7); x.fill(); } x.restore(); }
      x.fillStyle = css(0.42); x.beginPath(); x.arc(128, 128, 15, 0, 7); x.fill();
    });
    const g = new T.CylinderGeometry(0.4, 0.4, 0.085, 48), side = new T.MeshPhysicalMaterial({ color, roughness: 0.25, clearcoat: 0.7 }), face = new T.MeshPhysicalMaterial({ map: t, roughness: 0.28, clearcoat: 0.6 });
    return mesh(g, [side, face, face]);
  }
  // a slice of a fruit or vegetable that is no tomato: its own flesh, in rings or segments, with its peel round it
  fruit(color, flesh) {
    const [inside, kind] = flesh.split("/"), t = canvasTex("fruit" + color + flesh, 256, 256, (x, w, h) => {
      const c = new T.Color(inside), css = (k) => "#" + c.clone().lerp(new T.Color(k > 0 ? "#ffffff" : "#000000"), Math.abs(k)).getHexString(); x.fillStyle = css(0); x.fillRect(0, 0, w, h);
      if (kind === "segments") { x.fillStyle = "#f6efdc"; x.beginPath(); x.arc(128, 128, 118, 0, 7); x.fill(); for (let k = 0; k < 9; k++) { x.save(); x.translate(128, 128); x.rotate((k * 6.2832) / 9); x.fillStyle = css(0); x.beginPath(); x.moveTo(0, -12); x.lineTo(-33, -92); x.quadraticCurveTo(0, -116, 33, -92); x.closePath(); x.fill(); x.restore(); } }
      else if (kind === "rings") { x.strokeStyle = css(-0.16); x.lineWidth = 4; for (let r = 18; r < 126; r += 17) { x.beginPath(); x.arc(128, 128, r, 0, 7); x.stroke(); } }
      else { const g = x.createRadialGradient(128, 128, 20, 128, 128, 128); g.addColorStop(0, css(0.35)); g.addColorStop(0.7, css(0.1)); g.addColorStop(1, css(-0.18)); x.fillStyle = g; x.fillRect(0, 0, w, h); if (kind === "pit") { x.fillStyle = css(-0.22); x.beginPath(); x.arc(128, 128, 34, 0, 7); x.fill(); } }
    });
    const face = new T.MeshPhysicalMaterial({ map: t, roughness: 0.4, clearcoat: 0.4 }); return mesh(new T.CylinderGeometry(0.4, 0.4, 0.085, 48), [new T.MeshPhysicalMaterial({ color, roughness: 0.4 }), face, face]);
  }
  sandwich(q, s) {
    const G = new T.Group(), pl = [new T.Plane(V(s, 0, 0), 0)], clip = (m) => { m.clippingPlanes = pl; m.side = T.DoubleSide; return m; };
    const add = (y, col, k, h) => { const b = build({ id: "x", shape: "bread", color: col }).slices[0]; b.material = b.material.map((m) => clip(m.clone())); b.position.y = y; b.scale.set(1.05 * k, h, 1.05 * k); G.add(b); };
    add(0, q.color, 1, 1); for (const [i, f] of (q.fill || []).entries()) { const d = mesh(new T.CylinderGeometry(0.5, 0.5, 0.075, 40), clip(mat.gloss(f)), [0.0, 0.2 + i * 0.075, 0]); d.scale.z = 0.92; G.add(d); } add(0.17 + (q.fill || []).length * 0.075, q.color, 1, 1);
    // the clipping plane is in the scene's frame, so it follows the plate and the gap between the halves
    G.onBeforeRender = () => {}; G.userData.clip = { pl, s }; return G;
  }

  // ------------------------------------------------------------ one moment of a step
  draw(i, p) {
    const steps = this.tl.steps, st = steps[i], B = (this.B = this.tl.states[i]), A = this.tl.states[i + 1];
    this.state(i, 0); this.fx.traverse((o) => o.isMesh && o.geometry.dispose()); this.fx.clear();
    this.right.root.visible = this.left.root.visible = this.arrow.ring.visible = this.arrow.line.visible = false;
    this.right.root.traverse((o) => 0);
    for (const m of Object.values(this.m)) if (m.hot) m.hot.emissiveIntensity = (B.hot ? 1 : st.action === "heat" ? seg(p, 0.42, 0.6) : 0) * (0.55 + 0.06 * Math.sin(p * 40));
    const f = new Act(this, st, p, B, A, i); f.run();
    for (const m of Object.values(this.m)) { this.alive(m, f, p); m.follow?.(); }
    this.thread(f);
    this.shot(i, p, f); this.hideEndOn(); this.labels = f.labels; this.timer = f.timer; this.tick = f.tick;
    this.scene.traverse((o) => { const c = o.userData.clip; if (!c) return; o.updateWorldMatrix(true, false); c.pl[0].set(V(c.s, 0, 0), 0).applyMatrix4(o.matrixWorld); });
  }

  // water, glow, steam
  alive(m, f, p) {
    const now = (n) => m.parts[n] && (f.partNow[m.id + "." + n] || f.B.parts[m.id][n]);
    const w = now("water");
    if (m.spout && w && w !== "off") {
      const s = m.g.localToWorld(m.spout.clone()), y1 = f.floorBelow(s);
      if (w === "drip") { const u = (p * 3.2) % 1, y = u < 0.35 ? s.y - 0.05 : lerp(s.y - 0.05, y1, ((u - 0.35) / 0.65) ** 2), d = mesh(new T.SphereGeometry(0.055, 16, 12), mat.liquid("#bfe3ee", 0.9), [s.x, y, s.z]); d.scale.y = 1.35; if (u < 0.35) d.scale.multiplyScalar(0.4 + u * 1.7); this.fx.add(d); }
      else this.stream(s, V(s.x, y1, s.z), "#c4e4ee", 0.1 * (f.flow ?? 1), p);
    }
    if (m.glow) { const fresh = Object.values(this.m).find((x) => x.glass && f.B.place[x.id] === `${m.id}.socket`), g = fresh?.glass || m.glow.m, on = now("power") === "on" && now("switch") === "on" && fresh ? f.lit ?? 1 : 0; m.glow.m.color.set(fresh || this.tl.objects.some((o) => o.shape === "bulb") ? "#8c857a" : "#fffdf6"); g.emissiveIntensity = on * 2.6; m.glow.light.intensity = on * 26; }
    if (f.steam && f.steam.id === m.id) {
      const c = m.g.localToWorld(V(0, (m.level || m.h) + 0.1, 0));
      for (let k = 0; k < 7; k++) { const u = (p * 2.2 + k / 7) % 1, o = new T.Sprite(new T.SpriteMaterial({ map: puff(), transparent: true, opacity: 0.3 * Math.sin(u * Math.PI) * f.steam.k, depthWrite: false })); o.position.copy(c).add(V(0.5 * Math.sin(k * 2.4 + u * 2), u * 2.4, 0.4 * Math.cos(k * 1.9))); o.scale.setScalar(0.7 + u * 1.3); this.fx.add(o); }
      if (f.steam.boil) for (let k = 0; k < 16; k++) { const u = (p * 9 + k * 0.37) % 1, a = k * 2.4, R = (m.area.rx * 0.85) * Math.sqrt(((k * 0.618) % 1)); this.fx.add(mesh(new T.SphereGeometry(0.03 + 0.05 * u, 12, 8), mat.liquid("#ffffff", 0.45), [c.x + R * Math.cos(a), c.y - 0.1, c.z + R * Math.sin(a)], [0, 0, 0], false)); }
    }
  }
  // the thread runs from the button to the needle's eye, wherever the needle is
  thread(f) {
    const cloth = Object.values(this.m).find((m) => m.parts.tail), nd = Object.values(this.m).find((m) => m.eye); if (!cloth || !nd || !nd.g.visible) return;
    const has = (f.partNow[cloth.id + ".tail"] || f.B.parts[cloth.id].tail) === "yes"; if (!has) return;
    const a = cloth.g.localToWorld(V(-0.045, 0.16, 0.045)), b = nd.g.localToWorld(nd.eye.clone()), d = a.distanceTo(b), m = a.clone().lerp(b, 0.5), low = cloth.g.position.y + 0.1; m.y = Math.max(low, m.y - Math.min(0.6, d * 0.25)); m.z += Math.min(0.5, d * 0.18);
    this.fx.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3([a, a.clone().add(V(-0.03, 0.05, 0.05)), m, b]), 60, 0.01, 6), new T.MeshPhysicalMaterial({ color: "#e9dcc0", roughness: 0.8 })));
  }
  stream(a, b, color, r, p) {
    const pts = [], n = 14; for (let k = 0; k <= n; k++) { const u = k / n; pts.push(V(lerp(a.x, b.x, u) + 0.012 * Math.sin(u * 14 - p * 90), lerp(a.y, b.y, u * (0.55 + 0.45 * u)), lerp(a.z, b.z, u) + 0.012 * Math.cos(u * 11 - p * 80))); }
    const g = new T.TubeGeometry(new T.CatmullRomCurve3(pts), 40, r, 14), q = g.attributes.position; g.computeVertexNormals();
    this.fx.add(mesh(g, mat.liquid(color, /^#[c-f]/i.test(color) ? 0.72 : 0.92), [0, 0, 0], [0, 0, 0], false));
    const s = mesh(new T.TorusGeometry(r * (1.8 + 0.7 * Math.sin(p * 70)), r * 0.28, 8, 30), mat.liquid(color, 0.55), [b.x, b.y + 0.02, b.z], [90, 0, 0], false); this.fx.add(s);
  }

  // ------------------------------------------------------------ the camera
  shot(i, p, f) {
    const h = f.focus, m = this.m[f.hostId] || {}, [a0, el] = this.tl.steps[i].view || m.view || [-15, m.hole ? 44 : m.custom && m.h > 1.2 ? 24 : 38], az = f.az ?? a0;
    const one = this.look.one, far = one ? { c: V(...one.c), r: one.r } : f.wide, k = one ? 0 : seg(p, 0.2, 0.42) * (1 - 0.35 * seg(p, 0.9, 1));
    const c = far.c.clone().lerp(h.c, k), r = lerp(far.r, h.r, k), asp = this.camera.aspect;
    const d = (r / this.look.zoom * (asp < 1.5 ? 1.5 / asp : 1)) / Math.tan(D(this.camera.fov / 2)), L = this.look, a = D((one ? one.az : az + 5 * (p - 0.5)) + L.yaw), e = D(clamp((one ? one.el : f.el ?? el) + L.tilt, 3, 88));
    this.camera.position.set(c.x + d * Math.sin(a) * Math.cos(e), c.y + d * Math.sin(e), c.z + d * Math.cos(a) * Math.cos(e)); this.camera.lookAt(c);
    const s = this.sun, R = Math.max(5, r * 1.9); s.target.position.copy(c); s.position.copy(c).add(V(-5, 10, 6)); const sc = s.shadow.camera;
    sc.left = sc.bottom = -R; sc.right = sc.top = R; sc.near = 0.5; sc.far = 30; sc.updateProjectionMatrix(); s.target.updateMatrixWorld();
  }
  // an arrow pointing straight at the viewer says nothing
  hideEndOn() { const L = this.arrow.line; if (L.visible) { const d = this.camera.getWorldDirection(V()), a = UP.clone().applyQuaternion(L.quaternion); if (Math.abs(d.dot(a)) > 0.86) L.visible = false; } }
  render(w, h, dpr = 1) {
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); if (this.look.x || this.look.y) { const m = this.camera.projectionMatrix; m.elements[8] -= this.look.x; m.elements[9] -= this.look.y; this.camera.projectionMatrixInverse.copy(m).invert(); } this.camera.updateMatrixWorld(); return render(this.scene, this.camera, w, h, dpr);
  }
  project(v) { const q = v.clone().project(this.camera); return { x: (q.x + 1) / 2, y: (1 - q.y) / 2, ok: q.z < 1 }; }
  dispose() { this.scene.traverse((o) => { if (o.isMesh) o.geometry.dispose(); }); }
}

let penneGeo = null;
function penne() { if (penneGeo) return penneGeo.clone(); const g = new T.CylinderGeometry(0.055, 0.055, 0.34, 12, 6, true), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (Math.abs(y) > 0.16) p.setY(i, y + p.getX(i) * 0.9); } g.rotateX(Math.PI / 2); g.computeVertexNormals(); penneGeo = g; return g.clone(); }
let puffTex = null;
function puff() { if (puffTex) return puffTex; const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d"), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, "rgba(255,255,255,.8)"); g.addColorStop(1, "rgba(255,255,255,0)"); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return (puffTex = new T.CanvasTexture(c)); }

// ------------------------------------------------------------ acting one step out
const ACTIONS = new Set(["place", "carry", "pour", "cut", "stir", "sprinkle", "rinse", "wipe", "twist", "press", "open", "remove", "insert", "heat", "wait", "check", "pump", "hit", "spray", "crack", "scoop", "flip", "stitch", "change", "shake", "tie"]);
// Phases: reach for the thing (0-.14), bring it over (.14-.34), touch (.34-.42), the action (.42-.82),
// away again (.82-1), unless the step leaves it there.
class Act {
  constructor(S, st, p, B, A, i) {
    Object.assign(this, { S, st, p, B, A, i }); this.u = lin(p, 0.42, 0.82); this.labels = []; this.partNow = {};
    this.held = st.uses[0] ? S.m[st.uses[0]] : null; this.tm = st.target ? S.m[st.target] : null;
    if (this.held && (this.held.stand && this.held.big) && this.tm) { this.standing = this.held; this.held = null; }     // a floor pump stays put
    this.stays = this.held && A.place[this.held.id] !== B.place[this.held.id];
    if (this.tm) this.a = S.anchor(st.target, st.at || "main");
    this.part = this.tm?.custom && this.tm.anchors[st.at]?.name ? this.tm.anchors[st.at] : null;                    // a named part of a built thing
    if (this.a && ["carry", "sprinkle"].includes(st.action) && (B.marks[st.target] || []).some((q) => q.shape === "bread")) this.a.p.x -= 0.6;
    // parts of the target this step changes
    this.change = []; for (const id of Object.keys(A.parts)) for (const [n, v] of Object.entries(A.parts[id])) if (B.parts[id][n] !== v) this.change.push({ id, n, from: B.parts[id][n], to: v, m: S.m[id] });
    this.morphs = this.change.filter((c) => c.m.parts[c.n].morph); this.change = this.change.filter((c) => !c.m.parts[c.n].morph);      // a thing that goes from one look to the next
    this.own = this.change.find((c) => this.a && c.id === st.target && c.n === this.a.part);
    const mv = this.morphs.find((c) => c.m === this.tm && c.m.custom); this.goes = mv ? mv.m.stiff(mv.from, mv.to) : null;      // moves in one piece: {ids, about, axis, deg, by}
    const h = st.target ? S.host(B.place[st.target]?.includes(".") ? B.place[st.target].split(".")[0] : st.target) : this.held ? this.held.id : Object.keys(S.m)[0]; this.hostId = h;
    this.frame();
  }

  frame() {
    const { S, st } = this, m = this.tm || this.held || S.m[this.hostId], a = this.a || { p: m ? S.rest[m.id].p.clone() : V() }, zoom = st.zoom;      // a step may name nothing at all
    const flat = this.tm?.custom && this.tm.h < 0.3; if (flat && !this.held) this.el = 58;                // paper and cloth: from above
    const small = this.a?.part || (this.tm && !this.tm.big), r = zoom || (this.tm?.custom ? clamp(this.tm.r * (flat ? 1.02 : 1.35) + 0.3, 0.95, 3.8) : small ? Math.max(1.55, (this.tm?.r || 1) * 1.25) : clamp((this.tm?.r || 1) * 1.02, 1.6, 3.3));
    const c = this.a?.part || st.at ? a.p.clone() : a.p.clone().add(V(0, flat ? 0 : 0.35, 0)); if (this.tm?.hole && !st.at) c.y += 0.2; if (this.tm?.grown) c.y -= this.tm.h * 0.35;
    if (this.tm?.custom && !(flat && !this.part)) this.near(c); this.focus = { c, r: this.r0 || r };
    const t = this.held; if (t?.long > 1.2 && t.useYaw === undefined && !t.tilt && !t.swing) { c.addScaledVector(a.axis || UP, 0.55); this.focus.r = Math.max(r, 1.95); }
    if (st.action === "hit" && !this.tm?.custom) c.y -= 0.8;
    if (st.wide && this.tm) { c.copy(this.tm.g.position); c.y += this.tm.h * 0.45; }
    if (this.tm?.hole && (st.at === "plug" || st.at === "bottom")) this.el = 60;
    const pts = [a.p.clone()]; const src = this.held || this.standing; if (src) { const g = src.g.position.clone(); g.y = Math.max(g.y, 0) + Math.min(src.h, 2) / 2; pts.push(g); }
    if (this.tm && this.tm.big) pts.push(this.tm.g.position.clone()); if (st.action === "scoop" && st.uses[1]) pts.push(S.m[st.uses[1]].g.position.clone());
    const wc = pts.reduce((s, q) => s.add(q), V()).multiplyScalar(1 / pts.length), wr = Math.max(...pts.map((q) => q.distanceTo(wc))) * 0.95 + 1.5; this.wide = { c: wc, r: Math.max(wr, r * 1.12) }; if (this.tm?.custom) { const M = this.tm.g.localToWorld(this.tm.mid.clone()), q = src ? M.clone().lerp(pts[1], 0.4) : M; this.wide = { c: q, r: Math.max(this.tm.near * 1.12 + 0.3 + q.distanceTo(M) * 0.6, src ? q.distanceTo(pts[1]) * 0.75 + 0.8 : 0) }; }
    if (this.tm?.look) this.wide = { c: this.tm.g.localToWorld(this.tm.look.c.clone()), r: this.tm.look.r };
    if (this.standing) { const s = this.standing.g.position; s.set(this.tm.g.position.x - this.tm.r - 1.3, 0, 0.6); this.standing.g.updateMatrixWorld(true); const m2 = s.clone().lerp(a.p, 0.45).add(V(0, 1.7, 0)); this.focus = { c: m2, r: 3.3 }; this.wide = { c: m2.clone(), r: 3.7 }; }
  }

  // a built thing: all of it, or close to the part that is worked on, from the side it faces
  near(c) {
    const { tm, a, part, st } = this; if (st.zoom) { this.r0 = st.zoom; return; }
    if (!part) { c.copy(tm.g.localToWorld(tm.mid.clone())); this.r0 = clamp(tm.near * 1.02 + 0.25, 0.95, 5); return; }
    this.r0 = clamp(Math.max(part.size * 1.5, tm.near * 0.45) + 0.3, 0.75, tm.near * 1.02 + 0.3); c.copy(a.p); const x = a.axis;
    if (st.action === "hit" && x.y > 0.7) a.p.copy(tm.over(a.p));
    if (x.y < 0.8 && !st.view) { this.el = clamp(16 + 30 * x.y, 5, 45); this.az = clamp(T.MathUtils.radToDeg(Math.atan2(x.x, Math.max(x.z, 0.02))), -75, 75) * 0.72 - 12 * (1 - Math.abs(x.x)); if (x.z < -0.7) { this.az = 152; this.el = 20; } this.yaw = Math.abs(this.az + 15) > 14 ? this.az + 15 : 0; }          // the back of a fridge is seen from behind
  }

  // the hands belong to whoever is looking: when the camera goes round, they come from there too
  round(v, back) { return this.yaw ? v.applyAxisAngle(UP, D(back ? -this.yaw : this.yaw)) : v; }
  get facing() { return this.a ? this.round(this.a.axis.clone(), true).z : 0; }

  name(id, part) { const o = this.S.m[id].o; return part ? { handle: "tap handle", slot: "valve screw", main: o.name }[part] || part : o.name; }
  label(text, v) { if (text) this.labels.push({ text, v }); }
  floorBelow(s) { for (const m of Object.values(this.S.m)) if (m.hole && Math.abs(s.x - m.g.position.x) < m.hole.x && Math.abs(s.z - m.g.position.z) < m.hole.z) { const w = this.B.parts[m.id].water; return m.g.position.y + (w === "standing" ? -0.72 : -1.4); } return 0.02; }
  elbow(P, side) { return this.yaw ? this.round(this.reach(P, side).sub(P)).add(P) : this.reach(P, side); }
  reach(P, side) { const s = side === "right" ? 1 : -1; if (this.tm?.knot) return this.tm.pinch.low ? V(P.x + 3.9 * s, P.y - 2.0, P.z + 0.5) : V(P.x + 4.2 * s, Math.max(P.y, 0.4) + 1.3, P.z + 1.4); if (s > 0 && this.tm?.custom) return V(P.x + 4, Math.max(P.y, 0.2) + (this.facing > 0.8 ? 0.1 : 1.2), P.z + 2); if (s > 0 && this.tm?.floor === "wood") return this.facing > 0.8 ? V(P.x + 3.4, P.y - 2.6, P.z + 1.7) : V(P.x + 4, Math.max(P.y, 0.2) + 1.5, P.z + 1.8); if (s < 0 && this.held?.wallHung) return V(P.x - 2.8, P.y - 2.8, P.z + 1.6); if (s < 0 && this.facing > 0.8 && P.y > 1.2) return V(P.x - 1.4, P.y - 3.6, P.z + 2.2); if (s < 0 && this.tm?.custom) return V(P.x - 4, Math.max(P.y, 0.2) + 1.5, P.z + 1.8); if (this.st.action === "crack") return V(P.x + 4 * s, P.y + 0.9, P.z + 1.6); if (this.st.action === "pump") return V(P.x + 1.3 * s, P.y + 0.9, P.z + 4.5); return P.y < -0.5 ? V(P.x + 1.5 * s, 3.4, P.z + 2.7) : V(P.x + 3.2 * s, Math.max(P.y, 0.2) + 0.7, P.z + 4.0); }

  // a hand on a thing at pose ps, by its grip; k: 1 closed, 0 open
  hand(side, g, ps, k = 1, twist = 0, about = null) {
    if (!g) return; const H = this.S[side]; H.root.visible = true;
    const q = ps.q, P = (g.p || V()).clone().applyQuaternion(q).add(ps.p), axis = g.axis.clone(); if (g.local) axis.applyQuaternion(q);
    let arm = g.arm.clone(); if (this.facing > 0.8 && g.type === "pinch") { const w = this.held ? seg(this.p, 0.14, 0.34) * (1 - seg(this.p, 0.88, 1)) : 1; arm.lerp(V(0.75, -0.3, 0.7), w); } if (side === "left" && !g.isLeft) { arm.x *= -1; if (!g.local) axis.x *= -1; } if (twist && about) { arm.applyQuaternion(turn(about, twist)); if (!g.local) axis.applyQuaternion(turn(about, twist)); }
    if (this.tm?.floor === "wood" && this.facing > 0.8 && !g.off) { if (g.type === "power") arm = V(0.85, -0.55, 0.2); else if (g.type === "pinch" && side === "right") { arm = V(1, -0.35, 0.45); axis.set(-0.3, -1, 0); } }
    this.round(arm); if (!g.local) this.round(axis);
    if (g.type === "power" && g.local && !g.keep) { const hz = Math.abs(axis.y) < 0.55; if (!hz && axis.y < 0) axis.negate(); if (hz && axis.z > 0.2 && g.flip !== false) axis.negate(); }
    H.pose("rest", g.type === "press" ? "flat" : g.type, k); H.hold({ p: P, axis, arm, type: g.type, r: g.r || 0.05, skew: g.skew || 0 }, this.elbow(P, side)); return P;
  }
  arrow(kind, at, axis, r, dir, k) {
    const A = this.S.arrow; if (k <= 0.01) return; A.m.opacity = 0.92 * k;
    if (kind === "ring") { A.ring.visible = true; A.ring.position.copy(at); A.ring.quaternion.copy(toAxis(axis)).multiply(euler(0, dir * 70 * this.u * 3, 0)); A.ring.scale.setScalar(r); const e = dir > 0 ? 0 : 250, c = V(Math.cos(D(e)), 0, Math.sin(D(e))); A.h.position.copy(c); const tan = V(-Math.sin(D(e)), 0, Math.cos(D(e))).multiplyScalar(dir > 0 ? -1 : 1); A.h.quaternion.setFromUnitVectors(UP, tan); }
    else { A.line.visible = true; A.line.position.copy(at); A.line.quaternion.copy(toAxis(axis)); A.line.scale.setScalar(r); }
  }

  // the held thing's pose where it touches the work
  contact(off = V()) {
    const m = this.held, a = this.a, yaw = m.useYaw !== undefined ? euler(0, m.useYaw, 0) : new T.Quaternion(), lean = m.tilt ? new T.Quaternion().setFromUnitVectors(UP, V(0.45 * Math.sin(D(m.tilt)), Math.cos(D(m.tilt)), (m.grip.type === "pinch" && this.facing > 0.8 ? -0.6 : 0.9) * Math.sin(D(m.tilt))).normalize()) : new T.Quaternion();
    const q = m.wallHung ? new T.Quaternion() : this.yaw ? turn(UP, this.yaw).multiply(toAxis(this.round(a.axis.clone(), true))).multiply(lean).multiply(yaw) : toAxis(a.axis).multiply(lean).multiply(yaw); if (m.wallHung) return pose(a.p.clone().add(off).sub(m.tip.clone()), q);
    return pose(a.p.clone().add(off).sub(m.tip.clone().applyQuaternion(q)), q);
  }

  // moves changing parts from one state to the next while k goes 0..1
  // a point given in the frame of a part's parent, in the scene
  inPart(m, n, v) { const o = m.parts[n].o.parent; o.updateWorldMatrix(true, false); return o.localToWorld(v); }
  slide(c, k, lift = 0.8, spin = 0, rise = null) {
    const S = this.S, a = S.partPose(c.m, c.n, c.from), b = S.partPose(c.m, c.n, c.to), o = c.m.parts[c.n].o; let ps = mixPose(a, b, k, lift);
    if (rise !== null) ps.p.addScaledVector(this.riseAxis ? this.riseAxis.clone().applyQuaternion(o.parent.getWorldQuaternion(new T.Quaternion()).invert()) : UP, rise); o.position.copy(ps.p); o.quaternion.copy(ps.q); if (spin) o.quaternion.multiply(euler(0, spin, 0)); o.scale.setScalar(lerp(a.s, b.s, k)); o.visible = k < 0.5 ? !a.hide : !b.hide; if (a.hide && !b.hide) o.visible = k > 0.02; if (!a.hide && b.hide) o.visible = k < 0.98; this.partNow[c.id + "." + c.n] = k > 0.5 ? c.to : c.from; o.updateMatrixWorld(true);
  }
  others(k, lift = 0) { for (const c of this.change) if (c !== this.own) this.slide(c, k, lift); }

  run() {
    const { S, st, p, u, held } = this;
    const act = !ACTIONS.has(st.action) ? "place" : (st.action === "carry" && (!held || !this.tm)) ? "place" : st.action === "hit" && !held?.swing ? "press" : st.action === "spray" && !held?.nozzle ? "check"
      : this.goes && ["place", "insert", "remove", "open", "flip", "press"].includes(st.action) ? "change" : st.action;
    const fn = this[{ carry: "dump", change: "change_" }[act] || act];
    if (held) this.start = pose(held.g.position, held.g.quaternion);
    if (st.words || (!this.tm && !["wait", "check", "shake"].includes(act))) { this.words(); return; }                   // nothing to do it to
    const g = this.goes, far = g && Math.hypot(...g.by) > 1.5; this.fits = far && this.part && this.tm.refit(this.morphs.find((c) => c.m === this.tm).to);      // back where it belongs: first brought, then done up
    this.pries = held && act === "change" && g && this.part && !/tweezers|pliers|hook|tongs|magnet|clip/i.test(held.o.name);
    this.morphK = st.action === "tie" ? lin(p, 0.2, 0.86) : act === "twist" && far ? (this.fits ? seg(p, 0.06, 0.32) : seg(p, 0.84, 0.97)) : act === "hit" && g ? seg(p, 0.72, 0.84) : this.pries ? (this.fits ? seg(p, 0.1, 0.36) : seg(p, 0.66, 0.92)) : seg(p, 0.46, 0.8); for (const c of this.morphs) c.m.parts[c.n].morph(c.from, c.to, this.morphK);
    fn.call(this);
    if (this.turned && this.tm?.custom && !(held && !this.part) && (!this.morphs.length || far) && (!far || (p > 0.34 && p < 0.85))) this.tm.spin(st.at, this.turned);
    if (st.food && !st.halve && S.m[st.food].o.name && this.B.place[st.food] !== "hidden") this.label(S.m[st.food].o.name, this.tm.g.localToWorld(V(0.1, (this.tm.area?.y || 0) + 0.3, 0)));
    else if (this.tm) { const part = st.at && st.at !== "main" ? st.at : null, v = S.anchor(st.target, st.at || "main").p; const txt = st.label || (part && this.tm.anchors[part]?.part ? this.name(st.target, part) : this.part?.name || this.tm.o.name); this.label(txt, v); }
    if (held) this.label(held.o.name, held.g.localToWorld(held.wallHung ? V(0, -1.35, 0.05) : held.pin?.clone() || (held.long ? held.tip.clone().lerp(held.grip.p, 0.55) : V(0, held.h * 0.6, 0))));
    if (st.action === "stitch") for (const l of this.labels) l.v.y = Math.max(l.v.y, this.a.p.y);
    if (this.hide) { this.labels = this.labels.filter((l) => l.text === held.o.name); this.labels.unshift({ text: S.m[this.hide].o.name, v: S.m[this.hide].g.localToWorld(V(0, S.m[this.hide].h * 0.5, 0)) }); }
    if (this.standing) this.label(this.standing.o.name, this.standing.g.localToWorld(V(0, 1.6, 0)));
    for (const m of Object.values(S.m)) for (const n of Object.keys(m.parts)) if (!this.change.some((c) => c.m === m && c.n === n) && m.parts[n].states[this.B.parts[m.id][n]].world) { const w = S.partPose(m, n, this.B.parts[m.id][n]); m.parts[n].o.position.copy(w.p); m.parts[n].o.quaternion.copy(w.q); }
    for (const [id, w] of Object.entries(this.A.place)) if (w.endsWith?.(".under") && this.B.place[id] !== w) {         // the towel slides under it while it is in the air
      const m = S.m[id], k = seg(p, 0.44, 0.62), s = lerp(1, S.spread(id, w), k); m.g.scale.setScalar(m.scale0).multiply(V(s, 1, s)); S.set(id, mixPose(S.placed(id, this.B.place[id]), S.placed(id, w), k, 0.05));
    }
    // what the step leaves on things appears as it happens
    for (const id of Object.keys(S.m)) {
      const b = this.B.marks[id] || [], a = this.A.marks[id] || []; if (JSON.stringify(a) === JSON.stringify(b)) { S.food(id, b, 1); continue; }
      const k = this.markK ?? seg(p, 0.5, 0.82), grow = a.length >= b.length, kind = (q) => [q.type, q.seed, q.kind, q.shape, q.of].join(), same = a.map((q) => !b.some((r) => kind(r) === kind(q)));
      if (b.some((q) => q.type === "whole") && st.action === "flip") { S.food(id, b, 1); continue; }      // turned over by the flip itself
      if (st.halve) S.food(id, p < 0.3 ? b : a, seg(p, 0.83, 0.92), 0);
      else if (!grow) S.food(id, k > 0.55 ? a : b, 1); else if (k > 0.01) S.food(id, a, k, same); else S.food(id, b, 1);
    }
  }

  // carries the held thing: fetch it, bring it to `over`, down to `on`, act, and back (or leave it at `end`)
  carry(over, on, during, end = null) {
    const { p, held, S } = this, s = this.start, g = held.grip; let ps;
    const lift = clamp(over.p.y - s.p.y, 0.2, 1.2) * 0.5;
    if (p < 0.14) ps = s; else if (p < 0.34) ps = mixPose(s, over, seg(p, 0.14, 0.34), lift); else if (p < 0.42) ps = mixPose(over, on, seg(p, 0.34, 0.42)); else if (p < 0.82) ps = during(this.u);
    else { const last = during(1); if (end) ps = mixPose(last, end, seg(p, 0.82, 0.88)); else { const home = S.placed(held.id, this.B.place[held.id]); ps = p < 0.88 ? mixPose(last, over, seg(p, 0.82, 0.88)) : mixPose(over, s, seg(p, 0.88, 1), lift); } }
    S.set(held.id, ps); held.g.visible = true; S.riders(held.id);
    const open = end ? 1 - seg(p, 0.86, 0.92) : 1, away = end ? seg(p, 0.88, 1) : 0, come = 1 - seg(p, 0, 0.12), k = Math.min(seg(p, 0.06, 0.14), open);
    const from = pose(ps.p.clone().add(this.round(V(0.6, 0.9, 2.8)).multiplyScalar(Math.max(come, away))), ps.q);
    if (come < 0.98 && away < 0.98) { this.hand("right", g, from, k, this.wrist || 0, this.wristAxis); if (held.grip2 && !this.st.one) this.hand("left", { ...held.grip2, isLeft: true }, from, k); }
    return ps;
  }
  above(d = 0.9) { const c = this.contact(); return pose(c.p.clone().addScaledVector(this.a.axis.y > 0.5 ? this.a.axis : this.a.axis.clone().add(V(0, 0.15, 0)), d), c.q); }

  // a bare hand on an anchor
  bare(ps, g, p0 = 0.3, p1 = 0.88, side = "right", tw = 0) {
    const { p } = this, come = 1 - seg(p, p0 - 0.2, p0), away = seg(p, p1, p1 + 0.1), d = Math.max(come, away); if (d > 0.98) return;
    this.hand(side, g, pose(ps.p.clone().add(this.round(V(side === "right" ? 0.7 : -0.7, 0.9, 2.6)).multiplyScalar(d)), ps.q), Math.min(seg(p, p0 - 0.04, p0 + 0.03), 1 - seg(p, p1 - 0.03, p1 + 0.03)), tw, this.a?.axis);
  }
  gripAt() { const a = this.a, g = a.grip || { type: "point", arm: V(0.5, 0.55, 0.8), axis: V(-1, 0, 0.1), r: 0.02 }; return { ...g, p: g.off?.clone() || V() }; }

  // ------------------------------------------------------------ actions
  // nothing is acted out: things stand as the step finds them, and the words do the work
  words() {
    const S = this.S; this.markK = 0; for (const id of Object.keys(S.m)) S.food(id, this.B.marks[id] || [], 1);
    if (this.tm) this.label(this.tm.o.name, S.anchor(this.st.target, "main").p); this.focus = { ...this.wide };
  }
  // a knot, or a collar folded down: the thing itself knows how it moves (knots.js) and where the hands hold it
  tie() {
    const { tm, p } = this, c = this.morphs.find((x) => x.m === tm && x.m.parts[x.n].hands); if (!c) return;          // just look
    const k = this.morphK, all = (x) => tm.parts[c.n].hands(c.from, c.to, x), at = (x) => 0.2 + 0.66 * x, now = all(k); this.a = { ...this.a, axis: UP.clone(), grip: null };
    for (const side of ["right", "left"]) {
      const l = now[side]; if (!l?.length) continue; let q = l[0].p, i = l.findIndex((h) => k <= h.to), open = 1; if (i < 0) i = l.length - 1; const h = l[i]; q = h.p;
      if (k < h.from) { const b = all(h.from)[side][i].p; if (i) { const a = all(l[i - 1].to)[side][i - 1].p, x = seg(k, l[i - 1].to, h.from); q = a.lerp(b, x).add(V(0, 0.5, side === "left" ? 0 : 0).multiplyScalar(Math.sin(Math.PI * x))); q.x += (side === "right" ? h.wide : -h.wide) * Math.sin(Math.PI * x); open = 1 - Math.sin(Math.PI * x); } else q = b; }
      else if (k > h.to) q = all(h.to)[side][i].p;
      const p0 = Math.max(0.17, at(l[0].from) - 0.02), p1 = Math.min(0.88, at(l[l.length - 1].to)), come = 1 - seg(p, p0 - 0.16, p0), away = seg(p, p1, p1 + 0.1), d = Math.max(come, away); if (d > 0.98) continue;
      const P = tm.g.localToWorld(q.clone()).add(V(side === "right" ? 2.6 : -2.6, tm.pinch.low ? -0.8 : 0.9, 0.7).multiplyScalar(d)); this.hand(side, { ...tm.pinch, p: V() }, pose(P, new T.Quaternion()), Math.min(open, seg(p, p0 - 0.04, p0 + 0.02), 1 - seg(p, p1 - 0.01, p1 + 0.04)));
    }
  }
  // the thing goes from one look to the next, with the hands (or the held tool) on the parts that move most
  change_() {
    const { S, p, held, tm } = this, c = this.morphs.find((x) => x.m === tm) || this.morphs[0]; if (!c) return this.check();
    const k = this.morphK, mv = c.m.movers(c.from, c.to), at = (m, v) => c.m.g.localToWorld(m.at(v)); if (!mv.length) return this.check();
    const a0 = at(mv[0], 0), a1 = at(mv[0], 1), now = at(mv[0], k), way = a1.clone().sub(a0), far = way.length();
    this.focus.c.lerp(a0.clone().lerp(a1, 0.5), 0.35); this.focus.r = Math.max(this.focus.r, far * 0.8 + 0.5); const ax = this.part && this.goes ? this.a.axis.clone() : UP.clone(); this.a = { ...this.a, p: now, axis: ax, grip: null };
    if (mv[0].whole) { this.focus.c.copy(c.m.g.localToWorld(c.m.mid.clone())); this.focus.r = c.m.near * 1.15 + 0.5; }
    if (this.pries) {           // the tool loosens it (or holds it, once it is back), the other hand takes it away
      const a = this.fits ? a1 : a0; this.a.p = a; const q = this.contact(), w = (v) => pose(q.p.clone().add(V(0, 0.02 * Math.sin(v * 40), 0)), turn(V(0, 0, 1), 5 * Math.sin(v * 30) * (1 - seg(v, 0.6, 0.8))).multiply(q.q)); this.carry(this.above(1), q, w); this.a.p = now;
      this.bare(pose(now, new T.Quaternion()), { type: "pinch", r: 0.04, arm: V(0.6, 0.6, 0.8), axis: V(-1, 0, 0.1), p: V() }, this.fits ? 0.14 : 0.6, this.fits ? 0.5 : 0.95, "left");
    } else if (held) { const q = () => this.contact(); this.carry(this.above(1), q(), q); }
    else {
      const g = { type: "pinch", r: 0.03, arm: V(0.6, 0.6, 0.8), axis: V(-1, 0, 0.1), p: V() };
      // each hand takes its own side, so that no arm lies across the work: two parts at once if two move, else the other holds it still
      const mid = c.m.g.position.x, two = mv.slice(1).find((m) => m.far > 0.5 * mv[0].far && Math.abs(at(m, 0).x - a0.x) > 0.35 && (at(m, 1).x - a1.x) * (at(m, 0).x - a0.x) > -0.1);
      const side = (two ? a0.x < at(two, 0).x : (this.tm.custom ? (this.tm.refit(c.to) ? lerp(a0.x, a1.x, 0.65) : lerp(a0.x, a1.x, 0.35)) : a0.x) < mid - 0.25) ? "left" : "right", other = side === "left" ? "right" : "left"; this.bare(pose(now, new T.Quaternion()), g, 0.34, 0.88, side);
      if (two) this.bare(pose(at(two, k), new T.Quaternion()), g, 0.34, 0.88, other);
      else if (c.m.r > 0.5) { const e = c.m.g.localToWorld(V(c.m.r * (other === "left" ? -0.62 : 0.62), Math.max(0.03, c.m.h * 0.5), 0.35)); if (e.distanceTo(now) > 0.6 && e.distanceTo(a1) > 0.6) this.bare(pose(e, new T.Quaternion()), { type: "point", r: 0.02, arm: V(0.6, 0.55, 0.75), axis: V(-1, 0, 0.1), p: V() }, 0.34, 0.88, other); }
    }
    this.others(k); if (far > 0.3) this.arrow("line", a0.clone().add(V(0, 0.18, 0)), way, clamp(far, 0.5, 1.1), 1, seg(p, 0.28, 0.36) * (1 - seg(p, 0.55, 0.64)));
  }
  shake() {
    const { held, p } = this; if (!held) return this.check(); const c = pose((this.tm ? this.a.p.clone().add(V(0, 0.9, 0)) : this.start.p.clone().add(V(0, 1.2, 0.3))), this.start.q), w = (v) => pose(c.p.clone().add(V(0.05 * Math.sin(v * 44), 0.16 * Math.sin(v * 38), 0)), turn(V(0, 0, 1), 9 * Math.sin(v * 38)).multiply(c.q));
    if (!this.tm) { this.focus.c.copy(c.p).add(V(0, held.h * 0.4, 0)); this.focus.r = Math.max(this.focus.r, held.h * 0.8 + 0.9); } this.others(this.u); this.carry(c, c, w);
  }
  place() {
    const { S, st, held, p } = this; if (!held) return this.tm ? (this.own ? this.fit() : this.check()) : null;
    const end = this.stays && this.A.place[held.id] !== "hidden" ? S.placed(held.id, this.A.place[held.id]) : this.contact(), up = pose(end.p.clone().add(V(0, 1.1, held.wallHung ? 0.5 : 0)), end.q);
    const pot = this.change.find((c) => c.id === held.id), was = pot && held.g.matrixWorld.clone().multiply(new T.Matrix4().compose(S.partPose(held, pot.n, pot.from).p, S.partPose(held, pot.n, pot.from).q, V(1, 1, 1)));
    const item = this.A.place[held.id] === "hidden"; if (item) this.markK = p > 0.84 ? 1 : 0;
    const sway = held.wallHung ? pose(end.p, turn(V(0, 0, 1), -6)) : end;
    this.carry(up, end, () => end, this.stays || item ? (held.wallHung ? sway : end) : null); if (item && p > 0.84) held.g.visible = false;
    if (pot) { const o = held.parts[pot.n].o, l = held.g.matrixWorld.clone().invert().multiply(was); l.decompose(o.position, o.quaternion, o.scale); o.updateMatrixWorld(true); this.change = this.change.filter((c) => c !== pot); }
    this.others(seg(p, 0.45, 0.6)); this.arrow("line", end.p.clone().add(V(0, held.h + 0.95, 0)), V(0, -1, 0), 0.9, 1, seg(p, 0.2, 0.3) * (1 - seg(p, 0.42, 0.5)));
  }
  dump() {      // tips what is on the held thing onto the target
    const { held, a, st } = this, hang = pose(a.p.clone().add(V(0.9 + (held.r || 1) * 0.55, 1.35, 0.1)), held.g.quaternion.clone()), mouth = held.mouth || V(-held.r, held.h, 0);
    const tip = (k) => { const q = turn(V(0, 0, 1), 58 * k).multiply(euler(0, 0, 0)), m = a.p.clone().add(V(0.25, 0.75, 0)); return mixPose(hang, pose(m.sub(mouth.clone().applyQuaternion(q)), q), k); };
    this.focus.r = Math.max(this.focus.r, 2.35); this.focus.c.add(V(0.35, 0.45, 0));
    this.markK = seg(this.p, 0.5, 0.72); this.carry(hang, tip(0.2), (u) => tip(lerp(0.2, 1, seg(u, 0, 0.35)) * (1 - seg(u, 0.85, 1))));
    const marks = this.B.marks[held.id] || [], sl = marks.find((q) => q.type === "slices" && !(st.only && q.of && !st.only.includes(q.of))); if (sl && this.u > 0.12 && this.u < 0.75) for (let k = 0; k < 4; k++) { const v = clamp((this.u - 0.14 - k * 0.12) / 0.2, 0, 1); if (v <= 0 || v >= 1) continue; const s = this.S.slice(sl.color, sl.round); s.scale.setScalar(sl.round ? 0.9 : 0.5); const from = held.g.localToWorld(mouth.clone()); s.position.copy(from).lerp(a.p.clone().add(V(0.2 * k - 0.3, 0.1, 0.1 * k)), v); s.rotation.set(v * 2, 0, v * 3); this.S.fx.add(s); }
  }
  pour() {
    const { held, a, p, S } = this; if (!held) return this.check(); if (!held.mouth) return this.place();
    const wideMouth = Math.hypot(held.mouth.x, held.mouth.z) > 0.2, deg = wideMouth ? 52 : 108, y0 = this.surface(), lip = V(a.p.x + (held.drip ? 0 : 0.18), y0 + (held.drip ? 0.3 : this.tm.r < 0.8 ? 0.75 : 1.0), a.p.z);
    if (this.tm.o.empty || (this.tm.custom && this.tm.area)) lip.y = Math.max(lip.y, this.tm.g.position.y + this.tm.h + 0.12);       // over the rim of something tall
    const side = pose(V(lip.x + held.r + 0.75, lip.y - held.h * (wideMouth ? 0.62 : 0.35), lip.z + 0.15), new T.Quaternion()); side.p.y = Math.max(side.p.y, this.tm.big ? this.tm.g.position.y + this.tm.h + 0.15 : 0.7);
    const tip = (k) => { const q = turn(V(0, 0, 1), deg * k); return mixPose(side, pose(lip.clone().sub(held.mouth.clone().applyQuaternion(q)), q), ease(k)); };
    this.carry(side, tip(0.25), (u) => tip(lerp(0.25, 1, seg(u, 0, 0.22)) * (1 - seg(u, 0.84, 1))));
    this.markK = lin(this.u, 0.2, 0.88); this.others(lin(this.u, 0.3, 0.9));
    if (this.u > 0.17 && this.u < 0.9) { const m = held.g.localToWorld(held.mouth.clone()), pool = (this.B.marks[held.id] || []).find((q) => q.type === "pool"); if (held.drip) for (let k = 0; k < 2; k++) { const v = (p * 9 + k / 2) % 1, d = mesh(new T.SphereGeometry(0.03, 14, 10), mat.liquid(this.liquid(), 0.95), [m.x, lerp(m.y - 0.03, this.surface(), v * v), m.z]); d.scale.y = 1.4; S.fx.add(d); }
      else if (pool || !held.area || held.liquid || !(this.B.marks[held.id] || []).length) S.stream(m, V(m.x - 0.08, this.surface(), m.z), this.liquid(pool), wideMouth ? 0.075 : 0.045, p);
      if (this.tm.o.shape === "colander" && (this.B.marks[held.id] || []).some((q) => q.kind === "pasta")) this.fall(m, this.surface(), "", "pasta"); }
  }
  liquid(pool) { return pool ? pool.color : this.held.liquid || this.held.o.color || "#cfe6ee"; }
  surface() { const m = this.tm; if (m.hole) return m.g.position.y - 1.35; const y = m.level ?? (m.area ? m.area.y : 0); return m.area ? m.g.localToWorld(V(0, y, 0)).y : this.a.p.y; }
  sprinkle() {
    const { held, a, p } = this; if (!held) return this.check(); if (!held.mouth) return this.place(); const scoop = !!held.load, y0 = this.surface();
    const lip = V(a.p.x + 0.12, y0 + 1.15, a.p.z), deg = held.o.shape === "bag" || held.o.shape === "sack" ? 112 : 132, side = pose(V(lip.x + held.r + 0.7, Math.max(lip.y - 0.4, (this.tm.big ? this.tm.g.position.y + this.tm.h : 0) + 0.4), lip.z + 0.1), scoop ? euler(0, 0, -68) : new T.Quaternion());
    const tip = (k, u) => { const sh = Math.sin(u * 46) * 0.07 * k, q = turn(V(0, 0, 1), scoop ? lerp(-68, -128, k) : deg * k + sh * 60), spread = V(0.42 * Math.sin(u * 7), sh, 0.3 * Math.cos(u * 6)).multiplyScalar(Math.min(1, this.tm.r * 0.7) * k); return mixPose(side, pose(lip.clone().add(spread).sub(held.mouth.clone().applyQuaternion(q)), q), ease(k)); };
    this.carry(side, tip(0.25, 0), (u) => tip(lerp(0.25, 1, seg(u, 0, 0.2)) * (1 - seg(u, 0.86, 1)), u)); this.markK = lin(this.u, 0.22, 0.9); this.others(lin(this.u, 0.3, 0.9));
    if (held.load) held.load.visible = this.u < 0.4;
    if (this.u > 0.18 && this.u < 0.88) this.fall(held.g.localToWorld(held.mouth.clone()), y0, held.o.shape === "packet" ? "#d9c391" : held.o.color || "#ffffff", this.kind(held));
  }
  kind(m) { return this.S.tl.speck(m.o); }
  fall(m, y1, color, kind) {
    const r = rng(5), big = kind === "shred" || kind === "soil" || kind === "pasta", g = kind === "pasta" ? penne() : kind === "shred" ? new T.CapsuleGeometry(0.024, 0.2, 3, 6) : new T.IcosahedronGeometry(kind === "soil" ? 0.065 : 0.022, 0), mt = new T.MeshPhysicalMaterial({ color: kind === "soil" ? "#3f2919" : kind === "pasta" ? "#eccb78" : color, side: T.DoubleSide, roughness: 0.8 }), N = big ? 26 : 44, im = new T.InstancedMesh(g, mt, N), d = new T.Object3D(); im.castShadow = true;
    for (let k = 0; k < N; k++) { const v = (this.p * 7 + r()) % 1, a = r() * 6.283, R = (0.08 + 0.3 * v) * Math.sqrt(r()); d.position.set(m.x + R * Math.cos(a), lerp(m.y, y1, v * v * 0.8 + v * 0.2), m.z + R * Math.sin(a)); d.rotation.set(a, v * 6, a * 2); d.updateMatrix(); im.setMatrixAt(k, d.matrix); } this.S.fx.add(im);
  }
  cut() {
    if (this.held?.blades) return this.snip(); if (this.tm?.custom && !this.st.food && this.held) return this.slit();
    const { S, held, a, p, u } = this; if (!held) return this.check(); const id = this.st.food, f = id && S.m[id], n = 6, bread = this.st.halve;
    const W = f?.food === "egg" ? 0.24 : 0.34, cx = bread ? a.p.x : lerp(a.p.x + W, a.p.x - W + 0.02, Math.floor(u * n) / n), y = a.p.y + 0.02, stroke = (u * n) % 1;
    const c = this.contact(V(cx - a.p.x, 0, 0)), top = bread ? 0.62 : f ? f.h * 0.92 : 0.5, chop = (v) => { const s = (v * n) % 1, h = bread ? lerp(top, 0.02, seg(v, 0.05, 0.9)) : lerp(top, 0, seg(s, 0.1, 0.8)) + 0.25 * seg(s, 0.88, 1); return pose(c.p.clone().add(V(0, h, 0.32 * Math.sin((bread ? v * 26 : s * 9)))), c.q); };
    this.carry(pose(c.p.clone().add(V(0, 1.5, 0.2)), c.q), chop(0), chop); this.markK = u;
    if (f) { f.g.visible = u < 0.985 && p < 0.83; if (u > 0) { const pl = new T.Plane(V(-1, 0, 0), cx + 0.01); f.g.traverse((o) => { if (o.isMesh) { o.material.side = T.DoubleSide; o.material.clippingPlanes = [pl]; } }); const R = Math.sqrt(Math.max(0, 0.44 ** 2 - (cx - a.p.x) ** 2)); if ((f.food === "round" || f.food === "egg") && f.g.visible) { const egg = f.food === "egg", e = 0.195 * Math.sqrt(Math.max(0, 1 - ((cx - a.p.x) / 0.3) ** 2)), s = S.slice(egg ? "#fbf8f1" : f.o.color || "#cf2f25", egg ? true : flesh(f.o), egg ? 1 : 0); if (egg) s.scale.set(e / 0.4, 0.05, e / 0.4); else s.scale.set(R / 0.4, 0.2, R / 0.42); s.rotation.set(0, 0, D(90)); s.position.set(cx, f.g.position.y + (egg ? 0 : 0.36), f.g.position.z); S.fx.add(s); } } else f.g.traverse((o) => { if (o.isMesh) o.material.clippingPlanes = null; }); }
    const lh = pose(V(a.p.x - (bread ? 0.75 : 0.2) - 0.12 * u, a.p.y + (bread ? 0.35 : 0.34) , a.p.z + 0.06), new T.Quaternion());
    this.bare(lh, { type: "claw", r: 0.3, arm: V(0.75, 0.25, 0.9), axis: V(-1, 0.05, 0.4), p: V() }, 0.34, 0.84, "left");
  }
  stir() {
    for (const [id, w] of Object.entries(this.A.place)) if (w === "hidden" && this.B.place[id] !== "hidden") { const n = this.S.m[id], k = 1 - seg(this.p, 0.45, 0.75); n.g.visible = k > 0.02; n.g.scale.multiplyScalar(Math.max(k, 0.02)); }      // mashed in
    const { S, a, p, u } = this; let h = this.held; const y = (this.tm.area?.low || 0.1), R = (this.tm.area?.rx || 0.6) * 0.5;
    if (!h) return this.check(); const pt = (v) => { const an = v * Math.PI * 6; const c = this.contact(); return pose(c.p.clone().add(V(R * Math.cos(an), this.tm.g.position.y + y + 0.08 - a.p.y, R * Math.sin(an))), c.q); };
    const over = pose(pt(0).p.clone().add(V(0, 1.7, 0)), pt(0).q); this.carry(over, pt(0), pt); this.markK = lin(u, 0.1, 0.9); if (this.B.hot) this.steam = { id: this.tm.id, k: 1 };
    this.arrow("ring", this.tm.g.localToWorld(V(0, (this.tm.level || y) + 0.03, 0)), UP, R * 1.25, -1, seg(p, 0.42, 0.5) * (1 - seg(p, 0.78, 0.84)));
  }
  rinse() {
    const { S, held, tm } = this; if (!held) return this.check(); const f = Object.values(S.m).find((m) => m.spout), s = f ? f.g.localToWorld(f.spout.clone()) : this.a.p.clone();
    const c = pose(V(s.x, tm.g.position.y - 0.1, s.z + 0.05), new T.Quaternion()), m = held; c.p.y -= m.h * 0.3; const wash = (u) => pose(c.p.clone().add(V(0.09 * Math.sin(u * 20), 0.05 * Math.sin(u * 31), 0.07 * Math.cos(u * 17))), turn(V(0.3, 0.2, 1), 32 * Math.sin(u * 15)));
    this.focus = { c: V(s.x, tm.g.position.y + 0.35, s.z), r: 2.2 }; if (f) { this.partNow[f.id + ".water"] = this.p > 0.3 && this.p < 0.88 ? "run" : "off"; if (f.parts.lever) f.parts.lever.o.rotation.z = D(30 * (seg(this.p, 0.26, 0.32) - seg(this.p, 0.86, 0.9))); }
    this.carry(pose(c.p.clone().add(V(0.4, 0.95, 0.5)), c.q), wash(0), wash);
    if (this.p > 0.36 && this.p < 0.88) { const top = held.g.position.y + held.h * 0.8, keep = this.floorBelow.bind(this); this.floorBelow = () => top; const r = rng(3); for (let k = 0; k < 22; k++) { const v = (this.p * 9 + r()) % 1, an = r() * 6.283, R = 0.35 + v * 0.55; S.fx.add(mesh(new T.SphereGeometry(0.028, 8, 6), mat.liquid("#d4edf4", 0.8), [s.x + R * Math.cos(an), top + 0.18 * Math.sin(v * 3.1) - v * v * 0.9, s.z + R * Math.sin(an)], [0, 0, 0], false)); } }
  }
  wipe() {
    const { held, a, p, u, tm } = this; if (!held) return this.press(); if (held.o.shape === "knife" && tm.custom && /stone|steel|sharpen|hone|strop/i.test(tm.o.name)) return this.saw(true); const big = this.part ? clamp(this.part.size * 0.6, 0.1, 0.6) : tm.big && !this.st.at ? Math.min(1.1, (tm.custom ? tm.near : tm.r) * 0.5) : clamp(tm.r * 0.45, 0.18, 0.5), fd = tm.food, s1 = Math.abs(a.axis.x) > 0.8 ? V(0, 0, 1) : V(1, 0, 0), s2 = a.axis.clone().cross(s1).normalize();
    const at = (v) => { const c = this.contact(); return pose(c.p.clone().addScaledVector(s1, big * Math.sin(v * Math.PI * 6)).addScaledVector(s2, big * 0.6 * Math.sin(v * Math.PI * 4)).add(V(0, fd ? -0.12 * Math.sin(v * Math.PI * 6) ** 2 : 0, 0)), c.q); };
    this.carry(this.above(1), at(0), at); this.markK = lin(u, 0, 0.9); this.others(lin(u, 0.35, 0.65));
    if (tm.parts.crater && this.B.parts[tm.id].crater === "yes" && p > 0.42 && p < 0.84) this.fall(a.p.clone().add(V(0, -0.1, 0.08)), a.p.y - 1.5, "#ece7dc", "grain");
    if (fd) this.bare(pose(tm.g.position.clone().add(V(-0.36, 0.3, 0.05)), new T.Quaternion()), { type: "claw", r: 0.32, arm: V(0.8, 0.1, 0.8), axis: V(0, 1, 0), p: V() }, 0.3, 0.9, "left");
  }
  twist() {
    if (this.goes && !this.morphFar()) this.a.fixed = true;                                            // a knob goes a quarter of the way round, once
    const { S, st, held, p, u, own } = this, dir = st.direction === "anticlockwise" ? 1 : -1, n = this.a.fixed ? 1 : 3, D1 = this.a.fixed ? 90 : 78, s = (u * n) % 1, k = Math.min(n, Math.floor(u * n) + (u < 1 ? seg(s, 0, 0.68) : 0)), grip = u >= 1 ? 0 : lerp(0, 1, seg(s, 0, 0.68)) - seg(s, 0.72, 1), turned = dir * D1 * k, hd = dir * (D1 * (this.a.fixed ? k : grip) - (this.a.fixed ? 0 : 34)) * (p > 0.42 && p < 0.82 ? 1 : seg(p, 0.3, 0.42) * (1 - seg(p, 0.82, 0.86)));
    this.turned = turned; const m = this.tm, fixed = this.a.fixed, c = own, part = this.a.part && m.parts[this.a.part].o, off = c && ["off", "out", "none"].includes(c.to) && !fixed, on = c && !off && !fixed;
    const ax0 = on ? m.anchors[this.a.name].axis.clone().applyQuaternion(S.partPose(m, c.n, c.to).q).applyQuaternion(m.g.quaternion).normalize() : this.a.axis.clone(), rise = m.o.shape === "door" ? 0.34 : 0.42; let carryK = 0; this.riseAxis = ax0; if (this.a.part && m.parts[this.a.part].still) return this.nuts(dir);
    if (c && fixed) this.slide(c, lin(k / n, 0, 1), 0);
    else if (off) { carryK = held ? seg(p, 0.86, 1) : seg(p, 0.82, 0.95); this.slide(c, carryK, 1.2, carryK ? 0 : turned, carryK ? rise * (1 - carryK) : rise * (k / n)); }
    else if (on) { const f = seg(p, 0.04, 0.32); this.slide(c, f, 1.4, f < 1 ? 0 : turned, f < 1 ? rise * f : rise * (1 - k / n)); }
    else if (part && !fixed) { const st0 = S.partPose(m, this.a.part, this.B.parts[m.id][this.a.part]); part.quaternion.copy(st0.q).multiply(euler(0, turned, 0)); part.updateMatrixWorld(true); }
    for (const o of this.change) if (o !== c) this.slide(o, o.n === "water" ? 0 : lin(u, 0.2, 0.9), 0);
    for (const o of this.change) if (o.n === "water") { const to = o.to; this.partNow[o.id + ".water"] = st.drain ? (p < 0.46 ? o.from : p < 0.86 ? "run" : to) : u > 0.6 ? to : o.from; if (st.drain) this.flow = clamp(1.25 - 1.15 * lin(p, 0.5, 0.86), 0.12, 1); }
    this.a = S.anchor(st.target, st.at || "main"); this.a.axis = ax0; if (on && p < 0.32 && held) { this.a.p = this.inPart(m, c.n, S.partPose(m, c.n, c.to).p.clone().add(m.anchors[this.a.name].p.clone().applyQuaternion(S.partPose(m, c.n, c.to).q))).addScaledVector(ax0, rise); }
    if (off && carryK && held) this.a.p = this.inPart(m, c.n, S.partPose(m, c.n, c.from).p.clone().add(m.anchors[this.a.name].p.clone().applyQuaternion(S.partPose(m, c.n, c.from).q))).addScaledVector(ax0, rise);
    if (on && held) { const w = part.getWorldPosition(V()).add(V(0, 0.15, 0)); this.focus.c = this.inPart(m, c.n, S.partPose(m, c.n, c.to).p.clone()).addScaledVector(ax0, 0.2); this.bare(pose(w, new T.Quaternion()), { type: "pinch", r: 0.2, arm: V(0.6, 0.6, 0.8), axis: V(-1, 0, 0.1), p: V() }, 0.1, 0.32, "left"); }
    this.wristAxis = ax0; if (this.fits && this.focus.c.distanceTo(this.a.p) > this.focus.r) { this.focus.c.copy(this.a.p); this.focus.r = Math.max(this.focus.r, 2.2); }      // look where it goes, not where it lay
    if (held && held.food === undefined && held.tool) {
      const q0 = this.contact(), use = (v) => { const q = turn(ax0, hd).multiply(q0.q), lift = u < 1 && s > 0.68 ? 0.16 * Math.sin(Math.PI * lin(s, 0.68, 1)) : 0; return pose(this.a.p.clone().addScaledVector(ax0, lift * (held.useYaw !== undefined ? 1 : 0.3)).sub(held.tip.clone().applyQuaternion(q)), q); };
      this.wrist = hd * 0.8; this.carry(this.above(1.15), use(0), use);
    } else if (held) {        // the held thing itself is screwed in (a bulb)
      const end = S.placed(held.id, `${st.target}.${st.at || "main"}`), use = () => pose(end.p.clone().add(V(0, rise * (1 - k / n), 0)), turn(ax0, turned).multiply(end.q)); this.wrist = hd * 0.7; this.others(p > 0.86 ? 1 : 0); this.carry(pose(end.p.clone().add(V(0, 1.4, 0)), end.q), use(), use, end); if (p > 0.86 && this.A.place[held.id] === "hidden") held.g.visible = false;
    } else { const g = this.gripAt(), a = this.a; this.bare(pose(a.p, new T.Quaternion()), g, on ? 0.2 : 0.36, off ? 0.94 : 0.86, "right", hd - (this.goes && dir > 0 && this.facing > 0.8 ? 65 : 0)); }
    const r = this.a.part && m.big !== undefined && m.r > 2 ? 0.75 : this.held?.useYaw !== undefined ? 0.95 : 0.8; this.arrow("ring", fixed ? this.a.p.clone().addScaledVector(ax0, 0.12) : this.a.p.clone(), ax0, r, dir > 0 ? 1 : -1, seg(p, 0.3, 0.4) * (1 - seg(p, 0.8, 0.86)));
  }
  press() {
    const { S, st, held, p, u, own, a, tm } = this, ax = a.axis; this.others(lin(u, 0.2, 0.95));
    if (own) { this.slide(own, seg(u, 0.05, 0.95), 0); this.a = S.anchor(st.target, st.at || "main"); this.bare(pose(this.a.p, new T.Quaternion()), this.gripAt(), 0.36); this.arrow("line", this.a.p.clone().addScaledVector(ax, 1.5), ax.clone().negate(), 1, 1, seg(p, 0.3, 0.4) * (1 - seg(p, 0.75, 0.82))); this.lit = seg(u, 0.4, 0.6); return; }
    const pump = held?.stand, amp = pump ? 0.55 : 0.07, n = pump ? 6 : 3, d = (v) => amp * (0.5 - 0.5 * Math.cos(v * Math.PI * 2 * n));
    if (held) { const c = this.contact(), end = this.stays && this.A.place[held.id] !== "hidden" ? c : null; this.carry(this.above(1.1), c, (v) => pose(c.p.clone().addScaledVector(ax, pump ? -0.0 + d(v) * 0.75 : -d(v) * 0.4), c.q), end); if (pump) { const cup = held.g.children[0]; cup.scale.set(1 + 0.12 * (1 - d(this.u) / amp), 1 - 0.25 * (1 - d(this.u) / amp) * (p > 0.4 && p < 0.84 ? 1 : 0), 1 + 0.12 * (1 - d(this.u) / amp)); } if (this.A.place[held.id] === "hidden" && p > 0.86) held.g.visible = false; }
    else { const g = this.gripAt().type === "point" && !a.grip ? { type: "flat", r: 0, arm: V(0.4, 0.2, 1), axis: ax.clone(), p: V() } : this.gripAt(); this.bare(pose(a.p.clone().addScaledVector(ax, -d(u) * 0.6), new T.Quaternion()), g, 0.36); if (st.at === "edge") this.bare(pose(a.p.clone().add(V(-1.15, 0, -0.12)).addScaledVector(ax, -d(u) * 0.6), new T.Quaternion()), g, 0.36, 0.88, "left"); }
    this.markK = lin(u, 0.1, 0.9); this.arrow("line", a.p.clone().addScaledVector(ax, pump ? 2.2 : 1.25), ax.clone().negate(), 0.95, 1, seg(p, 0.3, 0.42) * (1 - seg(p, 0.76, 0.84)));
  }
  remove() {
    const { S, st, held, p, u, own, a, tm } = this, ax = a.axis.clone(), lift = own && tm.o.shape === "plant";
    if (lift) return this.unpot();
    if (own) {
      const pull = held ? seg(u, 0.55, 0.75) : seg(u, 0.1, 0.55), go = held ? seg(p, 0.74, 0.96) : seg(p, 0.66, 0.9), away = tm.g.quaternion.clone().invert(), d = ax.clone().applyQuaternion(away).multiplyScalar((a.pull ?? (held ? 0.35 : 0.85)) * pull * (1 - go));
      const o = tm.parts[own.n].o, f = S.partPose(tm, own.n, own.from), b = S.partPose(tm, own.n, own.to), wig = held ? 0 : 5 * Math.sin(u * 30) * (1 - pull); const ps = mixPose({ p: f.p.clone().add(d), q: f.q }, b, go, 0.7);
      o.position.copy(ps.p); o.quaternion.copy(ps.q).multiply(euler(wig, 0, wig)); o.visible = b.hide ? go < 0.95 : true; o.updateMatrixWorld(true); this.partNow[own.id + "." + own.n] = go > 0.5 ? own.to : own.from;
    }
    if (own) for (const c of this.change) if (c !== own) {         // a second part comes out too, with the other hand where it can be held
      const n2 = Object.entries(tm.anchors).find(([, q]) => q.part === c.n && q.grip), k1 = seg(p, 0.56, 0.68), k2 = seg(p, 0.74, 0.94); if (!n2 || c.m !== tm) { const far = S.partPose(c.m, c.n, c.from).p.distanceTo(S.partPose(c.m, c.n, c.to).p) > 0.05; this.slide(c, seg(p, 0.86, 0.97), far ? 0.3 : 0); continue; }
      const f = S.partPose(tm, c.n, c.from), b = S.partPose(tm, c.n, c.to), d = ax.clone().applyQuaternion(tm.g.quaternion.clone().invert()).multiplyScalar(0.7 * k1 * (1 - k2)), o = tm.parts[c.n].o, ps = mixPose({ p: f.p.clone().add(d), q: f.q }, b, k2, 0.5); o.position.copy(ps.p); o.quaternion.copy(ps.q); o.updateMatrixWorld(true);
      this.bare(pose(S.anchor(st.target, n2[0]).p, new T.Quaternion()), { ...n2[1].grip, p: V() }, 0.54, 0.94, "left"); }
    if (!own) this.others(seg(p, 0.6, 0.8), 0.6);
    if (held && !held.tool) {       // the held thing comes out of the target
      const hid = this.B.place[held.id] === "hidden", s = hid ? S.placed(held.id, `${st.target}.${st.at || "main"}`) : this.start, out = this.stays && this.A.place[held.id] !== "hidden" ? S.placed(held.id, this.A.place[held.id]) : S.placed(held.id, "rest"), k = seg(p, 0.4, 0.86), ps = mixPose(s, out, k, 1.1); if (hid) held.g.scale.setScalar(lerp(1.6, 1, k)); S.set(held.id, ps); S.riders(held.id); held.g.visible = !hid || p > 0.4; this.bare(ps, { ...held.grip, p: (held.grip.p || V()).clone().multiplyScalar(held.g.scale.x) }, 0.34, 0.9); this.focus.c.lerp(out.p, 0.35); this.focus.r = Math.max(this.focus.r, 3.9);
    } else if (held) { const c = this.contact(), pry = (v) => { const q = turn(V(0.5, 0, -1), 16 * Math.sin(Math.min(v, 0.7) * 13) * seg(v, 0.05, 0.2)).multiply(c.q); return pose(a.p.clone().sub(held.tip.clone().applyQuaternion(q)), q); }; this.a = a; this.carry(this.above(1.1), c, pry); }
    else { const n = S.anchor(st.target, st.at || "main"); this.bare(pose(own ? n.p : a.p.clone().addScaledVector(ax, 0.6 * seg(u, 0.2, 0.8)), new T.Quaternion()), this.gripAt(), 0.36, 0.9); if (own && n.grip2) this.bare(pose(n.p, new T.Quaternion()), { ...n.grip2, p: n.grip2.off.clone() }, 0.36, 0.9, "left"); }
    const ad = held?.tool ? UP : ax; this.arrow("line", a.p.clone().addScaledVector(ad, 0.75), ad, 1, 1, seg(p, 0.3, 0.42) * (1 - seg(p, 0.66, 0.74)));
  }
  // a plant comes up out of its pot: one hand on the plant, the other on the pot
  unpot() {
    const { S, st, p, u, own, tm } = this, up = 1.05 * seg(u, 0.1, 0.6) * (1 - seg(p, 0.88, 0.98)), go = seg(p, 0.74, 0.88), f = S.partPose(tm, own.n, own.from), b = S.partPose(tm, own.n, own.to), o = tm.parts[own.n].o, base = tm.g.position.clone();
    tm.g.position.y += up; tm.g.updateMatrixWorld(true); const ps = mixPose(f, b, go, 0.15); o.position.copy(ps.p); o.position.y -= up; o.quaternion.copy(ps.q); o.updateMatrixWorld(true);
    this.bare(pose(tm.g.position.clone().add(V(-0.1, 1.02, 0.1)), new T.Quaternion()), { type: "claw", r: 0.34, arm: V(0.8, 0.25, 0.8), axis: V(-0.3, 1, 0), p: V() }, 0.32, 0.96, "left");
    this.bare(pose(o.localToWorld(V(0, 0.55, 0)), new T.Quaternion()), { ...this.gripAt(), p: V() }, 0.36, 0.88);
    this.focus.c.y += 0.45; this.arrow("line", base.add(V(0, 2.5, 0)), UP, 1, 1, seg(p, 0.3, 0.4) * (1 - seg(p, 0.6, 0.7)));
  }
  // a part goes back where it belongs: fetched, brought over, pushed home
  fit() {
    const { S, st, p, u, own, tm } = this, to = S.partPose(tm, own.n, own.to), a0 = tm.anchors[this.a.name], ax = a0.axis.clone().applyQuaternion(to.q).applyQuaternion(tm.g.quaternion).normalize(), far = own.m.g.quaternion.clone().invert();
    const f = S.partPose(tm, own.n, own.from), hover = { p: to.p.clone().add(ax.clone().applyQuaternion(far).multiplyScalar(0.7)), q: to.q }, k1 = seg(p, 0.24, 0.46), k2 = seg(p, 0.46, 0.62), o = tm.parts[own.n].o, ps = p < 0.46 ? mixPose(f, hover, k1, 0.4) : mixPose(hover, to, k2);
    o.position.copy(ps.p); o.quaternion.copy(ps.q); o.updateMatrixWorld(true); this.partNow[own.id + "." + own.n] = k2 > 0.9 ? own.to : own.from; const end = tm.g.localToWorld(to.p.clone().add(a0.p));
    const rest = this.change.filter((c) => c !== own); rest.forEach((c, i) => S.partPose(c.m, c.n, c.to).p.distanceTo(S.partPose(c.m, c.n, c.from).p) > 0.01 ? this.slide(c, seg(p, 0.7 + i * 0.1, 0.82 + i * 0.1), 0.7) : this.slide(c, k2, 0));
    const n = S.anchor(st.target, st.at || "main"); this.a = n; this.bare(pose(n.p, new T.Quaternion()), this.gripAt(), 0.2, rest.length ? 0.68 : 0.84); this.focus.c = end.clone().lerp(tm.g.localToWorld(f.p.clone()), 0.3);
    this.arrow("line", end.clone().addScaledVector(ax, 1.75), ax.clone().negate(), 1, 1, seg(p, 0.28, 0.38) * (1 - seg(p, 0.6, 0.68)));
  }
  insert() {
    const { S, st, held, p, u, a } = this; if (!held) return this.own ? this.fit() : this.press(); const hide = this.stays && this.A.place[held.id] === "hidden", staying = this.stays && !hide, end = staying && held.big ? S.placed(held.id, this.A.place[held.id]) : this.contact();
    const c = end, over = pose(c.p.clone().addScaledVector(a.axis, held.big ? 1.6 : 1.1), c.q), push = (v) => pose(c.p.clone().addScaledVector(a.axis, held.tool && !hide && !staying ? 0.05 * Math.sin(v * 25) : 0.45 * (1 - seg(v, 0, 0.5))), held.long ? turn(V(1, 0, 0), 30 * seg(v, 0.4, 0.8)).multiply(c.q) : c.q);
    if (held.big && hide) held.g.scale.setScalar(lerp(1, 1.6, seg(p, 0.2, 0.42)));
    this.carry(over, push(0), push, staying || hide ? c : null); this.others(seg(p, hide ? 0.8 : 0.55, 0.84)); if (hide && p > 0.85) held.g.visible = false; if (held.big) this.focus.r = Math.max(this.focus.r, held.r * 1.5);
    this.arrow("line", a.p.clone().addScaledVector(a.axis, 1.5), a.axis.clone().negate(), 0.9, 1, seg(p, 0.28, 0.38) * (1 - seg(p, 0.6, 0.68)));
  }
  pump() {
    const { S, st, p, u } = this, pm = this.standing || this.held; if (!pm?.parts?.rod) return this.press(); this.held = null; const v = this.a.p, r = pm.parts.rod, a = S.partPose(pm, "rod", "down"), b = S.partPose(pm, "rod", "up"), k = 0.5 - 0.5 * Math.cos(u * Math.PI * 2 * 5); r.o.position.lerpVectors(a.p, b.p, k); r.o.updateMatrixWorld(true);
    const h = pm.g.localToWorld(pm.hose.clone()), mid = h.clone().lerp(v, 0.5); mid.y = 0.15; mid.z += 0.9; S.fx.add(mesh(new T.TubeGeometry(new T.CatmullRomCurve3([h, h.clone().add(V(0, -0.05, 0.6)), mid, v.clone().add(V(0.3, 0.35, 0.3)), v.clone().add(V(0, 0.12, 0))]), 70, 0.055, 12), mat.rubber("#1d1d1f")), mesh(new T.CylinderGeometry(0.09, 0.09, 0.3, 20), mat.steel(), [v.x, v.y + 0.08, v.z]));
    for (const s of ["right", "left"]) { const g = pm.anchors.rod.grip, P = r.o.localToWorld(V(s === "right" ? 0.42 : -0.42, 0.22, 0)); this.bare(pose(P, new T.Quaternion()), { ...g, p: V() }, 0.34, 0.86, s); }
    this.others(lin(u, 0, 1)); this.swell = this.change.find((c) => c.n === "air"); this.arrow("line", r.o.localToWorld(V(0, 1.7, 0)), V(0, -1, 0), 0.95, 1, seg(p, 0.34, 0.42) * (1 - seg(p, 0.8, 0.86)));
  }
  morphFar() { return Math.hypot(...this.goes.by) > 1.5; }
  // a hammer on anything that is no nail: it stays where it is, unless the last blow frees it
  knock() {
    const { S, held, p, u, tm } = this, n = 4, c = this.contact(), s = (u * n) % 1;
    const sw = (v) => { const s = (v * n) % 1, ang = v >= 1 ? 0 : s < 0.32 ? 46 * ease(s / 0.32) : s < 0.42 ? 46 * (1 - (s - 0.32) / 0.1) : 8 * Math.sin((s - 0.42) * 5), piv = held.swing.clone().applyQuaternion(c.q).add(c.p), q = turn(V(1, 0, 0).applyQuaternion(c.q), ang); return pose(c.p.clone().sub(piv).applyQuaternion(q).add(piv), q.multiply(c.q)); };
    this.carry(this.above(1.3), c, sw); this.focus.r = Math.max(this.focus.r, 1.5); if (tm.near > 0.9) { const M = tm.g.localToWorld(tm.mid.clone()), side = M.clone().add(V(-tm.near * 0.45, 0, 0.3)); if (side.distanceTo(this.a.p) > 0.7) this.bare(pose(side, new T.Quaternion()), { type: "claw", r: 0.2, arm: V(0.7, 0.3, 0.9), axis: V(0, 1, 0), p: V() }, 0.3, 0.9, "left"); }
    if (p > 0.42 && p < 0.82 && s > 0.4 && s < 0.72) { const k = lin(s, 0.4, 0.72), m = new T.Mesh(new T.TorusGeometry(0.1 + 0.28 * k, 0.012, 8, 40), new T.MeshBasicMaterial({ color: BLUE, transparent: true, opacity: 0.9 * (1 - k), toneMapped: false })); m.position.copy(this.a.p).addScaledVector(this.a.axis, 0.03); m.quaternion.copy(toAxis(this.a.axis)).multiply(euler(90, 0, 0)); S.fx.add(m); }
  }
  // a can or a bottle held a hand's width away, with its mist on the target
  spray() {
    const { S, held, p, u, a, part } = this, wide = part ? clamp(part.size * 0.5, 0.06, 0.4) : clamp((this.tm.near || this.tm.r) * 0.35, 0.1, 0.6), from = a.axis.clone().add(V(0.95, 0.35, 0.35)).normalize().multiplyScalar(1.05);
    const at = (v) => { const t = a.p.clone().add(V(wide * Math.sin(v * 9), 0, 0)), n = t.clone().add(from), q = new T.Quaternion().setFromUnitVectors(held.nozzle.dir, from.clone().negate().normalize()); return pose(n.sub(held.nozzle.p.clone().applyQuaternion(q)), q); };
    this.focus.c.add(from.clone().multiplyScalar(0.45)); this.focus.r = Math.max(this.focus.r, 1.7); const c = at(0); this.carry(pose(c.p.clone().add(V(0.7, 0.7, 0.4)), new T.Quaternion()), c, at); this.others(this.u);
    if (p < 0.43 || p > 0.81) return; const n = held.g.localToWorld(held.nozzle.p.clone()), t = a.p.clone().add(V(wide * Math.sin(u * 9), 0, 0)), r = rng(11);
    for (let k = 0; k < 34; k++) { const v = (p * 14 + r()) % 1, s = new T.Sprite(new T.SpriteMaterial({ map: puff(), color: "#eef6fa", transparent: true, opacity: 0.55 * (1 - 0.55 * v), depthWrite: false })), w = 0.2 * v; s.position.lerpVectors(n, t, v).add(V((r() - 0.5) * w, (r() - 0.5) * w, (r() - 0.5) * w)); s.scale.setScalar(0.07 + 0.3 * v); S.fx.add(s); }
  }
  hit() {
    if (this.tm.o.shape !== "nail") return this.knock();
    const { S, held, tm, p, u, a, st } = this, n = 4, s = (u * n) % 1, dep = Math.min(1, (Math.floor(u * n) + (s > 0.42 ? 1 : 0)) / n), nail = tm, from = S.placed(nail.id, this.B.place[nail.id]), to = S.placed(nail.id, this.A.place[nail.id]); if (p >= 0.42) S.set(nail.id, mixPose(from, to, u >= 1 ? 1 : dep)); this.a = S.anchor(nail.id, "main"); const c = this.contact();
    const sw = (v) => { const s = (v * n) % 1, ang = v >= 1 ? 0 : s < 0.32 ? 46 * ease(s / 0.32) : s < 0.42 ? 46 * (1 - (s - 0.32) / 0.1) : 8 * Math.sin((s - 0.42) * 5), piv = held.swing.clone().applyQuaternion(c.q).add(c.p), q = turn(V(1, 0, 0), ang); return pose(c.p.clone().sub(piv).applyQuaternion(q).add(piv), q.multiply(c.q)); };
    this.carry(this.above(1.3), c, sw); if (u < 0.3) this.bare(pose(nail.g.localToWorld(V(0, 0.2, 0)), new T.Quaternion()), { type: "pinch", r: 0.02, arm: V(0.45, -0.75, 0.5), axis: V(0, 0.2, 1), p: V() }, 0.3, 0.5, "left");
  }
  crack() {
    const { S, held, a, p, u, tm } = this; if (!held?.halves) return this.place(); const y = this.surface(), side = { type: "claw", r: 0.17, arm: V(1, 0.25, 0.3), axis: V(0, 0.25, 1) }; held.grip = { ...side, p: V(0.1, 0.36, 0) }; const c = pose(V(a.p.x, y + 1.05, a.p.z), new T.Quaternion()), rim = pose(tm.g.localToWorld(V(0, tm.h, 0)).add(V(tm.r + 0.1, -0.05, 0.1)), euler(0, 0, 0)), split = seg(u, 0.42, 0.6);
    const at = (v) => (v < 0.3 ? pose(rim.p.clone().add(V(0.05, 0.3 * Math.abs(Math.cos(v * 21)), 0)), rim.q) : mixPose(rim, c, seg(v, 0.3, 0.42), 0.3)), hide = p > 0.93; this.carry(pose(rim.p.clone().add(V(0, 1, 0)), rim.q), at(0), at, pose(c.p.clone().add(V(0.4, 0.6, 1.2)), c.q)); held.halves.forEach((h, k) => { const s = k ? 1 : -1; h.position.set(s * 0.2 * split, 0.06 * split, 0); h.rotation.z = -s * D(62) * split; });
    if (split > 0.05 && u < 0.97) this.bare(pose(held.g.localToWorld(V(-0.1 - 0.2 * split, 0.36 + 0.06 * split, 0)), new T.Quaternion()), { ...side, p: V() }, 0.58, 0.9, "left"); this.markK = seg(u, 0.72, 0.95);
    const d = lin(u, 0.55, 0.78); if (d > 0 && d < 1) { const P = V(a.p.x, lerp(c.p.y + 0.2, y + 0.1, d * d), a.p.z); S.fx.add(mesh(new T.SphereGeometry(0.19, 28, 20), new T.MeshPhysicalMaterial({ color: "#f3a11a", roughness: 0.15, clearcoat: 1 }), P.toArray())); const w = mesh(new T.SphereGeometry(0.27, 28, 20), mat.liquid("#f7f6ea", 0.42), P.toArray()); w.scale.set(0.95, 1.5, 0.95); S.fx.add(w); } held.g.visible = !hide;
  }
  // the held tool goes through poses at given moments; hands and riders go along
  keyed(keys, lift = 0.35) {
    const { p, held, S } = this; let i = 0; while (i < keys.length - 2 && p > keys[i + 1][0]) i++;
    const [p0, a] = keys[i], [p1, b, up] = keys[i + 1], ps = mixPose(a, b, seg(p, p0, p1), up ?? 0); S.set(held.id, ps); held.g.visible = true;
    const d = Math.max(1 - seg(p, 0, 0.12), seg(p, 0.95, 1)); if (d < 0.98) this.hand("right", held.grip, pose(ps.p.clone().add(V(0.6, 0.9, 2.8).multiplyScalar(d)), ps.q), seg(p, 0.06, 0.12)); return ps;
  }
  // a ladle or fish slice takes a thing (or some of a vessel's liquid) to the target
  scoop() {
    const { S, st, held, p, tm, a } = this, item = S.m[st.uses[1]]; if (!held || !item || !tm || item === tm || item === held) return this.place();
    const pool = (this.B.marks[item.id] || []).find((q) => q.type === "pool"), wet = !!pool && !this.stays2(item.id), cq = a.axis.y > 0.9 ? this.contact().q : new T.Quaternion(), from = wet ? item.g.localToWorld(V(-0.1, (item.level || 0.4) - 0.28, 0.1)) : item.g.position.clone().add(V(0, item.o.shape === "egg" ? -0.24 : -0.02, 0)); if (!wet && item.o.shape === "egg") from.x += 0.28;
    const end = wet ? null : S.placed(item.id, this.A.place[item.id]), to = wet ? V(a.p.x, this.surface() + 0.5, a.p.z) : end.p.clone().add(V(item.o.shape === "egg" ? 0.28 : 0, item.o.shape === "egg" ? -0.2 : 0.0, 0)), at = (v, q = cq) => pose(v.clone().sub(held.tip.clone().applyQuaternion(q)), q);
    const hi = Math.max(item.g.position.y + item.h, tm.g.position.y + tm.h, 0.6) + 1.0, up = (v) => at(V(v.x, Math.max(hi, v.y + 0.5), v.z)), home = pose(this.start.p, this.start.q), slip = held.long && !held.mouth ? V(0.55, 0, 0.7) : V(), tilt = turn(V(0, 0, 1), 74).multiply(cq), pourAt = wet && held.mouth ? pose(to.clone().add(V(0.35, 0.25, 0)).sub(held.mouth.clone().applyQuaternion(tilt)), tilt) : null;
    const drop = at(to), keys = [[0, home], [0.12, home], [0.24, up(from.clone().add(slip)), 0.4], [0.31, at(from.clone().add(slip))], [0.36, at(from)], [0.46, up(from)], [0.58, up(to)], [0.66, drop], ...(pourAt ? [[0.72, pourAt], [0.8, pourAt]] : [[0.72, at(to.clone().add(slip))]]), [0.86, up(to.clone().add(slip))], [0.96, home, 0.4]];
    this.keyed(keys); const take = p > 0.36, gone = p > (wet ? 0.68 : 0.665);
    if (!wet && take) { const s = pose(item.g.position, item.g.quaternion), k = seg(p, 0.6, 0.665), c = held.g.localToWorld(held.tip.clone()).sub(from).add(s.p); if (gone) S.set(item.id, end); else S.set(item.id, mixPose(pose(c, s.q), pose(c.clone().lerp(end.p, k), end.q), k)); }
    if (held.load2) { const c = pool?.color; if (c) held.load2.color.set(c); const l = held.parts.load.o; l.visible = wet && take && p < 0.8; }
    const g = seg(p, 0.68, 0.84); if (wet && p > 0.67 && p < 0.81 && held.mouth) { const m = held.g.localToWorld(held.mouth.clone()); S.stream(m, V(m.x - 0.05, this.surface(), m.z), pool.color, 0.07, p); }
    for (const [id, w] of Object.entries(this.A.place)) if (this.B.place[id] === "hidden" && w !== "hidden") { const n = S.m[id]; S.set(id, S.placed(id, w)); n.g.visible = g > 0.02; n.g.scale.set(lerp(0.25, 1, g), lerp(0.5, 1, g), lerp(0.25, 1, g)); }
    this.markK = wet ? seg(p, 0.36, 0.44) : g; this.others(g); const f = wet ? item.g.position.clone().add(V(0, item.h * 0.6, 0)) : from.clone(); if (p < 0.56) { const k = 1 - seg(p, 0.44, 0.56); this.focus.c.lerp(f, k); } this.focus.r = Math.max(this.focus.r, wet || item.o.shape === "egg" ? 1.9 : this.focus.r) + 1.1 * seg(p, 0.4, 0.5) * (1 - seg(p, 0.56, 0.66));
    this.hide = p < 0.5 ? st.uses[1] : null; this.arrow("line", (p < 0.5 ? from : to).clone().add(V(0, 1.1, 0)), p < 0.5 ? UP : V(0, -1, 0), 0.9, 1, p < 0.5 ? seg(p, 0.3, 0.36) * (1 - seg(p, 0.42, 0.46)) : seg(p, 0.56, 0.6) * (1 - seg(p, 0.64, 0.7)));
  }
  stays2(id) { return this.A.place[id] !== this.B.place[id]; }
  // turned over in the air with a fish slice
  flip() {
    const { S, st, held, p, u, tm } = this; if (!tm) return this.place(); const own = this.change.find((c) => c.id === tm.id), o = own ? own.m.parts[own.n].o : null, k = seg(u, 0.32, 0.72), y = 0.95 * Math.sin(Math.PI * k);
    if (held) { const c = this.contact(V(0, -tm.h, 0)), out = pose(c.p.clone().add(V(0.6, 0.04, 0.75)), c.q), lift = (v) => { const g = seg(v, 0, 0.18), t = 0.55 * seg(v, 0.18, 0.4) * (1 - seg(v, 0.55, 0.85)); const m = mixPose(out, c, g); return pose(m.p.clone().add(V(0.15 * t, t, 0.1 * t)), turn(V(0, 0, 1), 38 * t).multiply(m.q)); }; this.carry(this.above(1.1), out, (v) => lift(v)); }
    if (own) { const a = S.partPose(tm, own.n, own.from); o.position.copy(a.p).add(V(-0.12 * Math.sin(Math.PI * k), y, 0)); o.quaternion.copy(turn(V(0, 0, 1), 180 * k)).multiply(a.q); o.updateMatrixWorld(true); }
    else if ((this.B.marks[tm.id] || []).some((q) => q.type === "whole")) { const r = turn(V(0, 0, 1), 180 * k), c = V(0, tm.whole || 0.2, 0); tm.top.quaternion.copy(r); tm.top.position.copy(c).sub(c.clone().applyQuaternion(r)).add(V(0, y, 0)); tm.top.updateMatrixWorld(true); }
    else if (tm !== held && !tm.big) { tm.g.position.y += y; tm.g.quaternion.premultiply(turn(V(0, 0, 1), 360 * k)); tm.g.updateMatrixWorld(true); }
    const n = this.a.p.clone().add(V(-0.95, 0.9, 0)); this.arrow("ring", n.add(V(0.95, -0.1, 0)), V(0, 0, 1), 0.95, 1, seg(p, 0.36, 0.44) * (1 - seg(p, 0.72, 0.8)));
  }
  // a needle goes down through one hole and comes up through the other, or winds the thread round (direction)
  stitch() {
    const { S, st, held, p, u, a } = this; if (!held) return this.check(); const w = 0.045, n = 3, wind = !!st.direction, s = (u * n) % 1, side = Math.floor(u * n) % 2 ? 1 : -1, tip = V(0, 1, 0), P = a.p.clone(), first = this.change.find((c) => /^pair/.test(c.n)), z = first?.n === "pair2" ? w : -w;
    const pt = (v) => { if (wind) { const an = v * Math.PI * 6, R = 0.34; return pose(P.clone().add(V(R * Math.cos(an), 0.06, R * Math.sin(an))), turn(V(-Math.sin(an), 0, Math.cos(an)), -52)); }
      const s = (v * n) % 1, x = Math.floor(v * n) % 2 ? w : -w, d = s < 0.5 ? lerp(0.5, -0.2, ease(s / 0.42)) : lerp(-0.15, 0.95, ease((s - 0.55) / 0.35)); return s < 0.5 ? pose(P.clone().add(V(x, d, z)), turn(V(1, 0, 0.3), 6)) : pose(P.clone().add(V(-x, d, z)), turn(V(0, 0, 1), 180)); };
    const up = !wind && s >= 0.5 && p > 0.42 && p < 0.82, g0 = held.grip; if (up) held.grip = { ...g0, p: V(0, 0.12, 0) }; this.carry(pose(P.clone().add(V(0, 1.1, 0.1)), new T.Quaternion()), pt(0), pt); held.grip = g0;
    for (const c of this.change) this.slide(c, /thread|tail/.test(c.n) ? (p > 0.42 ? 1 : 0) : lin(u, 0.35, 0.8), 0); this.needle = held; if (wind) this.arrow("ring", P.clone().add(V(0, 0.02, 0)), UP, 0.55, st.direction === "clockwise" ? -1 : 1, seg(p, 0.3, 0.4) * (1 - seg(p, 0.8, 0.86)));
    else this.arrow("line", P.clone().add(V(-0.42, up ? 0.15 : 0.62, 0)), up ? UP : V(0, -1, 0), 0.5, 1, seg(p, 0.36, 0.42) * (1 - seg(p, 0.8, 0.86)));
  }
  // a blade drawn along the place that is cut
  slit() {
    if (this.held.o.shape === "knife") return this.saw();
    const { a, u, tm, part } = this, L = clamp((part ? part.size : tm.near) * 0.5, 0.12, 0.6), s1 = Math.abs(a.axis.x) > 0.8 ? V(0, 0, 1) : V(1, 0, 0), at = (v) => { const c = this.contact(); return pose(c.p.clone().addScaledVector(s1, L * Math.cos(v * Math.PI * 4)).addScaledVector(a.axis, 0.04 * (v > 0.98 ? 1 : 0)), c.q); };
    this.carry(this.above(1), at(0), at); this.others(u);
  }
  // a kitchen knife: edge down on top of the thing, to and fro and a little deeper each time; on a whetstone it lies nearly flat
  saw(flat = false) {
    const { a, u, tm, held } = this, top = V(a.p.x, tm.g.position.y + tm.h, tm.g.position.z), was = a.axis; a.axis = V(0, 1, 0); a.p = top;
    const c = this.contact(), q = flat ? c.q.clone().multiply(euler(-70, 0, 0)) : c.q, along = V(1, 0, 0).applyQuaternion(c.q), over = V(1, 0, 0), deep = Math.min(0.5, tm.h * 0.45);
    const at = (v) => pose(top.clone().sub(held.tip.clone().applyQuaternion(q)).addScaledVector(along, (flat ? 0.45 : 0.3) * Math.sin(v * Math.PI * (flat ? 6 : 8))).addScaledVector(over, flat ? Math.min(0.7, tm.r * 0.5) * Math.sin(v * Math.PI * 6 + 1) : 0).add(V(0, flat ? 0.02 : -deep * ease(clamp(v * 1.15, 0, 1)), 0)), q);
    this.carry(pose(at(0).p.clone().add(V(0, 0.9, 0)), q), at(0), at); this.others(lin(u, 0.6, 1)); a.axis = was;
  }
  // scissors: two snips
  snip() {
    const { held, u, p, a } = this, c = this.contact(V(0.4, 0.03, 0.3)), op = p < 0.42 ? 20 * seg(p, 0.3, 0.4) : u < 1 ? 20 * Math.abs(Math.cos(u * Math.PI * 2)) : 0; held.blades.forEach((b, k) => { b.rotation.y = D(k ? -op : op); }); this.carry(this.above(1), c, () => c); this.others(u > 0.3 ? 1 : 0);
  }
  // a wheel's nuts, one after the other in a star: loosened, taken off, or tightened
  nuts(dir) {
    const { S, st, held, tm, p, u, own } = this, order = [0, 2, 4, 1, 3], name = this.a.part, N = 5, j = Math.min(N - 1, Math.floor(u * N)), s = u >= 1 ? 1 : (u * N) % 1, o = tm.parts[name].o, off = own?.to === "off", on = own?.from === "off";
    if (own && on) { const f = seg(p, 0.06, 0.3); this.slide(own, f, 1.5); } else if (own && !off) this.slide(own, u, 0);
    const spot = (k) => o.localToWorld(tm.nutAt(order[k])), ax = this.riseAxis, at = (v) => { const k = Math.min(N - 1, Math.floor(v * N)), s = v >= 1 ? 1 : (v * N) % 1, n = k < N - 1 ? spot(k + 1) : spot(k), here = spot(k).lerp(n, seg(s, 0.72, 1)), out = 0.55 * Math.sin(Math.PI * lin(s, 0.66, 1)); this.a.p = here.addScaledVector(ax, out); const q = turn(ax, dir * (lerp(-30, 46, seg(s, 0, 0.62)) * (1 - seg(s, 0.7, 1)) - 30 * seg(s, 0.7, 1))).multiply(this.contact().q); return pose(this.a.p.clone().sub(held.tip.clone().applyQuaternion(q)), q); };
    if (held) { const a0 = this.a.p.clone(); const c0 = at(0), over = pose(c0.p.clone().addScaledVector(ax, 1.4), c0.q); this.carry(over, c0, at); } else { this.a.p = spot(j); this.bare(pose(this.a.p.clone(), new T.Quaternion()), { type: "pinch", r: 0.11, arm: V(0.55, 0.3, 1), axis: V(-1, 0.1, 0.1), p: V() }, 0.34, 0.88, "right", dir * lerp(-40, 40, s)); }
    if (off) this.slide(own, seg(p, 0.86, 0.97), 1.2); this.focus.c = o.parent.localToWorld(S.partPose(tm, name, own && on ? own.to : this.B.parts[tm.id][name]).p.clone()); if (off && p > 0.86) this.a.p = spot(j);
    for (let k = 0; k < N; k++) { const d = p < 0.42 ? 0 : k < j || u >= 1 ? 1 : 0; if (d && p < 0.86) { const m = new T.Mesh(new T.TorusGeometry(0.17, 0.028, 8, 32), new T.MeshBasicMaterial({ color: BLUE, toneMapped: false })); m.position.copy(spot(k)).addScaledVector(ax, 0.06); m.quaternion.copy(toAxis(ax)).multiply(euler(90, 0, 0)); S.fx.add(m); } }
    this.arrow("ring", spot(j).addScaledVector(ax, 0.3), ax, 0.5, dir, seg(p, 0.34, 0.42) * (1 - seg(p, 0.8, 0.86)));
  }
  heat() { const m = this.tm; if (!m) return; this.bare(pose(m.g.localToWorld(V(1.9, 0.1, 1.45)), new T.Quaternion()), { type: "point", r: 0.02, arm: V(0.5, 0.6, 0.9), axis: V(-1, 0, 0.1), p: V() }, 0.3, 0.6); const on = Object.values(this.S.m).find((x) => (this.B.place[x.id] || "").startsWith(m.id + ".")); if (on) { this.steam = { id: on.id, k: seg(this.p, 0.5, 0.9) * 0.7 }; } this.wait(false); }
  wait(clock = true) { const m = this.tm; if (m && this.B.hot) this.steam = { id: m.id, k: 1, boil: (this.B.marks[m.id] || []).some((q) => q.type === "pool" && !q.oil) }; if (clock || this.st.wait_s) this.timer = { k: seg(this.p, 0.12, 0.92), s: this.st.wait_s }; this.markK = seg(this.p, 0.2, 0.85); this.others(seg(this.p, 0.3, 0.8)); }
  check() {
    const { S, st, held, a, p, u, tm } = this; this.tick = seg(p, 0.78, 0.86); if (!a) return; this.others(seg(p, 0.3, 0.75));
    if (held) { const c = this.contact(); if (/water/i.test(tm.o.name)) c.p.y -= 0.06; const w = (v) => pose(c.p.clone().add(V(0.12 * Math.sin(v * 9), 0.05 * Math.sin(v * 13), 0)), turn(V(0, 0, 1), 5 * Math.sin(v * 9)).multiply(c.q)); this.carry(this.above(1.3), c, w); if (st.bubbles && p > 0.42 && p < 0.86) { const q = held.g.localToWorld(held.anchors.main.p.clone()); for (let k = 0; k < 9; k++) { const v = (p * 5 + k / 9) % 1; S.fx.add(mesh(new T.SphereGeometry(0.03 + 0.035 * v, 14, 10), mat.liquid("#ffffff", 0.6), [q.x + 0.09 * Math.sin(k * 3 + v * 4), q.y + v * 0.5, q.z + 0.09 * Math.cos(k * 2)], [0, 0, 0], false)); } } return; }
    if (tm.wallHung) { tm.g.quaternion.premultiply(turn(V(0, 0, 1), -6 * (1 - seg(u, 0.15, 0.7)))); tm.g.updateMatrixWorld(true); const n = S.anchor(st.target, st.at || "main"); this.bare(pose(n.p, new T.Quaternion()), this.gripAt(), 0.36, 0.86); return; }
    const g = this.gripAt(), sw = pose(a.p.clone().addScaledVector(a.axis, 0.1).add(V(0.14 * Math.sin(u * 9), 0, 0.05)), new T.Quaternion()); if (!st.nohand) this.bare(sw, { type: "point", r: 0.02, arm: V(0.6, 0.55, 0.75), axis: V(-1, 0, 0.1), p: V() }, 0.34, 0.8);
  }
  open() { this.own ? this.remove() : this.remove(); }
}
