// The paper plane going round and round over a sheet of paper: the end of the front page, and what the chat shows while an answer is written.
import { render } from "./stage.js";
import { Show } from "./show.js";
import { Plane, V } from "./plane.js";

const at = (u, wide) => V(wide * Math.sin(u * 0.62), 1.75 + 0.7 * Math.sin(u * 0.93 + 1), 1.5 * Math.sin(u * 1.24)), clamp = (x, a, b) => Math.max(a, Math.min(b, x));

export class Round {
  static async create(paper, wide = 3.1) { const r = new Round(); r.wide = wide; r.s = await Show.create(paper); r.plane = new Plane(1.5); r.s.scene.add(r.plane.o); r.t = 2.2; return r; }
  draw(dt, w, h, dpr) {
    const u = (this.t += dt), { camera: c, sun: S, scene } = this.s; this.plane.fly(at(u, this.wide), at(u + 0.05, this.wide), V(0, 1, 0), clamp(1.24 * Math.cos(u * 1.24) * 0.3 - 0.62 * Math.sin(u * 0.62) * 0.8, -0.9, 0.9));
    c.aspect = w / h; c.fov = w / h < 1 ? 42 : 26; c.near = 0.5; c.far = 60; c.position.set(0, 3.2, 12); c.lookAt(0, 1.3, 0); c.updateProjectionMatrix(); c.updateMatrixWorld();
    S.position.set(-4, 11, 5); S.target.position.set(0, 0, 0); S.target.updateMatrixWorld(); Object.assign(S.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 0.5, far: 30 }); S.shadow.camera.updateProjectionMatrix();
    return render(scene, c, w, h, dpr);
  }
}
