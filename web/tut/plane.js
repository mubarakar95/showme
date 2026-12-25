// A paper aeroplane that has been folded and now flies. fold 0: flat, as it left the table; 1: wings out.
import * as T from "../vendor/three.bundle.js";
import { V } from "./models.js";

export class Plane {
  constructor(size = 1) {
    this.size = size; this.o = new T.Group();
    const m = new T.MeshPhysicalMaterial({ color: "#fbfaf6", roughness: 0.82, side: T.DoubleSide, flatShading: true }); this.g = new T.BufferGeometry(); this.g.setAttribute("position", new T.BufferAttribute(new Float32Array(4 * 9), 3));
    const mesh = new T.Mesh(this.g, m); mesh.castShadow = mesh.receiveShadow = true; this.o.add(mesh);
    this.lines = new T.LineSegments(new T.BufferGeometry(), new T.LineBasicMaterial({ color: "#2c3440", transparent: true, opacity: 0.3 })); this.lines.geometry.setAttribute("position", new T.BufferAttribute(new Float32Array(3 * 12), 3)); this.o.add(this.lines);
    this.open(1);
  }
  open(k) {
    const L = this.size, h = L * 0.17, W = L * 0.36, a = T.MathUtils.lerp(-1.45, 0.16, k), g = T.MathUtils.lerp(0.004, 0.045, k) * L;
    const nose = [0, 0, L / 2], keel = [0, -h, -L / 2], sp = (s) => [s * g, 0, -L / 2], tip = (s) => [s * (g + W * Math.cos(a)), W * Math.sin(a), -L / 2];
    const p = [nose, keel, sp(1), nose, sp(-1), keel, nose, sp(1), tip(1), nose, tip(-1), sp(-1)].flat(); this.g.attributes.position.array.set(p); this.g.attributes.position.needsUpdate = true; this.g.computeVertexNormals(); this.g.computeBoundingSphere();
    this.lines.geometry.attributes.position.array.set([nose, sp(1), nose, sp(-1), nose, keel, nose, tip(1), nose, tip(-1), sp(1), tip(1)].flat()); this.lines.geometry.attributes.position.needsUpdate = true; this.lines.geometry.computeBoundingSphere();
  }
  /** At ``p``, going to ``q`` and leaning by ``bank``. */
  fly(p, q, up = V(0, 1, 0), bank = 0) {
    this.o.position.copy(p); const z = q.clone().sub(p).normalize(), x = up.clone().cross(z).normalize(), y = z.clone().cross(x); this.o.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(x, y, z)); this.o.rotateZ(bank);
  }
}
export { T, V };
