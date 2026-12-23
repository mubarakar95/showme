// The hands that act the steps out. The mesh is the WebXR generic hand (MIT, web/vendor); its 25 joints come flat,
// so they are chained here and curled into a few grips. A grip is described in the held thing's own frame:
//   p     the point the hand closes round
//   axis  direction through the fist, little finger to thumb
//   arm   direction from the fist back to the forearm
//   type  power (fist round a handle), pinch (fingertips), flat (palm on a cloth), press (heel of the hand), point
import * as T from "../vendor/three.bundle.js";

const FINGERS = ["index-finger", "middle-finger", "ring-finger", "pinky-finger"];
const UNIT = 10;                                   // the scene counts in units of 10 cm, the mesh in metres
const V = (x, y, z) => new T.Vector3(x, y, z);

// angles in degrees: fingers [knuckle, middle, tip], optionally one per finger; thumb [swing in front of the palm,
// lift towards the fingers, middle joint, tip]
export const POSES = {
  rest: { f: [[18, 22, 12], [22, 26, 14], [26, 30, 16], [30, 32, 18]], th: [10, 5, 8, 10] },
  power: { f: [[64, 88, 52], [68, 92, 54], [72, 92, 54], [74, 90, 52]], th: [66, 8, 22, 34] },
  wide: { f: [[38, 48, 28], [40, 50, 30], [42, 50, 30], [44, 50, 30]], th: [52, -10, 10, 18] },
  pinch: { f: [[52, 42, 18], [60, 52, 26], [66, 62, 32], [70, 66, 36]], th: [46, 14, 10, 16] },
  flat: { f: [[8, 10, 6], [8, 10, 6], [10, 10, 6], [12, 12, 8]], th: [4, 0, 6, 6] },
  claw: { f: [[36, 52, 34], [38, 54, 34], [40, 54, 34], [42, 52, 32]], th: [40, 4, 16, 20] },
  point: { f: [[6, 6, 4], [70, 82, 42], [74, 82, 42], [76, 80, 40]], th: [44, 14, 26, 36] },
};

let loaded = null;
export function loadHands(base = new URL("../vendor/", import.meta.url).href) {
  const l = new T.GLTFLoader();
  loaded = loaded || Promise.all([l.loadAsync(base + "hand-right.glb"), l.loadAsync(base + "hand-left.glb")]);
  return loaded;
}

function skin() {
  return new T.MeshPhysicalMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.52, metalness: 0, clearcoat: 0.06,
    clearcoatRoughness: 0.5, sheen: 0.5, sheenRoughness: 0.45, sheenColor: new T.Color("#c7694a") });
}

// nails, redder knuckles and fingertips, a lighter palm: painted per vertex from where each vertex sits on its bone
function paint(geo, joints, axes) {
  const base = new T.Color("#b97f5f"), palm = new T.Color("#d9a487"), red = new T.Color("#b0644a"), nail = new T.Color("#e9c0ae");
  const pos = geo.attributes.position, nor = geo.attributes.normal, col = new Float32Array(pos.count * 3);
  const p = V(), n = V(), c = new T.Color();
  const tips = Object.entries(joints).filter(([k]) => k.endsWith("-tip")).map(([k, b]) => {
    const d = joints[k.replace("-tip", "-phalanx-distal")];
    return { tip: b.getWorldPosition(V()), dir: b.getWorldPosition(V()).sub(d.getWorldPosition(V())).normalize(), thumb: k.startsWith("thumb") };
  });
  const knuckles = Object.entries(joints).filter(([k]) => /phalanx-(proximal|intermediate)$/.test(k)).map(([, b]) => b.getWorldPosition(V()));
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i); n.fromBufferAttribute(nor, i);
    const inward = n.dot(axes.n);
    c.copy(base).lerp(palm, T.MathUtils.smoothstep(inward, -0.1, 0.7));
    const kn = Math.min(...knuckles.map((k) => k.distanceTo(p)));
    if (inward < 0.2) c.lerp(red, 0.35 * T.MathUtils.smoothstep(0.016 - kn, 0, 0.012));
    for (const t of tips) {
      const d = p.distanceTo(t.tip);
      if (d < 0.024) c.lerp(red, 0.22 * (1 - d / 0.024));
    }
    c.toArray(col, i * 3);
  }
  geo.setAttribute("color", new T.BufferAttribute(col, 3));
  return { tips, nail };
}

