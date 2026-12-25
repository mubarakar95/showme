// One thing on its own, on nothing but the page's colour: it can be turned round, and taken apart into its named parts.
import * as T from "../vendor/three.bundle.js";
import { build, V } from "./models.js";
import { render, setup } from "./stage.js";

const ease = (x) => { x = T.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };

export class Show {
  static async create(paper) { const { e } = await setup(); return new Show(e, paper); }

  constructor(e, paper) {
    const s = (this.scene = new T.Scene()); s.environment = e; s.environmentIntensity = 0.78;
    this.camera = new T.PerspectiveCamera(26, 1.6, 0.1, 200); this.labels = []; this.parts = [];
    const sun = (this.sun = new T.DirectionalLight("#fff3e4", 2.3)); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = 0.025; sun.shadow.bias = -0.0004; sun.shadow.radius = 5; s.add(sun, sun.target);
    this.floor = new T.Mesh(new T.PlaneGeometry(200, 200), new T.ShadowMaterial({ opacity: 0.34 })); this.floor.rotation.x = -Math.PI / 2; this.floor.receiveShadow = true; s.add(this.floor);
    this.paper(paper);
  }
  paper(p) { this.floor.material.color.set(p.shadow); }

  /** ``build``: its pieces, as server/showme/things.py makes them. */
  set(name, pieces) {
    this.clear(); const m = build({ id: "x", name, shape: "custom", color: "", build: pieces, made: true }), g = (this.g = m.g); this.scene.add(g); g.updateMatrixWorld(true);
    const all = new T.Box3(), of = {}; let whole = null;
    g.traverse((o) => { if (!o.isMesh || !o.visible || !o.userData.of) return; const b = new T.Box3().setFromObject(o); all.union(b); const k = (of[o.userData.of] ??= { name: o.userData.of.replaceAll("_", " "), box: new T.Box3(), list: [] }); k.box.union(b); k.list.push({ o, at: o.position.clone() }); });
    const c = (this.c = all.getCenter(V())), size = all.getSize(V()); this.r = Math.max(0.3, size.length() / 2); this.h = size.y; this.low = all.min.y;
    // every part goes away from the middle, the further out it already is; one that sits in the middle comes out towards the viewer
    const parts = (this.parts = Object.values(of)); for (const p of parts) { p.c = p.box.getCenter(V()); p.big = p.box.getSize(V()).length(); if (!whole || p.big > whole.big) whole = p; }
    parts.sort((a, b) => a.c.distanceTo(c) - b.c.distanceTo(c));
    parts.forEach((p, i) => {
      const d = p.c.clone().sub(whole.c), far = d.length(); p.stays = p === whole;
      if (far < this.r * 0.14) { const a = i * 2.4; d.set(Math.cos(a) * 0.5, 0.45, 0.75 + 0.25 * Math.sin(a)); }
      p.go = p.stays ? V() : d.normalize().multiplyScalar(this.r * (0.34 + 0.55 * Math.min(1, far / this.r) + 0.08 * (i % 3)));
    });
    this.wide = Math.max(this.r, ...parts.map((p) => p.c.clone().add(p.go).distanceTo(c) + p.big * 0.3)); this.flat = size.y < Math.max(size.x, size.z) * 0.3;
  }
  clear() { if (!this.g) return; this.scene.remove(this.g); this.g.traverse((o) => o.isMesh && o.geometry.dispose()); this.g = null; }

  /** Turned by ``yaw`` and ``tilt`` degrees, ``apart`` 0..1, in a picture of w by h with its middle moved by x, y (-1..1). */
  draw(w, h, dpr, { yaw = 25, tilt = 16, apart = 0, zoom = 1, x = 0, y = 0, lift = 0 } = {}) {
    if (!this.g) return null;
    const k = ease(apart); this.parts.forEach((p, i) => { const u = ease((apart * 1.35 - (0.35 * i) / Math.max(1, this.parts.length)) / 1); for (const q of p.list) q.o.position.copy(q.at).addScaledVector(p.go, u); p.u = u; });
    const up = this.r * 0.3 * k + lift, asp = w / h, R = T.MathUtils.lerp(this.r, this.wide, k), cam = this.camera, c = this.c.clone().setY(this.c.y + up * 0.8), D = T.MathUtils.degToRad;
    this.g.position.y = -this.low + up; c.y -= this.low;
    const d = ((R / zoom) * Math.max(1, 1.05 / asp) * 1.12) / Math.sin(D(cam.fov / 2)), a = D(yaw), e = D(tilt); cam.position.set(c.x + d * Math.sin(a) * Math.cos(e), Math.max(0.05, c.y + d * Math.sin(e)), c.z + d * Math.cos(a) * Math.cos(e)); cam.lookAt(c);
    cam.aspect = asp; cam.near = d * 0.05; cam.far = d * 8; cam.updateProjectionMatrix(); const m = cam.projectionMatrix; m.elements[8] -= x; m.elements[9] -= y; cam.projectionMatrixInverse.copy(m).invert(); cam.updateMatrixWorld();
    const s = this.sun, q = R * 2; s.target.position.copy(c); s.position.copy(c).add(V(-5, 10, 6).multiplyScalar(R / 3)); Object.assign(s.shadow.camera, { left: -q, right: q, bottom: -q, top: q, near: 0.1, far: R * 14 }); s.shadow.camera.updateProjectionMatrix(); s.target.updateMatrixWorld();
    this.labels = this.parts.map((p) => { const v = p.c.clone().addScaledVector(p.go, p.u).add(this.g.position).project(cam); return { name: p.name, x: ((v.x + 1) / 2) * w, y: ((1 - v.y) / 2) * h, big: p.big }; });
    return render(this.scene, cam, w, h, dpr);
  }
}
