// More things for the tutorials: pancakes and pasta, sewing, a toilet cistern, a door hinge, a car's front corner, a
// remote control. Same conventions as models.js, which hands over its building blocks. Extra fields used here:
//   floor     the thing stands on a floor ("bathroom", "wood", "road"), not on a worktop
//   side      where tools lie beside it, from its own origin
//   follow()  called for every moment drawn, to set what depends on a part's position (a jack's arms, a water level)
import * as T from "../vendor/three.bundle.js";

export function more({ M, V, D, UP, euler, rng, canvasTex, tex, mat, phys, mesh, lathe, cyl, box, tube, group, shapeGeo, hexMesh, label, part, at, OVER, ROUND, PINCH, FLAT, HANDLE, UPRIGHT }) {
  const ASIDE = { arm: V(1, 0.5, 0.3), axis: V(-0.3, 0, 1) };          // the hand comes in from the right
  const yesNo = (p = [0, 0, 0], r = [0, 0, 0]) => ({ yes: at(...p, r), no: at(...p, r, { hide: true }) });
  const torus = (R, r, m, p, rot, arc = Math.PI * 2) => mesh(new T.TorusGeometry(R, r, 12, 48, arc), m, p, rot);
  const zc = (r, h, m, p, s = 32) => mesh(new T.CylinderGeometry(r, r, h, s), m, p, [90, 0, 0]);          // a cylinder that faces the viewer

  // ---------------- kitchen
  M.ladle = () => {
    const st = mat.steel("#c9cdd1", 0.2); st.side = T.DoubleSide; const load = mat.liquid("#ecd9a6", 0.97);
    const fill = group(mesh(new T.CylinderGeometry(0.4, 0.34, 0.05, 40), load, [0, 0.27, 0], [0, 0, 0], false));
    const G = group(mesh(lathe([[0, 0], [0.16, 0.01], [0.3, 0.07], [0.4, 0.2], [0.43, 0.34], [0.41, 0.34], [0.38, 0.21], [0.28, 0.09], [0, 0.03]], 48), st), mesh(tube([[0.41, 0.3, 0], [0.5, 0.6, 0], [0.55, 1.4, 0], [0.55, 2.7, 0], [0.46, 2.86, 0], [0.36, 2.78, 0]], 0.045, 60, 12), st), mesh(box(0.13, 1.0, 0.09, 0.04), mat.rubber("#232427"), [0.55, 2.15, 0]));
    return { g: G, r: 0.45, h: 2.85, long: 2.8, tool: true, tip: V(0, 0.02, 0), grip: UPRIGHT(V(0.55, 2.15, 0), 0.08), lay: { q: euler(90, 0, 0), y: 0.43 }, mouth: V(-0.42, 0.34, 0), pin: V(0.5, 1.0, 0), load2: load,
      parts: { load: part(fill, yesNo(), "no") }, anchors: { main: { p: V() }, cup: { p: V(0, 0.05, 0) } } };
  };
  M.whisk = () => {
    const st = mat.steel("#d5d8db", 0.16), G = group(mesh(cyl(0.1, 0.12, 1.15, 28), st, [0, 1.35, 0]), torus(0.07, 0.018, st, [0, 2.56, 0], [0, 0, 0]));
    for (let k = 0; k < 6; k++) { const w = mesh(tube([[0.06, 1.4, 0], [0.2, 1.05, 0], [0.33, 0.55, 0], [0.24, 0.14, 0], [0, 0, 0], [-0.24, 0.14, 0], [-0.33, 0.55, 0], [-0.2, 1.05, 0], [-0.06, 1.4, 0]], 0.014, 60, 6), st); w.rotation.y = D(k * 30); G.add(w); }
    return { g: G, r: 0.35, h: 2.6, long: 2.6, tool: true, tip: V(), tilt: 20, grip: { ...UPRIGHT(V(0, 1.95, 0), 0.11) }, lay: { q: euler(90, 0, 0), y: 0.33 }, pin: V(0.1, 1.2, 0), anchors: { main: { p: V() } } };
  };
  // a fish slice: the blade lies flat and the handle rises towards you, so it can slide under things
  M.spatula = () => {
    const m = mat.rubber("#26272a"), bl = shapeGeo((s) => { s.moveTo(-0.36, -0.42); s.lineTo(0.36, -0.42); s.lineTo(0.3, 0.42); s.lineTo(-0.3, 0.42); s.closePath(); for (const x of [-0.16, 0, 0.16]) { const h = new T.Path(); h.moveTo(x - 0.03, -0.26); h.lineTo(x + 0.03, -0.26); h.lineTo(x + 0.03, 0.24); h.lineTo(x - 0.03, 0.24); h.closePath(); s.holes.push(h); } }, 0.02, 0.006);
    bl.rotateX(Math.PI / 2); const st = mat.steel("#c6cacd", 0.24);
    const G = group(mesh(bl, m, [0, 0.03, 0]), mesh(tube([[0, 0.03, 0.4], [0, 0.12, 0.56], [0, 0.5, 0.9], [0, 0.95, 1.35]], 0.04, 30, 10), st)), h = mesh(new T.CapsuleGeometry(0.1, 1.05, 8, 20), m, [0, 1.37, 1.78], [45, 0, 0]); G.add(h);
    return { g: G, r: 0.45, h: 1.8, long: 2.5, tool: true, tip: V(0, 0.03, 0), useYaw: 38, grip: HANDLE(V(0, 1.4, 1.81), V(0, -0.68, -0.73), 0.09), lay: { q: euler(40, 0, 0), y: 0.3 }, pin: V(0, 0.4, 0.8), anchors: { main: { p: V() }, cup: { p: V(0, 0.05, 0) } } };
  };
  M.colander = () => {
    const dots = canvasTex("dots", 256, 128, (x, w, h) => { x.fillStyle = "#fff"; x.fillRect(0, 0, w, h); x.fillStyle = "#000"; for (let i = 0; i < 8; i++) for (let j = 0; j < 4; j++) { x.beginPath(); x.arc(i * 32 + (j % 2 ? 24 : 8), j * 26 + 22, 6.5, 0, 7); x.fill(); } }, 6, 1, false);
    const st = mat.steel("#c8ccd0", 0.22); st.side = T.DoubleSide; const wall = phys({ color: "#c8ccd0", metalness: 1, roughness: 0.24, side: T.DoubleSide, alphaMap: dots, alphaTest: 0.5 });
    const G = group(mesh(lathe([[0.42, 0.16], [0.75, 0.24], [1.0, 0.52], [1.12, 0.92]], 96), wall), mesh(lathe([[0, 0.14], [0.43, 0.16]], 64), wall), mesh(lathe([[0.5, 0], [0.53, 0], [0.5, 0.19], [0.47, 0.19], [0.5, 0]], 64), st), torus(1.14, 0.035, st, [0, 0.93, 0], [90, 0, 0]));
    for (const s of [-1, 1]) G.add(mesh(tube([[s * 1.12, 0.88, -0.28], [s * 1.36, 0.9, -0.24], [s * 1.42, 0.9, 0], [s * 1.36, 0.9, 0.24], [s * 1.12, 0.88, 0.28]], 0.04, 40, 10), st));
    const g = (s) => ({ type: "power", p: V(s * 1.4, 0.9, 0), axis: V(0, 0, -1), local: true, arm: V(s * 0.7, 0.35, 0.8), r: 0.05 });
    return { g: G, big: true, r: 1.3, h: 0.95, area: { y: 0.4, rx: 0.68, rz: 0.68, low: 0.22 }, grip: g(1), grip2: g(-1), mouth: V(-1.12, 0.93, 0), anchors: { main: { p: V(0, 0.3, 0) } } };
  };
  M.pancake = () => {
    const face = (key, base, spots) => canvasTex(key, 256, 256, (x, w, h) => { const r = rng(12); x.fillStyle = base; x.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { x.fillStyle = spots[i % spots.length]; x.globalAlpha = 0.1 + r() * 0.25; x.beginPath(); x.arc(r() * w, r() * h, 1.5 + r() * 9, 0, 7); x.fill(); } x.globalAlpha = 1; });
    const raw = phys({ map: face("batter", "#f0dcaa", ["#d9bd7f", "#fff3d2"]), roughness: 0.4, clearcoat: 0.35 }), gold = phys({ map: face("golden", "#bd7a34", ["#8a4d1b", "#d99a50", "#a9631f"]), roughness: 0.75 }), rim = phys({ color: "#e8c88d", roughness: 0.8 });
    const g = new T.CylinderGeometry(0.8, 0.8, 0.1, 72, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + 0.035 * Math.sin(a * 3 + 1) + 0.02 * Math.sin(a * 5); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); }
    const B = group(mesh(g, [rim, raw, gold])); for (let k = 0; k < 14; k++) B.add(mesh(new T.SphereGeometry(0.02 + 0.012 * (k % 3), 10, 8), mat.matt("#c9a868"), [0.62 * Math.sqrt((k * 0.618) % 1) * Math.cos(k * 2.4), 0.048, 0.62 * Math.sqrt((k * 0.618) % 1) * Math.sin(k * 2.4)], [0, 0, 0], false));
    return { g: group(B), r: 0.8, h: 0.12, tip: V(), grip: { ...OVER(0.06), p: V(0, 0.06, 0.2) }, parts: { side: part(B, { raw: at(0, 0.05, 0), golden: at(0, 0.05, 0, [0, 0, 180]) }, "raw") }, anchors: { main: { p: V(0, 0.1, 0) } } };
  };
  M.packet = (o) => { const m = M.bag({ ...o, color: o.color || "#8a6a3c" }), k = 0.62; m.g = group(m.g); m.g.children[0].scale.setScalar(k); m.r *= k; m.h *= k; for (const a of Object.values(m.anchors)) a.p.multiplyScalar(k); m.mouth.multiplyScalar(k); m.grip = { ...m.grip, r: 0.18, p: m.grip.p.clone().multiplyScalar(k) }; return m; };
  // a small squeeze bottle with a nozzle: food colouring, oil, wood glue
  M.dropper = (o) => {
    const c = o.color || "#c98f1e", dark = mat.gloss("#1f2124");
    const G = group(mesh(lathe([[0, 0], [0.2, 0], [0.22, 0.03], [0.22, 0.62], [0.16, 0.74], [0.1, 0.78], [0, 0.78]], 48), mat.gloss(c)), mesh(cyl(0.12, 0.12, 0.12), dark, [0, 0.76, 0]), mesh(cyl(0.085, 0.02, 0.36, 24), dark, [0, 0.88, 0]));
    G.add(mesh(new T.CylinderGeometry(0.224, 0.224, 0.34, 48, 1, true).rotateY(-Math.PI / 2).translate(0, 0.32, 0), phys({ map: label(o.name || "Oil", "#f6f1e4", "#33302a"), roughness: 0.7 })));
    return { g: G, r: 0.26, h: 1.24, drip: true, grip: { ...ROUND, r: 0.19, p: V(0, 0.42, 0) }, mouth: V(0, 1.24, 0), liquid: c, anchors: { main: { p: V(0, 1.2, 0) } } };
  };

  // ---------------- sewing
  const wool = (c) => phys({ map: canvasTex("wool" + c, 256, 256, (x, w, h) => { const r = rng(21); x.fillStyle = c; x.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 8) for (let i = 0; i < w; i += 8) { x.fillStyle = (i + y) % 16 ? "rgba(255,255,255,.055)" : "rgba(0,0,0,.12)"; x.beginPath(); x.moveTo(i, y + 8); x.lineTo(i + 8, y); x.lineTo(i + 8, y + 3); x.lineTo(i + 3, y + 8); x.fill(); } for (let i = 0; i < 1500; i++) { x.fillStyle = `rgba(255,255,255,${r() * 0.09})`; x.fillRect(r() * w, r() * h, 3 * r(), 1); } }, 7, 5), roughness: 0.98, sheen: 0.6, sheenRoughness: 0.6, side: T.DoubleSide });
  const buttonGeo = (c) => { const m = phys({ map: canvasTex("horn" + c, 128, 128, (x, w, h) => { const r = rng(17); x.fillStyle = c; x.fillRect(0, 0, w, h); for (let i = 0; i < 40; i++) { x.strokeStyle = i % 2 ? "rgba(255,220,160,.2)" : "rgba(30,12,0,.2)"; x.lineWidth = 1 + r() * 4; x.beginPath(); x.moveTo(r() * w, 0); x.bezierCurveTo(r() * w, 40, r() * w, 90, r() * w, h); x.stroke(); } }), roughness: 0.22, clearcoat: 0.8 });
    const G = group(mesh(lathe([[0, 0], [0.17, 0], [0.2, 0.02], [0.2, 0.05], [0.175, 0.07], [0.14, 0.055], [0, 0.045]], 56), m)); for (const [x, z] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) G.add(mesh(new T.CircleGeometry(0.018, 16), mat.matt("#120a04"), [x * 0.045, 0.054, z * 0.045], [-90, 0, 0], false)); return G; };
  const THREAD = "#e9dcc0", th = () => phys({ color: THREAD, roughness: 0.8 });
  const cross = (z) => mesh(tube([[-0.045, 0.045, z], [-0.03, 0.064, z], [0.03, 0.064, z], [0.045, 0.045, z]], 0.011, 20, 8), th());
  M.fabric = (o) => {
    const c = o.color || "#2f3b56", W = 4.6, H = 3.6, g = new T.PlaneGeometry(W, H, 70, 50), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), e = Math.min(1, Math.max(0, (Math.abs(x) - 0.75) / 1.2)); p.setZ(i, 0.05 + e * (0.09 * Math.sin(x * 2.3 + y * 1.1) + 0.05 * Math.sin(y * 3.1 - x)) + e * 0.06); }
    g.rotateX(-Math.PI / 2); g.computeVertexNormals(); const G = group(mesh(g, wool(c)), mesh(box(1.15, 0.05, H, 0.02), wool(c), [0, 0.055, 0])), st = phys({ color: new T.Color(c).lerp(new T.Color("#ffffff"), 0.35), roughness: 0.9 });
    for (const x of [-0.5, 0.5]) { const n = 44, im = new T.InstancedMesh(new T.CapsuleGeometry(0.007, 0.05, 3, 6).rotateX(Math.PI / 2), st, n), m4 = new T.Matrix4(); for (let k = 0; k < n; k++) im.setMatrixAt(k, m4.makeTranslation(x, 0.083, -H / 2 + (k + 0.5) * (H / n))); G.add(im); }
    for (const z of [-1.25, 1.35]) { const b = buttonGeo(o.button || "#7a4a26"); b.position.set(0, 0.1, z); b.add(cross(-0.045), cross(0.045)); G.add(b); }
    const y = 0.115, mark = group(mesh(box(0.13, 0.004, 0.014, 0.001), mat.matt("#f4f4f0"), [0, 0.084, 0]), mesh(box(0.014, 0.004, 0.13, 0.001), mat.matt("#f4f4f0"), [0, 0.084, 0]));
    const wind = group(...[0, 1, 2].map((k) => torus(0.045, 0.011, th(), [0, k * 0.013 - 0.02, 0], [90, 0, 0])));
    return { g: G, big: true, r: 2.3, h: 0.12, view: [-14, 46], flat: true, parts: { mark: part(mark, yesNo(), "yes"), pair1: part(group(cross(-0.045)), yesNo([0, y, 0]), "no"), pair2: part(group(cross(0.045)), yesNo([0, y, 0]), "no"), shank: part(wind, yesNo([0, 0.1, 0]), "no"), tail: part(group(), yesNo(), "no") },
      anchors: { main: { p: V(0, 0.085, 0) }, spot: { p: V(0, 0.115, 0) } } };
  };
  M.button = (o) => ({ g: buttonGeo(o.color || "#7a4a26"), r: 0.22, h: 0.07, tool: true, tip: V(), grip: { ...PINCH, ...ASIDE, p: V(0.13, 0.04, 0.03), r: 0.03 }, pin: V(-0.12, 0.05, 0), anchors: { main: { p: V(0, 0.06, 0) } } });
  M.pincushion = (o) => {
    const m = phys({ map: tex.weave(o.color || "#b3392f", "", 6, 6), roughness: 0.95, sheen: 0.5 }), g = new T.SphereGeometry(0.6, 60, 36), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 - 0.09 * Math.abs(Math.cos(a * 3)) ** 8; p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); p.setY(i, p.getY(i) * 0.62 - 0.1 * Math.exp(-(p.getX(i) ** 2 + p.getZ(i) ** 2) * 14) * Math.sign(p.getY(i))); }
    g.translate(0, 0.36, 0); g.computeVertexNormals(); const G = group(mesh(g, m));
    for (const [x, z, c, t] of [[-0.3, 0.1, "#f2c230", 14], [-0.18, -0.25, "#3f7fd0", 8], [0.32, -0.2, "#f3f3ef", -12]]) { const q = group(mesh(cyl(0.007, 0.007, 0.4, 8), mat.steel(), [0, 0, 0]), mesh(new T.SphereGeometry(0.035, 16, 12), mat.gloss(c), [0, 0.42, 0])); q.position.set(x, 0.55, z); q.rotation.z = D(t); G.add(q); }
    return { g: G, r: 0.62, h: 0.75, grip: { ...OVER(0.35), p: V(0, 0.4, 0) }, anchors: { main: { p: V(0.05, 0.62, 0.12), axis: V(0.12, 1, 0.16) } } };
  };
  M.needle = () => {
    const st = mat.steel("#e3e6e9", 0.12), G = group(mesh(cyl(0.004, 0.017, 0.62, 14), st), mesh(tube([[0, 0.6, 0], [0, 0.63, 0.018], [0, 0.69, 0.02], [0, 0.74, 0], [0, 0.69, -0.02], [0, 0.63, -0.018], [0, 0.6, 0]], 0.008, 40, 8), st));
    const s = group(mesh(tube([[-0.34, -0.22, 0.06], [-0.2, -0.05, 0.02], [0, 0, 0], [0.12, 0.0, 0], [0.32, -0.08, 0.03], [0.5, -0.38, 0.1], [0.62, -0.62, 0.2]], 0.01, 60, 8), th()));
    return { g: G, r: 0.12, h: 0.75, tool: true, thin: true, tip: V(), eye: V(0, 0.68, 0), grip: { ...PINCH, ...ASIDE, p: V(0, 0.46, 0) }, pin: V(0, 0.55, 0), lay: { q: euler(90, 0, 0), y: 0.02 }, parts: { thread: part(s, { no: at(1.0, 0.3, 0.3, [0, -20, -10]), yes: at(0, 0.68, 0), hidden: at(0, 0.68, 0, [0, 0, 0], { hide: true }) }, "no") },
      anchors: { main: { p: V(0, 0.68, 0) }, eye: { p: V(0, 0.68, 0) }, thread: { p: V(0.1, 0, 0), part: "thread", axis: V(1, 0.05, 0), grip: { ...PINCH, arm: V(1, 0.35, 0.5), axis: V(-0.3, 0, 1) } } } };
  };
  M.spool = (o) => { const w = mat.wood("#d9b98a", "#9a7545"), t = phys({ map: canvasTex("wound", 16, 128, (x, a, h) => { x.fillStyle = "#fff"; x.fillRect(0, 0, a, h); for (let y = 0; y < h; y += 5) { x.fillStyle = "rgba(0,0,0,.22)"; x.fillRect(0, y, a, 1.6); } }, 1, 1), color: o.color || THREAD, roughness: 0.75 }); return { g: group(mesh(cyl(0.26, 0.24, 0.08), w), mesh(cyl(0.21, 0.21, 0.42), t, [0, 0.08, 0]), mesh(cyl(0.24, 0.26, 0.08), w, [0, 0.5, 0])), r: 0.3, h: 0.58, grip: { ...OVER(0.2), p: V(0, 0.32, 0) }, anchors: { main: { p: V(0, 0.55, 0) } } }; };
  M.scissors = (o) => {
    const st = mat.steel("#d3d7da", 0.15), c = mat.gloss(o.color || "#d0532f"), P = 1.0, half = (s) => {
      const b = shapeGeo((q) => { q.moveTo(-P, 0); q.lineTo(0.12, -0.1 * s); q.lineTo(0.12, 0.1 * s); q.lineTo(-0.1, 0.13 * s); q.closePath(); }, 0.014, 0.004); b.rotateX(-Math.PI / 2);
      const G = group(mesh(b, st, [0, s > 0 ? 0.05 : 0.03, 0]), mesh(tube([[0.05, 0.05, 0], [0.35, 0.05, s * 0.09], [0.55, 0.05, s * 0.16]], 0.055, 20, 10), c)), ring = mesh(new T.TorusGeometry(0.21, 0.055, 12, 40), c, [0.8, 0.05, s * 0.23], [90, 0, 0]); ring.scale.x = 1.25; G.add(ring); G.position.x = P; return G; };
    const A = half(1), B = half(-1); return { g: group(A, B, mesh(cyl(0.05, 0.05, 0.05), st, [P, 0.05, 0])), blades: [A, B], r: 0.35, h: 0.12, long: 2.1, tool: true, tip: V(0.3, 0.05, 0), useYaw: -40, grip: HANDLE(V(P + 0.78, 0.06, 0), V(-1, 0, 0), 0.1), lay: { q: euler(0, -80, 0), y: 0.01 }, pin: V(0.6, 0.06, 0), anchors: { main: { p: V() } } };
  };

  // ---------------- the toilet: its cistern is cut away at the front, so the parts inside show
  const flapGeo = (c) => { const m = mat.rubber(c), dark = mat.rubber("#5d1c14"); return group(mesh(lathe([[0, -0.16], [0.12, -0.14], [0.24, -0.06], [0.34, 0.0], [0.43, 0.02], [0.42, 0.05], [0.34, 0.06], [0.2, 0.11], [0, 0.12]], 48), m), mesh(box(0.42, 0.05, 0.16, 0.02), m, [0.5, 0.06, 0.13]), mesh(box(0.42, 0.05, 0.16, 0.02), m, [0.5, 0.06, -0.13]), torus(0.06, 0.02, dark, [0.7, 0.06, 0.15], [0, 0, 0]), torus(0.06, 0.02, dark, [0.7, 0.06, -0.15], [0, 0, 0]), torus(0.05, 0.015, mat.steel(), [-0.15, 0.15, 0], [0, 0, 0])); };
  M.flapper = (o) => ({ g: flapGeo(o.color || "#c23a2b"), r: 0.6, h: 0.2, tool: true, tip: V(0, -0.1, 0), grip: { ...OVER(0.1), p: V(0.1, 0.1, 0.1) }, lay: { q: euler(0, 25, 0), y: 0.17 }, pin: V(0.3, 0.1, 0), anchors: { main: { p: V(0, 0.15, 0) } } });
  M.toilet = () => {
    const ce = mat.gloss("#f7f6f2"), cut = mat.matt("#d9cdbb"), G = group(), W = 2.05, y0 = 4.3, y1 = 7.7, zf = 1.95; ce.side = T.DoubleSide;
    const oval = (o, z = 4.35) => { o.scale.z = 1.32; o.position.z = z; return o; };
    G.add(oval(mesh(lathe([[1.15, 0], [1.18, 0.1], [1.02, 0.4], [0.92, 1.5], [1.2, 2.5], [1.68, 3.4], [1.82, 3.9], [1.78, 4.0], [1.5, 4.0], [1.45, 3.8], [1.36, 3.3], [0.95, 2.5], [0.4, 2.2], [0, 2.2]], 80), ce)), oval(mesh(lathe([[1.32, 4.02], [1.36, 4.17], [1.6, 4.23], [1.84, 4.17], [1.88, 4.04], [1.32, 4.02]], 80), mat.gloss("#fbfaf7"))));
    G.add(mesh(box(2.0, 4.0, 2.4, 0.3), ce, [0, 2.2, 1.3]), mesh(box(2 * W, 0.2, zf - 0.1, 0.05), ce, [0, y0, (zf + 0.1) / 2]), mesh(box(2 * W, y1 - y0, 0.12, 0.05), ce, [0, (y0 + y1) / 2, 0.16]));
    for (const s of [-1, 1]) G.add(mesh(box(0.16, y1 - y0, zf - 0.1, 0.05), ce, [s * (W - 0.08), (y0 + y1) / 2, (zf + 0.1) / 2]));
    const fr = (i, d, m, z) => { const g = shapeGeo((s) => { const w = W, a = y0 - 0.1, b = y1; s.moveTo(-w, a); s.lineTo(w, a); s.lineTo(w, b); s.lineTo(-w, b); s.closePath(); const h = new T.Path(), X = W - i, A = y0 + i * 0.7, B = y1 - 0.42 - i * 0.2, r = 0.3; h.moveTo(-X + r, A); h.lineTo(X - r, A); h.quadraticCurveTo(X, A, X, A + r); h.lineTo(X, B - r); h.quadraticCurveTo(X, B, X - r, B); h.lineTo(-X + r, B); h.quadraticCurveTo(-X, B, -X, B - r); h.lineTo(-X, A + r); h.quadraticCurveTo(-X, A, -X + r, A); s.holes.push(h); }, d, 0.01); return mesh(g, m, [0, 0, z]); };
    G.add(fr(0.3, 0.06, ce, zf), fr(0.27, 0.05, cut, zf - 0.06));
    const lid = group(mesh(box(2 * W + 0.25, 0.26, zf + 0.12, 0.09), ce, [0, 0.13, 0]));
    // inside: the fill valve on the left, the overflow pipe with the flapper hinged to it, the lever's arm and the chain
    const pv = mat.paint("#e8e6df", 0.5), blue = mat.paint("#3d7fc0", 0.5), z = 1.0, sx = -0.1;
    G.add(mesh(cyl(0.13, 0.13, 2.6), pv, [-1.35, y0, z]), mesh(cyl(0.3, 0.3, 0.55), blue, [-1.35, 6.2, z]), mesh(cyl(0.2, 0.2, 0.3), pv, [-1.35, 6.85, z]), mesh(tube([[-1.2, 7.0, z], [-0.7, 7.25, z], [0.3, 7.1, z], [0.62, 6.75, z]], 0.04, 40, 10), mat.rubber("#2c2d30")));
    G.add(mesh(cyl(0.17, 0.17, 2.3), pv, [0.72, y0, z]), mesh(lathe([[0.3, 0], [0.42, 0.02], [0.42, 0.16], [0.36, 0.2], [0.3, 0.16], [0.3, 0]], 48), pv, [sx, y0 + 0.08, z]), mesh(box(0.5, 0.12, 0.3, 0.03), pv, [0.45, y0 + 0.16, z]), zc(0.03, 0.62, pv, [0.6, y0 + 0.36, z]));
    const bar = mat.steel("#aeb3b7", 0.3); G.add(mesh(tube([[-1.35, 7.18, zf - 0.1], [-1.1, 7.2, 1.25], [-0.5, 7.22, 1.05], [sx - 0.15, 7.2, z]], 0.04, 40, 10), bar));
    const lever = group(zc(0.16, 0.12, mat.chrome(), [0, 0, 0.04]), mesh(new T.CapsuleGeometry(0.09, 0.62, 8, 20), mat.chrome(), [-0.05, -0.06, 0.16], [0, 0, 82]));
    const chain = group(), n = 26, li = new T.InstancedMesh(new T.TorusGeometry(0.042, 0.011, 8, 18), bar, n), d = new T.Object3D(); for (let k = 0; k < n; k++) { d.position.set(0, -k * 0.093, 0); d.rotation.set(0, k % 2 ? 1.57 : 0, 0); d.scale.set(1, 1.4, 1); d.updateMatrix(); li.setMatrixAt(k, d.matrix); } chain.add(li);
    const old = flapGeo("#6b5148"), fresh = flapGeo("#c23a2b"), S = [sx, y0 + 0.34, z];
    const wm = mat.liquid("#9fcbd6", 0.42), water = mesh(new T.BoxGeometry(2 * W - 0.34, 1, zf - 0.3), wm, [0, y0 + 0.6, (zf + 0.05) / 2], [0, 0, 0], false), lvl = group(), dye = group(), bw = mat.liquid("#b9dbe2", 0.8), bowl = oval(mesh(new T.CircleGeometry(1.08, 48).rotateX(-Math.PI / 2), bw, [0, 2.75, 0], [0, 0, 0], false), 4.35), tint = group(); G.add(water, bowl);
    // the stop valve on the wall and the hose up to the cistern
    G.add(zc(0.2, 0.05, mat.chrome(), [-3.0, 1.7, 0.05]), zc(0.1, 0.6, mat.chrome(), [-3.0, 1.7, 0.3]), mesh(cyl(0.12, 0.12, 0.4), mat.chrome(), [-3.0, 1.65, 0.55]), mesh(tube([[-3.0, 2.0, 0.55], [-3.0, 2.9, 0.6], [-2.4, 3.5, 0.9], [-1.4, 3.6, 1.0], [-1.35, 4.25, 1.0]], 0.075, 60, 12), mat.steel("#b9bdc1", 0.45)));
    const stop = mesh(new T.CapsuleGeometry(0.11, 0.34, 8, 20), mat.paint("#c8372d"), [0, 0, 0], [0, 0, 90]); stop.scale.z = 0.6; const st = group(stop);
    const inside = { ...OVER(0.12), arm: V(0.25, 0.5, 1) };
    return { g: G, big: true, back: true, floor: "bathroom", wall: "#dfe6e4", r: 2.6, h: 8, side: V(3.2, 0, 2.2), view: [-20, 17], drains: true,
      parts: { lid: part(lid, { on: at(0, y1, zf / 2 + 0.04), off: at(-5.3, 0.02, 2.6, [0, 62, 0]) }, "on"), water: part(lvl, { full: at(0, 6.75, 0), low: at(0, y0 + 0.2, 0) }, "full"), dye: part(dye, { no: at(0, 0, 0), yes: at(0, 1, 0) }, "no"), bowl: part(tint, { clear: at(0, 0, 0), coloured: at(0, 1, 0) }, "clear"),
        lever: part(lever, { up: at(-1.35, 7.18, zf + 0.06) }, "up"), chain: part(chain, { on: at(sx - 0.15, 7.13, z), off: at(sx - 0.15, 7.13, z + 0.05, [0, 0, -9]) }, "on"), flapper: part(old, { on: at(...S), off: at(3.6, 0.17, 4.6, [0, 25, 0]) }, "on"), fresh: part(fresh, yesNo(S), "no"), stop: part(st, { open: at(-3.0, 1.7, 0.66), shut: at(-3.0, 1.7, 0.66, [0, 0, -90]) }, "open") },
      follow() { const y = Math.max(0.02, lvl.position.y - (y0 + 0.1)); water.scale.y = y; water.position.y = y0 + 0.1 + y / 2; wm.color.set("#9fcbd6").lerp(new T.Color("#2f55c8"), Math.min(1, dye.position.y)); wm.opacity = 0.42 + 0.25 * dye.position.y; bw.color.set("#b9dbe2").lerp(new T.Color("#5f83d6"), tint.position.y); },
      anchors: { main: { p: V(0.2, 6.5, z) }, tank: { p: V(0.1, 7.1, 1.1) }, lid: { p: V(1.7, 0.16, 0.5), part: "lid", grip: { type: "wide", r: 0.12, arm: V(0.8, 0.1, 0.9), axis: V(0, 0.3, -1) } }, lever: { p: V(-0.2, -0.08, 0.28), part: "lever", grip: { type: "point", r: 0.02, arm: V(0.5, 0.45, 1), axis: V(-1, 0, 0.1) } }, chain: { p: V(0, -0.35, 0), part: "chain", axis: V(0.35, 0.2, 1), grip: { ...PINCH, arm: V(0.4, 0.35, 1) } }, flapper: { p: V(0, 0.12, 0), part: "flapper", grip: inside }, seat: { p: V(...S).add(V(0, -0.1, 0)) }, stop: { p: V(0, 0, 0.05), part: "stop", axis: V(0, 0, 1), fixed: true, grip: { ...PINCH, arm: V(0.6, 0.4, 1) } }, bowl: { p: V(0, 2.9, 4.4) } } };
  };

  // ---------------- a door on its frame, seen from the doorway: the lower hinge, its three screws and its pin
  const woodScrew = () => { const st = mat.steel("#c5c9cc", 0.22); return group(mesh(lathe([[0.05, 0], [0.095, 0.03], [0.05, 0.055], [0, 0.055]], 28), st), mesh(box(0.12, 0.012, 0.022, 0.003), mat.matt("#1c1d1f"), [0, 0.054, 0], [0, 0, 0], false), mesh(box(0.022, 0.012, 0.12, 0.003), mat.matt("#1c1d1f"), [0, 0.054, 0], [0, 0, 0], false), mesh(cyl(0.012, 0.045, 0.42, 14), mat.steel("#9da2a6", 0.4), [0, -0.4, 0])); };
  M.door = (o) => {
    const wh = mat.paint("#f5f3ec", 0.5), dr = mat.paint(o.color || "#7d9a92", 0.5), st = mat.steel("#c2b27e", 0.28), G = group(), hy = 3.0, fz = 0.62, H = 15;
    G.add(mesh(box(1.5, H, 0.6, 0.04), wh, [0.82, H / 2, 0.3]), mesh(box(0.26, H, 0.75, 0.05), wh, [1.62, H / 2, 0.37]), mesh(box(8, 0.7, 0.2, 0.04), wh, [5.7, 0.35, 0.1]));
    const door = group(mesh(box(8.2, H, 0.42, 0.04), dr, [-4.2, H / 2 + 0.12, 0])), sunk = mat.paint(new T.Color(o.color || "#7d9a92").multiplyScalar(0.86), 0.5);
    for (const x of [-2.35, -6.05]) for (const [y, h] of [[3.9, 5.2], [11, 6.5]]) door.add(mesh(box(2.7, h, 0.05, 0.02), sunk, [x, y, 0.2]), mesh(box(2.3, h - 0.4, 0.06, 0.03), dr, [x, y, 0.215]));
    const leaf = shapeGeo((s) => { const w = 0.72, h = 0.85, r = 0.12; s.moveTo(0, -h); s.lineTo(w - r, -h); s.quadraticCurveTo(w, -h, w, -h + r); s.lineTo(w, h - r); s.quadraticCurveTo(w, h, w - r, h); s.lineTo(0, h); s.closePath(); }, 0.03, 0.006);
    G.add(mesh(leaf, st, [0.1, hy, fz])); for (const k of [0, 2, 4]) G.add(mesh(cyl(0.115, 0.115, 0.33, 28), st, [0.03, hy - 0.85 + k * 0.34, fz + 0.08])); for (const k of [1, 3]) door.add(mesh(cyl(0.115, 0.115, 0.33, 28), st, [0, hy - 0.85 + k * 0.34, 0.3]));
    const pin = group(mesh(cyl(0.05, 0.05, 1.8, 20), mat.steel("#cfd3d6", 0.16), [0, -1.8, 0]), mesh(lathe([[0, 0], [0.12, 0], [0.13, 0.04], [0.1, 0.1], [0, 0.13]], 28), st));
    const dirt = group(mesh(new T.CylinderGeometry(0.054, 0.054, 0.5, 20), mat.matt("#4c3a22"), [0, -0.5, 0], [0, 0, 0], false), mesh(new T.CylinderGeometry(0.054, 0.054, 0.35, 20), mat.matt("#5a4426"), [0, -1.25, 0], [0, 0, 0], false)), wet = group(mesh(new T.CylinderGeometry(0.058, 0.058, 1.6, 20), mat.liquid("#d9a93a", 0.5), [0, -0.95, 0], [0, 0, 0], false)); pin.add(dirt, wet);
    const X = 0.47, sc = [0, 1, 2].map(woodScrew), hole = group(mesh(new T.CircleGeometry(0.075, 24), mat.matt("#1d1610"), [0, 0, 0], [0, 0, 0], false), mesh(new T.RingGeometry(0.05, 0.1, 14, 1), mat.matt("#6b5238"), [0, 0, -0.001], [0, 0, 0], false));
    const wood = mat.wood("#e8cf9c", "#b08d55"), sticks = (l) => group(...[[-0.03, 0.02], [0.03, 0.025], [0, -0.03]].map(([x, y]) => mesh(box(0.05, 0.05, l, 0.006), wood, [x, y, l / 2])));
    G.add(hole); hole.position.set(X, hy + 0.55, fz + 0.042); const sy = [hy + 0.55, hy, hy - 0.55], fz2 = fz + 0.03;
    return { g: G, big: true, back: true, floor: "wood", wall: "#d9d2c3", r: 3, h: 8, side: V(1.4, 0, 2.6), view: [16, 12],
      parts: { hang: part(door, { sag: at(0.03, -0.1, fz - 0.22, [0, 0, 1.3]), ok: at(0.03, 0, fz - 0.22), ajar: at(0.03, 0, fz - 0.22, [0, 24, 0]) }, "ok"), screw: part(sc[0], { loose: at(X + 0.02, sy[0], fz2 + 0.13, [83, 0, 6]), "in": at(X, sy[0], fz2, [90, 0, 0]), out: at(2.2, 0.06, 4.8, [0, 0, 84]) }, "in"), s2: part(sc[1], { "in": at(X, sy[1], fz2, [90, 25, 0]) }, "in"), s3: part(sc[2], { "in": at(X, sy[2], fz2, [90, 60, 0]) }, "in"),
        plug: part(sticks(0.62), { no: at(X, sy[0], fz - 0.05, [0, 0, 0], { hide: true }), yes: at(X, sy[0], fz - 0.05), snapped: at(1.7, 0.03, 3.2, [0, 50, 0]) }, "no"), stub: part(sticks(0.1), yesNo([X, sy[0], fz - 0.045]), "no"), pin: part(pin, { "in": at(0.03, hy + 0.86, fz + 0.08), out: at(4.0, 0.13, 5.3, [0, -8, 90]) }, "in"), dirt: part(dirt, yesNo(), "yes"), oil: part(wet, yesNo(), "no") },
      anchors: { main: { p: V(X, hy, fz + 0.06), axis: V(0, 0, 1) }, hinge: { p: V(0.3, hy, fz + 0.1), axis: V(0, 0, 1) }, screw: { p: V(0, 0.055, 0), part: "screw", axis: V(0, 1, 0) }, hole: { p: V(X, sy[0], fz + 0.02), axis: V(0, 0, 1) }, plug: { p: V(0, 0, 0.5), part: "plug", axis: V(0, 0, 1), grip: { ...PINCH, arm: V(0.6, 0.2, 1) } }, pin: { p: V(0, 0.05, 0), part: "pin", grip: { ...PINCH, arm: V(0.6, 0.5, 0.8) } }, rod: { p: V(0, -0.8, 0), part: "pin", axis: V(1, 0, 0) }, foot: { p: V(-3.2, 0, 0.9), axis: V(0, 1, 0) }, edge2: { p: V(-5, 5, fz + 0.1), axis: V(0, 0, 1), grip: FLAT } } };
  };
  M.wedge = (o) => { const g = shapeGeo((s) => { s.moveTo(-0.7, 0); s.lineTo(0.7, 0); s.lineTo(0.7, 0.5); s.lineTo(0.55, 0.5); s.closePath(); }, 0.5, 0.02); g.rotateY(-Math.PI / 2); g.translate(0.25, 0.02, 0); return { g: group(mesh(g, o.color ? mat.paint(o.color, 0.6) : mat.wood("#d3a86c", "#8d6233"))), r: 0.7, h: 0.55, grip: { ...OVER(0.2), arm: V(1, 0.45, 0.25), axis: V(-0.25, 0.1, 1), p: V(0, 0.4, 0.45) }, tip: V(), pin: V(0, 0.3, 0.3), anchors: { main: { p: V(0, 0.4, 0.4) } } }; };
  M.sticks = () => { const w = mat.wood("#e8cf9c", "#b08d55"), G = group(...[[-0.03, 0.02], [0.03, 0.025], [0, -0.03]].map(([x, z]) => mesh(box(0.05, 0.75, 0.05, 0.006), w, [x, 0.37, z]))); G.add(mesh(new T.SphereGeometry(0.07, 16, 12), mat.liquid("#f1ead2", 0.9), [0, 0.06, 0])); return { g: G, r: 0.12, h: 0.75, long: 0.8, tool: true, tip: V(), grip: { ...PINCH, p: V(0, 0.55, 0) }, lay: { q: euler(90, 0, 0), y: 0.07 }, pin: V(0, 0.35, 0), anchors: { main: { p: V() } } }; };

  // ---------------- a car's front corner, its wheel, a scissor jack and a wheel brace
  const RW = 3.15, WW = 2.0, BC = 0.6;                  // the wheel's radius and width, and the circle its nuts sit on
  const FLAT_BY = 0.5, wheelGeo = (flat = false) => {
    const al = mat.steel("#cfd3d7", 0.26), dark = mat.steel("#5b6066", 0.4), G = group(), tr = phys({ color: "#1d1e20", roughness: 0.86 });
    G.add(mesh(lathe([[2.12, 0.2], [2.35, 0.08], [2.8, 0.06], [3.05, 0.2], [RW, 0.42], [RW, WW - 0.42], [3.05, WW - 0.2], [2.8, WW - 0.06], [2.35, WW - 0.08], [2.12, WW - 0.2]], 120), tr));
    for (const y of [0.62, 1.0, 1.38]) G.add(mesh(new T.TorusGeometry(RW - 0.012, 0.035, 6, 120), mat.matt("#0c0c0d"), [0, y, 0], [90, 0, 0], false)); G.add(mesh(new T.TorusGeometry(2.62, 0.018, 6, 100), mat.matt("#34363a"), [0, WW - 0.055, 0], [90, 0, 0], false));
    al.side = T.DoubleSide; G.add(mesh(lathe([[2.14, 0.22], [2.05, 0.3], [2.0, 0.6], [2.0, WW - 0.45], [2.1, WW - 0.22], [2.18, WW - 0.14], [2.2, WW - 0.2]], 100), al), mesh(lathe([[0, 1.32], [0.85, 1.32], [0.92, 1.38], [0.9, 1.5], [0.7, 1.55], [0.32, 1.55], [0.3, 1.64], [0, 1.66]], 60), al));
    const sp = shapeGeo((s) => { s.moveTo(-0.32, 0.6); s.quadraticCurveTo(-0.2, 1.3, -0.44, 2.06); s.lineTo(0.44, 2.06); s.quadraticCurveTo(0.2, 1.3, 0.32, 0.6); s.closePath(); }, 0.16, 0.05); sp.rotateX(Math.PI / 2);
    for (let k = 0; k < 5; k++) { const m = mesh(sp, al, [0, 1.6, 0]); m.rotation.y = D(k * 72 + 36); G.add(m); const a = D(k * 72); G.add(mesh(cyl(0.15, 0.15, 0.03, 24), dark, [BC * Math.sin(a), 1.545, BC * Math.cos(a)])); }
    if (flat) G.children.slice(0, 5).forEach((m) => {       // no air: it spreads where it meets the road
      m.updateMatrix(); const g = m.geometry.applyMatrix4(m.matrix), p = g.attributes.position; m.position.set(0, 0, 0); m.rotation.set(0, 0, 0);
      for (let i = 0; i < p.count; i++) { const z = p.getZ(i), y = p.getY(i), x = p.getX(i), R = Math.hypot(x, z), side = Math.min(1, Math.max(0, (R - 2.36) / 0.4)), low = Math.min(1, Math.max(0, (z - 1.5) / 1.3)), k = side * low * low * (3 - 2 * low); p.setXYZ(i, x * (1 + 0.05 * k), 1 + (y - 1) * (1 + 0.42 * k), Math.min(z - 0.06 * k, RW - FLAT_BY)); }
      g.computeVertexNormals(); });
    return G;
  };
  M.carwheel = () => ({ g: wheelGeo(), r: RW, h: WW, tip: V(), heavy: true, grip: { type: "wide", r: 0.25, p: V(2.5, 1.9, 1.7), axis: V(-0.55, 0, 0.8), local: true, arm: V(0.9, -0.1, 0.8) }, grip2: { type: "wide", r: 0.25, p: V(-2.5, 1.9, 1.7), axis: V(0.55, 0, 0.8), local: true, arm: V(-0.9, -0.1, 0.8) }, pin: V(0, 2, 2.6), anchors: { main: { p: V(0, 1.7, 0) } } });
  M.brace = () => { const st = mat.steel("#8f959b", 0.3); return { g: group(mesh(cyl(0.17, 0.15, 0.5, 6), st), mesh(tube([[0, 0.45, 0], [0, 1.0, 0], [0.06, 1.18, 0], [0.24, 1.25, 0], [3.4, 1.25, 0]], 0.09, 90, 14), st), mesh(new T.CapsuleGeometry(0.13, 1.1, 8, 20), mat.rubber("#1e1f22"), [2.85, 1.25, 0], [0, 0, 90])), r: 0.3, h: 1.4, long: 3.6, tool: true, tip: V(0, 0.05, 0), useYaw: 24, grip: HANDLE(V(2.75, 1.25, 0), V(-1, 0, 0), 0.12), lay: { q: euler(0, -80, 0).multiply(euler(90, 0, 0)), y: 0.17 }, pin: V(1.4, 1.25, 0), anchors: { main: { p: V() } } }; };
  M.jack = (o) => {
    const c = mat.paint(o.color || "#c8372d", 0.4), st = mat.steel("#9ea3a8", 0.35), G = group(mesh(box(1.5, 0.12, 0.9, 0.03), c, [0, 0.06, 0]), mesh(box(0.5, 0.2, 0.5, 0.03), c, [0, 0.2, 0])), arms = [], L = 1.5;
    for (let k = 0; k < 4; k++) { const a = mesh(box(1, 0.2, 0.42, 0.03), c); G.add(a); arms.push(a); } const nuts = [zc(0.13, 0.55, st), zc(0.13, 0.55, st)]; G.add(...nuts);
    const rod = mesh(new T.CylinderGeometry(0.055, 0.055, 1, 16), st, [0, 0, 0], [0, 0, 90]); G.add(rod);
    const top = group(mesh(box(0.62, 0.14, 0.5, 0.03), c), mesh(box(0.5, 0.1, 0.12, 0.02), mat.rubber(), [0, 0.1, 0.12]), mesh(box(0.5, 0.1, 0.12, 0.02), mat.rubber(), [0, 0.1, -0.12]));
    const crank = group(mesh(new T.CylinderGeometry(0.06, 0.06, 1.8, 14).translate(0, 0.9, 0), st), mesh(tube([[0, 1.75, 0], [0.12, 1.9, 0], [0.55, 1.9, 0], [0.68, 2.0, 0], [0.68, 2.9, 0]], 0.06, 40, 12), st), mesh(new T.CapsuleGeometry(0.1, 0.6, 8, 16), mat.rubber("#1e1f22"), [0.68, 2.55, 0]));
    return { g: G, r: 1.2, h: 1.5, grip: { ...OVER(0.3), p: V(0.2, 0.9, 0.3) }, tip: V(), yaw: 90, parts: { lift: part(top, { down: at(0, 1.08, 0), up: at(0, 2.2, 0) }, "down"), crank: part(crank, { on: at(1.5, 0.75, 0, [0, 0, -90]) }, "on") },
      follow() { const h = (top.position.y - 0.25) / 2, w = Math.sqrt(Math.max(0.1, L * L - h * h)), mid = 0.2 + h; arms.forEach((a, k) => { const s = k % 2 ? 1 : -1, up = k > 1, y = up ? mid + h / 2 : mid - h / 2; a.position.set((s * w) / 2, y, 0); a.scale.x = L; a.rotation.z = (up ? -1 : 1) * s * Math.atan2(h, w); }); nuts.forEach((n, k) => n.position.set(k ? w : -w, mid, 0)); rod.position.y = mid; rod.scale.y = 2 * w + 0.3; crank.position.set(w + 0.1, mid, 0); },
      anchors: { main: { p: V(0, 1.4, 0) }, crank: { p: V(0.68, 2.55, 0), part: "crank", axis: V(0, 1, 0), hub: V(0, 2.5, 0), grip: { type: "power", r: 0.1, axis: V(-1, 0.1, 0.2), arm: V(0.5, 0.35, 1), p: V() } } } };
  };
  M.car = (o) => {
    const c = o.color || "#2d5f8a", pt = phys({ color: c, metalness: 0.45, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.05, side: T.DoubleSide }), blk = mat.rubber("#17181a"), G = group(), L = group(), Ra = 3.62;
    const zf = (x, y) => -0.1 - (y > 5.4 ? 0.055 * (y - 5.4) ** 2 : 0.05 * (5.4 - y) ** 1.6) - (y > 7.5 ? 1.5 * (y - 7.5) ** 2 : 0) + 0.1 * Math.exp(-((y - 6.3) ** 2) * 9) - (x < -5 ? 0.13 * (x + 5) ** 2 : 0);
    const nx = 170, ny = 64, x0 = -9.2, x1 = 15, y0 = 1.95, y1 = 8.35, pos = [], idx = [], inn = []; for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { let x = x0 + ((x1 - x0) * i) / nx, y = y0 + ((y1 - y0) * j) / ny; const d = Math.hypot(x, y - RW), a = d < Ra; inn.push(a); if (a && d > 0.01) { x *= Ra / d; y = RW + ((y - RW) * Ra) / d; } pos.push(x, y, zf(x, y)); }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, e = a + nx + 1, f = e + 1; for (const t of [[a, b, f], [a, f, e]]) if (!t.every((q) => inn[q])) idx.push(...t); }
    const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); L.add(mesh(g, pt));
    const arc = (r, n = 60, z = 0.02) => { const a = []; for (let k = 0; k <= n; k++) { const t = D(-19 + (218 * k) / n), x = r * Math.cos(t), y = RW + r * Math.sin(t); a.push([x, y, zf(x, y) + z]); } return a; };
    L.add(mesh(tube(arc(Ra + 0.02), 0.11, 120, 12), pt), mesh(new T.CylinderGeometry(Ra, Ra, 3.4, 60, 1, true, D(70), D(220)).rotateX(Math.PI / 2), phys({ color: "#111214", roughness: 1, side: T.DoubleSide }), [0, RW, -1.95]), mesh(new T.CircleGeometry(Ra, 60), mat.matt("#0b0c0d"), [0, RW, -3.6]));
    for (const [a, b] of [[4.55, 15], [-9, -3.65]]) L.add(mesh(box(b - a, 0.34, 0.5, 0.08), blk, [(a + b) / 2, 1.9, -0.72]));
    const line = (pts) => mesh(tube(pts.map(([x, y]) => [x, y, zf(x, y) + 0.003]), 0.028, 60, 6), mat.matt("#0e1c28"), [0, 0, 0], [0, 0, 0], false); L.add(line([[5.0, 2.1], [4.95, 4.5], [5.05, 6.5], [5.3, 8.2]]), line([[-3.4, 5.0], [-4.6, 5.2], [-6.4, 5.1], [-8.9, 5.0]]), line([[-7.4, 7.2], [-3, 7.62], [2, 7.75], [5.2, 7.8]]));
    const lamp = mesh(new T.SphereGeometry(1, 40, 24), phys({ color: "#eef4f7", roughness: 0.05, metalness: 0.2, clearcoat: 1 }), [-7.7, 6.35, -1.05], [0, -24, 6]); lamp.scale.set(1.35, 0.5, 0.35); L.add(lamp, mesh(new T.CapsuleGeometry(0.11, 0.35, 6, 14), mat.gloss("#e98a1c"), [-4.6, 6.1, zf(-4.6, 6.1) + 0.0], [0, 0, 90]), mesh(box(1.3, 0.2, 0.2, 0.09), mat.chrome(), [12, 6.9, 0.0]));
    const gl = phys({ color: "#1b252c", roughness: 0.04, clearcoat: 1, metalness: 0.3 }); const cab = shapeGeo((s) => { s.moveTo(2.6, 8.1); s.quadraticCurveTo(5.0, 10.6, 7.6, 12.1); s.quadraticCurveTo(11, 12.7, 17, 12.4); s.lineTo(17, 8.1); s.closePath(); }, 8.6, 0.12); cab.translate(0, 0, -10.3);
    L.add(mesh(box(14, 0.3, 13, 0.12), pt, [-2.2, 8.2, -8]), mesh(box(14, 0.3, 13, 0.12), pt, [10, 8.12, -8.1]), mesh(cab, gl), mesh(tube([[2.6, 8.2, -1.6], [5.0, 10.6, -1.65], [7.6, 12.1, -1.75], [11, 12.6, -1.8], [17, 12.4, -1.8]], 0.2, 60, 12), pt), mesh(box(0.35, 4.2, 0.2, 0.05), blk, [11.6, 10.3, -1.55]), mesh(box(22, 6, 6, 0.1), mat.matt("#0c0d0e"), [3, 5, -7.6]));
    // the hub: brake disc, studs, and what fits on it
    const disc = mat.steel("#a9aeb3", 0.32), hub = group(zc(1.75, 0.16, disc, [0, 0, -1.5], 64), zc(0.85, 0.5, mat.steel("#71767b", 0.5), [0, 0, -1.25], 48), zc(0.42, 0.3, mat.steel("#8b9095", 0.4), [0, 0, -0.9])); hub.add(mesh(box(0.9, 1.7, 0.6, 0.12), mat.paint("#b3271e"), [1.55, 0.2, -1.4]));
    for (let k = 0; k < 5; k++) { const a = D(k * 72); hub.add(zc(0.065, 0.95, mat.steel("#c3c7ca"), [BC * Math.sin(a), -BC * Math.cos(a), -0.75], 14)); } hub.position.set(0, RW, 0); L.add(hub);
    const old = wheelGeo(true), nuts = group(); for (let k = 0; k < 5; k++) { const a = D(k * 72); nuts.add(hexMesh(0.115, 0.26, mat.chrome(), [BC * Math.sin(a), 0.13, BC * Math.cos(a)]), mesh(new T.SphereGeometry(0.09, 16, 10), mat.chrome(), [BC * Math.sin(a), 0.26, BC * Math.cos(a)])); }
    L.add(old, nuts); const zn = -WW + 1.56 + 0.1, face = [90, 0, 0]; G.add(L);
    return { g: G, big: true, floor: "road", wall: "#c3ccd0", r: 8, h: 8, side: V(6.6, 0, 6.2), view: [-22, 13], body: L,
      parts: { body: part(L, { flat: at(0, -FLAT_BY, 0), down: at(0, 0, 0), up: at(0, 0.62, 0) }, "flat"), wheel: part(old, { on: at(0, RW, -WW + 0.1, face), off: at(-7.6, 0, 5.2, [0, 30, 0], { world: true }) }, "on"), nuts: { ...part(nuts, { tight: at(0, RW, zn, face), loose: at(0, RW, zn + 0.09, face), off: at(3.6, 0, 4.6, [0, 0, 0], { world: true }) }, "tight"), still: true } },
      nutAt: (k) => V(BC * Math.sin(D(k * 72)), 0.22, BC * Math.cos(D(k * 72))),
      anchors: { main: { p: V(0, RW, 0.2), part: "body", axis: V(0, 0, 1) }, wheel: { p: V(0, WW, 0), part: "wheel", pull: 2.4, grip: { type: "wide", r: 0.25, off: V(2.5, -1.7, -0.1), axis: V(-0.55, -0.8, 0), arm: V(0.9, -0.1, 0.8) }, grip2: { type: "wide", r: 0.25, off: V(-2.5, -1.7, -0.1), axis: V(0.55, -0.8, 0), arm: V(-0.9, -0.1, 0.8), isLeft: true } }, nuts: { p: V(0, 0.22, BC), part: "nuts" }, hub: { p: V(0, RW, -WW + 0.1), part: "body", axis: V(0, 0, 1) }, jackpoint: { p: V(5.6, 0, -0.75), axis: V(0, 1, 0) }, chock: { p: V(-3.1, 0, -0.9) } } };
  };

  // ---------------- a remote control lying on its face, and its batteries
  const cell = (c, tip2 = "#d9a441") => { const G = group(mesh(cyl(0.085, 0.085, 0.52, 32), mat.gloss(c), [0, 0.02, 0]), mesh(cyl(0.086, 0.086, 0.16, 32), mat.steel(tip2, 0.3), [0, 0.39, 0]), mesh(cyl(0.08, 0.08, 0.02), mat.steel(), [0, 0, 0]), mesh(cyl(0.032, 0.032, 0.035, 18), mat.steel(), [0, 0.55, 0])); const plus = phys({ color: "#ffffff", roughness: 0.6 }); for (const s of [1, -1]) G.add(mesh(box(0.07, 0.018, 0.006, 0.002), plus, [0, 0.3, s * 0.0855], [0, 0, 0], false), mesh(box(0.018, 0.07, 0.006, 0.002), plus, [0, 0.3, s * 0.0855], [0, 0, 0], false), mesh(box(0.006, 0.018, 0.07, 0.002), plus, [s * 0.0855, 0.3, 0], [0, 0, 0], false), mesh(box(0.006, 0.07, 0.018, 0.002), plus, [s * 0.0855, 0.3, 0], [0, 0, 0], false)); return G; };
  M.battery = (o) => ({ g: cell(o.color || "#22252a"), r: 0.14, h: 0.58, long: 0.62, tool: true, tip: V(), grip: { ...PINCH, ...ASIDE, p: V(0, 0.36, 0), r: 0.08 }, lay: { q: euler(90, 0, 0), y: 0.086 }, pin: V(0, 0.45, 0), anchors: { main: { p: V(0, 0.55, 0) } } });
  M.remote = () => {
    const b = mat.paint("#2a2c31", 0.55), in2 = mat.matt("#141518"), G = group(), h = 0.26, w = 0.58, z0 = 0.02, z1 = 0.9;
    G.add(mesh(box(w, h, 1.02, 0.07), b, [0, h / 2, -0.49]), mesh(box(w, h, 0.2, 0.07), b, [0, h / 2, 0.98]), mesh(box(w, 0.07, 1.0, 0.03), b, [0, 0.035, 0.45]));
    for (const s of [-1, 1]) G.add(mesh(box(0.08, h, 1.0, 0.03), b, [s * (w / 2 - 0.04), h / 2, 0.45])); G.add(mesh(box(w - 0.14, 0.012, 0.9, 0.004), in2, [0, 0.074, 0.46]), mesh(box(0.02, 0.07, 0.8, 0.005), b, [0, 0.1, 0.46]));
    const sg = (x, z, plus) => { const m = phys({ color: "#dfe3e6", roughness: 0.6 }); G.add(mesh(box(0.08, 0.004, 0.018, 0.001), m, [x, 0.0815, z], [0, 0, 0], false)); if (plus) G.add(mesh(box(0.018, 0.004, 0.08, 0.001), m, [x, 0.0815, z], [0, 0, 0], false)); }; const bx = 0.11; sg(-bx, 0.12, 1); sg(-bx, 0.8, 0); sg(bx, 0.12, 0); sg(bx, 0.8, 1);
    for (const [x, z] of [[-bx, z1 - 0.08], [bx, z0 + 0.08]]) for (let k = 0; k < 4; k++) G.add(torus(0.05 - k * 0.006, 0.007, mat.steel(), [x, 0.165, z + (z > 0.5 ? 1 : -1) * (0.03 - k * 0.018)], [0, 0, 0]));
    const cv = group(mesh(box(w - 0.02, 0.05, 0.94, 0.02), b, [0, 0, 0])); for (let k = 0; k < 4; k++) cv.add(mesh(box(0.2 - k * 0.03, 0.012, 0.02, 0.005), mat.rubber("#17181b"), [0, 0.027, 0.2 + k * 0.05]));
    const o1 = group(cell("#7d8288", "#8f949a")), o2 = group(cell("#7d8288", "#8f949a"));
    return { g: G, big: true, r: 0.9, h: 0.27, view: [-18, 50], parts: { cover: part(cv, { on: at(0, h - 0.015, 0.46), off: at(-0.95, 0.03, 0.4, [0, 14, 0]) }, "on"), old1: part(o1, { "in": at(-bx, 0.165, 0.74, [-90, 0, 0]), out: at(-0.95, 0.086, 1.75, [-90, 0, 20]) }, "in"), old2: part(o2, { "in": at(bx, 0.165, 0.18, [90, 0, 0]), out: at(0.7, 0.086, 1.3, [90, 0, -14]) }, "in") },
      anchors: { main: { p: V(0, 0.2, 0.45) }, cover: { p: V(0, 0.03, 0.3), part: "cover", axis: V(0, 0.35, 1), grip: { ...FLAT, type: "point", arm: V(0.35, 0.6, 0.9), axis: V(-1, 0, 0.1) } }, old: { p: V(0, 0.3, -0.05), part: "old2", axis: V(0, 0, -1), grip: { ...PINCH, ...ASIDE, r: 0.08 } }, old1: { p: V(0, 0.3, 0.05), part: "old1", axis: V(0, 0, 1), grip: { ...PINCH, ...ASIDE, r: 0.08 } }, bay1: { p: V(-bx, 0.165, 0.74), axis: V(0, 0, -1) }, bay2: { p: V(bx, 0.165, 0.18), axis: V(0, 0, 1) }, button: { p: V(0, 0.27, -0.5) } } };
  };
}