export class Hand {
  constructor(gltf, side) {
    this.side = side; this.root = new T.Group(); this.joints = {};
    const scene = T.cloneSkinned(gltf.scene); scene.updateMatrixWorld(true);
    scene.traverse((o) => { if (o.isBone || /wrist|metacarpal|phalanx|tip/.test(o.name)) this.joints[o.name] = o; if (o.isSkinnedMesh) this.mesh = o; });
    const J = this.joints, at = (n) => J[n].getWorldPosition(V());
    const f = at("middle-finger-phalanx-proximal").sub(at("wrist")).normalize();
    const t = at("index-finger-phalanx-proximal").sub(at("pinky-finger-phalanx-proximal"));
    t.addScaledVector(f, -t.dot(f)).normalize();
    const n = side === "right" ? t.clone().cross(f) : f.clone().cross(t);     // out of the palm
    this.axes = { f, t, n }; this.curlAxis = f.clone().cross(n);
    // chain the joints: wrist > metacarpal > proximal > intermediate > distal > tip
    for (const g of [...FINGERS, "thumb"]) {
      const seq = [g + "-metacarpal", g + "-phalanx-proximal", g + "-phalanx-intermediate", g + "-phalanx-distal", g + "-tip"].filter((k) => J[k]);
      let parent = J.wrist;
      for (const k of seq) { parent.attach(J[k]); parent = J[k]; }
    }
    scene.updateMatrixWorld(true);
    this.bind = {};
    for (const [k, b] of Object.entries(J)) {
      const q = b.getWorldQuaternion(new T.Quaternion()).invert();
      this.bind[k] = { q: b.quaternion.clone(), curl: this.curlAxis.clone().applyQuaternion(q), f: f.clone().applyQuaternion(q), n: n.clone().applyQuaternion(q), t: t.clone().applyQuaternion(q) };
    }
    for (const k of Object.keys(this.bind).filter((k) => k.startsWith("thumb"))) {
      const dir = at("thumb-tip").sub(at("thumb-phalanx-proximal")).normalize(), back = t.clone().addScaledVector(n, -0.75).normalize();
      this.bind[k].flex = dir.cross(back.negate()).normalize().applyQuaternion(J[k].getWorldQuaternion(new T.Quaternion()).invert());
    }
    this.mesh.geometry = this.mesh.geometry.clone();
    paint(this.mesh.geometry, J, this.axes);
    this.mesh.material = skin(); this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
    this.addNails(); this.addSleeve(at("wrist"));          // measured before the hand is scaled up
    this.scale = new T.Group(); this.scale.scale.setScalar(UNIT); this.scale.add(scene); this.root.add(this.scale);
    this.cur = null; this.pose("rest");
  }

  addNails() {
    const mat = new T.MeshPhysicalMaterial({ color: "#e3b5a2", roughness: 0.28, clearcoat: 0.5, clearcoatRoughness: 0.3 });
    for (const g of [...FINGERS, "thumb"]) {
      const tip = this.joints[g + "-tip"], dis = this.joints[g + "-phalanx-distal"];
      const a = dis.getWorldPosition(V()), b = tip.getWorldPosition(V()), dir = b.clone().sub(a).normalize();
      const back = g === "thumb" ? this.axes.t.clone().addScaledVector(this.axes.n, -0.75) : this.axes.n.clone().negate();
      back.addScaledVector(dir, -back.dot(dir)).normalize();
      const ray = new T.Raycaster(b.clone().addScaledVector(dir, -0.001).addScaledVector(back, 0.03), back.clone().negate());
      const hit = ray.intersectObject(this.mesh)[0]; if (!hit) continue;
      const s = new T.SphereGeometry(1, 20, 14);
      const m = new T.Mesh(s, mat), w = g === "thumb" ? 0.0064 : g === "pinky-finger" ? 0.0042 : 0.0052;
      m.scale.set(w, 0.0012, w * 1.25);
      const side = dir.clone().cross(back).normalize();
      m.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(side, back, dir.clone().negate()));
      m.position.copy(hit.point).addScaledVector(back, -0.0002); m.castShadow = false; m.receiveShadow = true;
      this.mesh.parent.add(m); m.updateMatrixWorld(true); dis.attach(m);
    }
  }

  addSleeve(w) {
    const pts = [[0.0, 0], [0.036, 0], [0.039, 0.003], [0.039, 0.028], [0.0365, 0.031], [0.041, 0.05], [0.047, 0.12], [0.054, 0.24], [0.058, 0.42], [0.063, 0.7], [0.066, 1.0], [0.07, 1.7]].map(([r, y]) => new T.Vector2(r * UNIT, y * UNIT));
    const g = new T.LatheGeometry(pts, 48), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {              // folds in the cloth
      const y = p.getY(i), a = Math.atan2(p.getZ(i), p.getX(i)); if (y < 0.33) continue;
      const k = 1 + 0.035 * Math.sin(y * 4.1 + 2 * Math.sin(a)) * Math.sin(a * 2 + y * 1.3) + 0.012 * Math.sin(y * 11 + a * 3);
      p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k);
    }
    g.computeVertexNormals();
    const m = new T.MeshPhysicalMaterial({ color: "#3d5a80", roughness: 0.92, sheen: 0.5, sheenRoughness: 0.6, sheenColor: new T.Color("#8fa9c9") });
    this.sleeve = new T.Mesh(g, m); this.sleeve.castShadow = this.sleeve.receiveShadow = true; this.root.add(this.sleeve);
    const wrist = new T.Mesh(new T.CapsuleGeometry(0.235, 0.4, 8, 24), new T.MeshPhysicalMaterial({ color: "#c08a6b", roughness: 0.55 }));
    wrist.castShadow = wrist.receiveShadow = true; wrist.scale.z = 0.8; this.forearm = wrist; this.root.add(wrist);
    this.wristLocal = w.clone().multiplyScalar(UNIT);
  }

  // Curls the fingers: name of a pose, or a blend {a, b, k}
  pose(a, b = null, k = 0) {
    const A = POSES[a] || POSES.rest, B = b ? POSES[b] || POSES.rest : A, mix = (x, y) => T.MathUtils.degToRad(x + (y - x) * k);
    const q = new T.Quaternion(), set = (j, axis, ang) => this.joints[j].quaternion.copy(this.bind[j].q).multiply(q.setFromAxisAngle(this.bind[j][axis], ang));
    FINGERS.forEach((g, i) => {
      ["proximal", "intermediate", "distal"].forEach((s, j) => set(`${g}-phalanx-${s}`, "curl", mix(A.f[i][j], B.f[i][j])));
    });
    const sgn = this.side === "right" ? 1 : -1, th = [0, 1, 2, 3].map((i) => mix(A.th[i], B.th[i]));
    const m = this.joints["thumb-metacarpal"], bm = this.bind["thumb-metacarpal"];
    m.quaternion.copy(bm.q).multiply(q.setFromAxisAngle(bm.f, -sgn * th[0])).multiply(new T.Quaternion().setFromAxisAngle(bm.n, -sgn * th[1]));
    set("thumb-phalanx-proximal", "flex", th[2]); set("thumb-phalanx-distal", "flex", th[3]);
    this.root.updateMatrixWorld(true);
  }

  // where the held thing sits, in the hand's own frame (metres), for a thing of radius r (metres)
  centre(type, r) {
    this.root.updateWorldMatrix(true, true);
    const J = this.joints, inv = this.scale.matrixWorld.clone().invert(), at = (n) => J[n].getWorldPosition(V()).applyMatrix4(inv);
    if (type === "pinch") return at("thumb-tip").add(at("index-finger-tip")).multiplyScalar(0.5);
    if (type === "point") return at("index-finger-tip");
    const k = at("middle-finger-phalanx-proximal").add(at("ring-finger-phalanx-proximal")).multiplyScalar(0.5);
    if (type === "flat" || type === "press") return k.addScaledVector(this.axes.n, 0.016).addScaledVector(this.axes.f, 0.028);
    return k.addScaledVector(this.axes.n, 0.014 + r).addScaledVector(this.axes.f, type === "wide" || type === "claw" ? 0.012 : -0.008);
  }

  // Puts the hand round a point of the scene. All directions and points are in the scene's frame.
  // skew: how far (degrees) a handle lies slantwise across the palm, as a knife's does.
  hold({ p, axis, arm, type = "power", r = 0.12, skew = 0 }, elbow) {
    const { f, t, n } = this.axes, c = this.centre(type, r / UNIT);
    let F, N, Tt;
    if (type === "flat" || type === "press") {         // axis: the surface's normal, away from it
      N = axis.clone().negate().normalize(); F = arm.clone().negate(); F.addScaledVector(N, -F.dot(N)).normalize();
      Tt = this.side === "right" ? F.clone().cross(N) : N.clone().cross(F);
    } else {
      Tt = axis.clone().normalize(); F = arm.clone().negate(); F.addScaledVector(Tt, -F.dot(Tt)).normalize();
      N = this.side === "right" ? Tt.clone().cross(F) : F.clone().cross(Tt);
    }
    if (skew) { const k = T.MathUtils.degToRad(skew) * (this.side === "right" ? 1 : -1); Tt.applyAxisAngle(N, k); F.applyAxisAngle(N, k); }
    const from = new T.Matrix4().makeBasis(f, t, n), to = new T.Matrix4().makeBasis(F, Tt, N);
    const R = to.multiply(from.invert()), q = new T.Quaternion().setFromRotationMatrix(R);
    this.root.quaternion.copy(q); this.root.position.copy(p).sub(c.clone().multiplyScalar(UNIT).applyQuaternion(q));
    this.root.updateMatrixWorld(true);
    this.aimSleeve(elbow);
  }

  // the forearm runs from the wrist to the elbow, bending at the wrist
  aimSleeve(elbow) {
    const w = this.wristLocal.clone(), back = this.axes.f.clone().negate();
    let d = back.clone();
    if (elbow) {
      const e = this.root.worldToLocal(elbow.clone()).sub(w).normalize(), lim = Math.cos(T.MathUtils.degToRad(48));
      const dot = e.dot(back);
      if (dot < lim) { const side = e.addScaledVector(back, -dot).normalize(); d = back.clone().multiplyScalar(lim).addScaledVector(side, Math.sin(Math.acos(lim))); } else d = e;
    }
    if (elbow) {                                      // never down into the worktop when the elbow is above it
      const o = this.root.getWorldQuaternion(new T.Quaternion()), g = d.clone().applyQuaternion(o), wr = this.root.localToWorld(w.clone());
      if (g.y < 0.04 && elbow.y > wr.y) { g.y = 0.04; d = g.normalize().applyQuaternion(o.invert()); }
    }
    const q = new T.Quaternion().setFromUnitVectors(V(0, 1, 0), d);
    this.sleeve.quaternion.copy(q); this.sleeve.position.copy(w).addScaledVector(d, 0.1);
    this.forearm.quaternion.copy(q); this.forearm.position.copy(w).addScaledVector(d, 0.2);
  }
}
