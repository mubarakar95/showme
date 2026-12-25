// The things a tutorial is acted out with. Everything is built here from lathes, extrusions and painted textures,
// so there is nothing to download and nothing licensed. Units are 10 cm; y is up; a model stands on y = 0.
//
// A model gives: g (the group), r and h (its size on the worktop), big (gets a place of its own in front),
//   parts    {name: {o, states: {state: {p, r, hide}}, now}}: pieces that move between states (a cap on, or off)
//   anchors  {name: {p, axis, part, grip}}: where a step happens and which way it faces; "main" is the default
//   grip     how a hand holds it; tip, the point that touches the work; lay, how it lies when put down
//   area     {y, rx, rz}: where food or liquid sits; mouth: where it pours from
import * as T from "../vendor/three.bundle.js";
import { more } from "./models-more.js";
import { custom } from "./custom.js";
import { knots } from "./knot-models.js";

export const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
const UP = V(0, 1, 0), D = T.MathUtils.degToRad;
export const euler = (x, y, z) => new T.Quaternion().setFromEuler(new T.Euler(D(x), D(y), D(z)));
export function rng(seed = 1) { let s = seed * 7919 + 13; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }

// ------------------------------------------------------------ textures
const texCache = {};
export function canvasTex(key, w, h, draw, rx = 1, ry = 1, colour = true) {
  const k = `${key}/${rx}/${ry}`;
  if (texCache[k]) return texCache[k];
  const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h);
  const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8;
  if (colour) t.colorSpace = T.SRGBColorSpace;
  return (texCache[k] = t);
}
function grain(base, dark, seed, n = 240) {
  return (x, w, h) => {
    const r = rng(seed); x.fillStyle = base; x.fillRect(0, 0, w, h);
    for (let i = 0; i < n; i++) {
      const y = r() * h, a = 2 + r() * 9, f = 0.5 + r() * 1.5, ph = r() * 7;
      x.strokeStyle = dark; x.globalAlpha = 0.05 + r() * 0.16; x.lineWidth = 0.6 + r() * 2.2; x.beginPath();
      for (let u = 0; u <= w; u += 16) x.lineTo(u, y + a * Math.sin((u / w) * 6.283 * Math.round(f) + ph));
      x.stroke();
    }
    x.globalAlpha = 1;
  };
}
export const tex = {
  wood: (base = "#c08a52", dark = "#6e4320", rx = 1, ry = 1) => canvasTex("wood" + base, 512, 512, grain(base, dark, 5), rx, ry),
  stone: (rx, ry) => canvasTex("stone", 512, 512, (x, w, h) => {
    const r = rng(9); x.fillStyle = "#d9d5cd"; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 5200; i++) { const g = 120 + r() * 120; x.fillStyle = `rgba(${g},${g * 0.97},${g * 0.92},${0.15 + r() * 0.35})`; x.beginPath(); x.arc(r() * w, r() * h, 0.4 + r() * 1.8, 0, 7); x.fill(); }
  }, rx, ry),
  tiles: (rx, ry) => canvasTex("tiles", 512, 256, (x, w, h) => {
    x.fillStyle = "#c9c4b9"; x.fillRect(0, 0, w, h); const r = rng(3);
    for (const [ox, oy] of [[0, 0], [256, 0], [-128, 128], [128, 128], [384, 128]]) {
      const g = x.createLinearGradient(ox, oy, ox + 40, oy + 128), l = 232 + r() * 10;
      g.addColorStop(0, `rgb(${l + 8},${l + 6},${l})`); g.addColorStop(1, `rgb(${l - 4},${l - 6},${l - 13})`);
      x.fillStyle = g; x.beginPath(); x.roundRect(ox + 3, oy + 3, 250, 122, 5); x.fill();
    }
  }, rx, ry),
  weave: (base, line, rx = 4, ry = 4) => canvasTex("weave" + base + line, 128, 128, (x, w, h) => {
    x.fillStyle = base; x.fillRect(0, 0, w, h);
    for (let i = 0; i < w; i += 4) { x.fillStyle = i % 8 ? "rgba(255,255,255,.10)" : "rgba(0,0,0,.09)"; x.fillRect(i, 0, 2, h); x.fillRect(0, i, w, 2); }
    if (line) { x.fillStyle = line; x.fillRect(0, 48, w, 12); x.fillRect(48, 0, 12, h); }
  }, rx, ry),
  floor: (kind) => {
    if (kind === "wood") return phys({ map: tex.wood("#a9794a", "#5d3b1e"), roughness: 0.55, clearcoat: 0.2 });
    if (kind === "road") return phys({ map: canvasTex("road", 512, 512, (x, w, h) => { const r = rng(14); x.fillStyle = "#7d8083"; x.fillRect(0, 0, w, h); for (let i = 0; i < 9000; i++) { const g = 70 + r() * 110; x.fillStyle = `rgba(${g},${g},${g + 3},.5)`; x.fillRect(r() * w, r() * h, 1 + r() * 2.4, 1 + r() * 2.4); } }), roughness: 0.97 });
    return phys({ map: canvasTex("bathfloor", 512, 512, (x, w, h) => { const r = rng(15); x.fillStyle = "#8f979a"; x.fillRect(0, 0, w, h); for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const v = 190 + r() * 14; x.fillStyle = `rgb(${v},${v + 4},${v + 6})`; x.fillRect(i * 256 + 3, j * 256 + 3, 250, 250); for (let k = 0; k < 260; k++) { x.fillStyle = `rgba(255,255,255,${r() * 0.16})`; x.fillRect(i * 256 + 4 + r() * 246, j * 256 + 4 + r() * 246, 3 * r(), 3 * r()); } } }), roughness: 0.35, clearcoat: 0.3 });
  },
  soil: () => canvasTex("soil", 256, 256, (x, w, h) => {
    const r = rng(4); x.fillStyle = "#3a2617"; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 2600; i++) { const g = r(); x.fillStyle = `rgba(${40 + g * 70},${26 + g * 45},${14 + g * 28},.8)`; x.beginPath(); x.arc(r() * w, r() * h, 0.6 + r() * 3, 0, 7); x.fill(); }
  }),
};
function label(text, bg, fg, sub = "") {
  return canvasTex(`label${text}${bg}`, 1024, 256, (x, w, h) => {
    x.fillStyle = bg; x.fillRect(0, 0, w, h); x.fillStyle = fg; x.textAlign = "center"; x.textBaseline = "middle";
    x.fillRect(0, 14, w, 5); x.fillRect(0, h - 19, w, 5);
    for (const cx of [w * 0.25, w * 0.75]) {
      let s = 92; do { x.font = `700 ${s}px Georgia, serif`; s -= 4; } while (x.measureText(text).width > 440 && s > 24);
      x.fillText(text, cx, h / 2 - (sub ? 16 : 0));
      if (sub) { x.font = "500 34px Georgia, serif"; x.fillText(sub, cx, h / 2 + 56); }
    }
  });
}

// words on a plain ground, as large as fit, on two lines if that lets them be larger
function printed(text, bg, fg, ratio) {
  const w = 512, h = Math.round(clampN(w / ratio, 48, 1024));
  return canvasTex(`printed${text}|${bg}|${fg}|${h}`, w, h, (x) => {
    x.fillStyle = bg; x.fillRect(0, 0, w, h); x.fillStyle = fg; x.textAlign = "center"; x.textBaseline = "middle"; const all = text.split(" "), ways = [[text]];
    for (let i = 1; i < all.length; i++) ways.push([all.slice(0, i).join(" "), all.slice(i).join(" ")]);
    const size = (l) => { x.font = "700 100px Inter, Helvetica, Arial, sans-serif"; return Math.min(...l.map((t) => (w * 0.88 * 100) / Math.max(1, x.measureText(t).width)), (h * 0.8) / (l.length * 1.12)); };
    const best = ways.map((l) => [size(l), l]).sort((a, b) => b[0] - a[0])[0]; x.font = `700 ${best[0]}px Inter, Helvetica, Arial, sans-serif`;
    best[1].forEach((t, i) => x.fillText(t, w / 2, h / 2 + (i - (best[1].length - 1) / 2) * best[0] * 1.12 + best[0] * 0.04));
  });
}
const clampN = (x, a, b) => Math.min(b, Math.max(a, x || a));

// ------------------------------------------------------------ materials
const phys = (o) => new T.MeshPhysicalMaterial(o);
export const mat = {
  steel: (c = "#c4c8cc", r = 0.28) => phys({ color: c, metalness: 1, roughness: r }),
  chrome: () => phys({ color: "#e4e7ea", metalness: 1, roughness: 0.08 }),
  brass: () => phys({ color: "#c99a45", metalness: 1, roughness: 0.3 }),
  copper: () => phys({ color: "#c46f45", metalness: 1, roughness: 0.32 }),
  paint: (c, r = 0.45) => phys({ color: c, roughness: r, clearcoat: 0.25, clearcoatRoughness: 0.4 }),
  gloss: (c) => phys({ color: c, roughness: 0.22, clearcoat: 0.9, clearcoatRoughness: 0.12 }),
  matt: (c) => phys({ color: c, roughness: 0.92 }),
  rubber: (c = "#1c1c1e") => phys({ color: c, roughness: 0.78 }),
  wood: (base, dark, rx, ry) => phys({ map: tex.wood(base, dark, rx, ry), roughness: 0.6 }),
  printed: (text, bg, fg, ratio) => phys({ map: printed(text, bg, fg, ratio), roughness: 0.6 }),
  cloth: (base, line, rx, ry) => phys({ map: tex.weave(base, line, rx, ry), roughness: 0.95, side: T.DoubleSide, sheen: 0.3, sheenRoughness: 0.7 }),
  glass: (c = "#eef6f8", o = 0.2) => phys({ color: c, roughness: 0.04, metalness: 0, transparent: true, opacity: o, side: T.DoubleSide, depthWrite: false, clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.8 }),
  lit: (c) => phys({ color: "#0a0d12", emissive: c, emissiveIntensity: 0.4, roughness: 0.12, clearcoat: 1, clearcoatRoughness: 0.06 }),      // a screen that is on
  liquid: (c, o = 0.92) => phys({ color: c, roughness: 0.06, transparent: o < 1, opacity: o, clearcoat: 1, clearcoatRoughness: 0.05 }),
};

// ------------------------------------------------------------ building blocks
export function mesh(geo, m, p = [0, 0, 0], r = [0, 0, 0], shadow = true) {
  const o = new T.Mesh(geo, m); o.position.set(...p); o.rotation.set(D(r[0]), D(r[1]), D(r[2]));
  o.castShadow = shadow && !(m.transparent && m.opacity < 0.5); o.receiveShadow = true; return o;
}
const lathe = (pts, seg = 72) => new T.LatheGeometry(pts.map(([x, y]) => new T.Vector2(x, y)), seg);
const cyl = (r1, r2, h, s = 40) => new T.CylinderGeometry(r1, r2, h, s).translate(0, h / 2, 0);
const box = (w, h, d, r = 0.03, s = 4) => new T.RoundedBoxGeometry(w, h, d, s, Math.min(r, w / 2.01, h / 2.01, d / 2.01));
const tube = (pts, r, seg = 60, rs = 20) => new T.TubeGeometry(new T.CatmullRomCurve3(pts.map((p) => V(...p))), seg, r, rs);
function group(...os) { const g = new T.Group(); for (const o of os) if (o) g.add(o); return g; }
function shapeGeo(draw, depth, bevel = 0.02) {
  const s = new T.Shape(); draw(s);
  return new T.ExtrudeGeometry(s, { depth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 3, curveSegments: 28 });
}
function hex(r, h) { return new T.CylinderGeometry(r, r, h, 6).toNonIndexed(); }
function hexMesh(r, h, m, p) { const g = hex(r, h); g.computeVertexNormals(); return mesh(g, m, p); }
function hang(o, name) { const g = new T.Group(); g.name = name; g.add(o); return g; }

// a cap, handle or lid: a group that can be in one of several states
const part = (o, states, now) => ({ o, states, now });
const at = (x, y, z, r = [0, 0, 0], extra = {}) => ({ p: V(x, y, z), q: euler(...r), ...extra });

// grips (see hand.js): arm and axis in the scene's frame unless local
const ROUND = { type: "wide", arm: V(0.35, 0.05, 1), axis: V(0, 1, 0), local: true };
const OVER = (r) => ({ type: "claw", r, arm: V(0.25, 0.35, 1), axis: V(-1, 0.1, 0) });
const PINCH = { type: "pinch", r: 0.02, arm: V(0.3, 0.75, 0.75), axis: V(-1, 0, 0.1) };
const FLAT = { type: "flat", r: 0, arm: V(0.45, 0.25, 0.9), axis: V(0, 1, 0), local: true };
const HANDLE = (p, axis, r = 0.12) => ({ type: "power", p, axis, local: true, arm: V(0.75, 0.55, 0.65), r, skew: -32 });
const UPRIGHT = (p, r = 0.12) => ({ type: "power", p, axis: V(0, 1, 0), local: true, arm: V(0.4, 0.1, 1), r, skew: -10 });

// ------------------------------------------------------------ the models
const M = {};

M.tomato = M.round = (o) => {
  const c = o.color || "#cf2f25", red = /^#(c|d|e|f)/i.test(c) && parseInt(c.slice(3, 5), 16) < 110;
  const g = new T.SphereGeometry(0.42, 72, 48), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const v = V().fromBufferAttribute(p, i), a = Math.atan2(v.z, v.x), t = v.y / 0.42;
    const rib = 1 + 0.03 * Math.cos(a * 5) * (1 - Math.abs(t) * 0.4); v.x *= rib * 1.06; v.z *= rib * 1.06;
    v.y = v.y * 0.84 - 0.09 * Math.exp(-((1 - t) ** 2) * 22) - (t < 0 ? -0.03 * t * t : 0); p.setXYZ(i, v.x, v.y, v.z);
  }
  g.translate(0, 0.345, 0); g.computeVertexNormals();
  const body = mesh(g, phys({ color: c, roughness: 0.24, clearcoat: 0.8, clearcoatRoughness: 0.18, sheen: 0.2, sheenColor: new T.Color("#ff7a4d") }));
  const G = group(body), green = phys({ color: "#4d7a2c", roughness: 0.7, side: T.DoubleSide });
  if (o.plain) G.add(mesh(tube([[0, 0.6, 0], [0.01, 0.7, 0.01], [0.04, 0.77, 0.02]], 0.018, 10, 8), phys({ color: "#5b4027", roughness: 0.8 })));      // an apple or an onion has no green star
  else if (red) {
    for (let k = 0; k < 6; k++) G.add(mesh(tube([[0, 0.63, 0], [0.1, 0.66, 0], [0.2, 0.655, 0.02], [0.27, 0.6, 0.05]], 0.016, 14, 6), green, [0, 0, 0], [0, k * 60 + 10, 0]));
    G.add(mesh(tube([[0, 0.61, 0], [0.01, 0.72, 0.01], [0.05, 0.8, 0.02]], 0.026, 10, 8), green));
  }
  return { g: G, r: 0.45, h: 0.72, body, grip: { ...OVER(0.3), p: V(0, 0.36, 0) }, tip: V(0, 0.02, 0), anchors: { main: { p: V(0, 0.68, 0) }, side: { p: V(0, 0.5, 0.36) } }, food: "round" };
};

M.bread = (o) => {
  const face = (s) => { s.moveTo(-0.5, -0.45); s.lineTo(0.5, -0.45); s.quadraticCurveTo(0.58, -0.45, 0.57, -0.36); s.lineTo(0.54, 0.15); s.bezierCurveTo(0.72, 0.42, 0.45, 0.58, 0.2, 0.52); s.quadraticCurveTo(0, 0.6, -0.2, 0.52); s.bezierCurveTo(-0.45, 0.58, -0.72, 0.42, -0.54, 0.15); s.lineTo(-0.57, -0.36); s.quadraticCurveTo(-0.58, -0.45, -0.5, -0.45); };
  const crumb = canvasTex("crumb", 256, 256, (x, w, h) => { const r = rng(8); x.fillStyle = "#f3e2bf"; x.fillRect(0, 0, w, h); for (let i = 0; i < 900; i++) { x.fillStyle = `rgba(190,150,90,${0.1 + r() * 0.3})`; x.beginPath(); x.ellipse(r() * w, r() * h, 1 + r() * 4, 1 + r() * 2.4, r() * 3, 0, 7); x.fill(); } });
  const mk = () => { const g = shapeGeo(face, 0.1, 0.03); g.rotateX(-Math.PI / 2); g.translate(0, 0.03, 0); return mesh(g, [phys({ map: crumb, roughness: 0.95 }), phys({ color: o.color || "#a8662c", roughness: 0.85 })]); };
  const a = mk(), b = mk(); b.position.set(0.1, 0.17, 0.06); b.rotation.y = 0.18;
  return { g: group(a, b), r: 0.6, h: 0.34, slices: [a, b], grip: { ...OVER(0.12), p: V(0, 0.2, 0.1) }, tip: V(), anchors: { main: { p: V(0, 0.33, 0) } }, food: "bread" };
};

M.egg = () => {
  const half = (from) => {
    const g = new T.SphereGeometry(0.22, 40, 32, from, Math.PI), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const y = p.getY(i) / 0.22, k = 1 - 0.12 * y; p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); p.setY(i, p.getY(i) * 1.3); }
    g.translate(0, 0.285, 0); g.computeVertexNormals(); const m = phys({ color: "#d8a47c", roughness: 0.55, side: T.DoubleSide }); return mesh(g, m);
  };
  const L = group(half(Math.PI * 1.5)), R = group(half(Math.PI * 0.5)), sl = group(L), sr = group(R);       // split on the x = 0 plane
  const wg = new T.SphereGeometry(0.205, 40, 32), wp = wg.attributes.position; for (let i = 0; i < wp.count; i++) { const k = 1 - 0.12 * (wp.getY(i) / 0.205); wp.setXYZ(i, wp.getX(i) * k, wp.getY(i) * 1.3, wp.getZ(i) * k); } wg.translate(0, 0.285, 0); wg.computeVertexNormals();
  const white = group(mesh(wg, phys({ color: "#fbf8f1", roughness: 0.32, clearcoat: 0.4 })));
  return { g: group(sl, sr, white), halves: [L, R], r: 0.25, h: 0.57, grip: { ...OVER(0.16), p: V(0, 0.28, 0) }, tip: V(), food: "egg",
    parts: { shell: part(sl, { on: at(0, 0, 0), off: at(0.02, -0.1, -0.62, [0, 180, 0]) }, "on"), shell2: part(sr, { on: at(0, 0, 0), off: at(0.02, -0.2, 0.62, [0, 0, 0]) }, "on"), white: part(white, { raw: at(0, 0, 0, [0, 0, 0], { hide: true }), cooked: at(0, 0, 0) }, "raw") },
    anchors: { main: { p: V(0, 0.5, 0) }, shell: { p: V(-0.22, 0.28, 0), part: "shell", axis: V(-1, 0, 0), grip: PINCH } } };
};
M.ginger = () => {
  const m = phys({ color: "#c79a62", roughness: 0.8 }), G = group();
  for (const [x, y, z, a, b, r] of [[0, 0.16, 0, 0.42, 0.17, 10], [0.34, 0.17, 0.1, 0.22, 0.14, 50], [-0.3, 0.16, 0.12, 0.24, 0.14, -40], [0.05, 0.19, -0.2, 0.2, 0.13, 80]]) { const e = mesh(new T.SphereGeometry(1, 28, 20), m, [x, y, z], [0, r, 0]); e.scale.set(a, b, b); G.add(e); }
  return { g: G, r: 0.5, h: 0.35, grip: { ...OVER(0.14), p: V(0, 0.16, 0) }, anchors: { main: { p: V(0, 0.3, 0) } }, food: "root" };
};
M.faucet = () => {
  const ch = mat.chrome(), lev = group(mesh(new T.CapsuleGeometry(0.06, 0.6, 8, 20), ch, [0.4, 0.14, 0], [0, 0, -68]), mesh(cyl(0.13, 0.13, 0.2), ch, [0.08, -0.02, 0], [0, 0, -90]));
  const G = group(mesh(lathe([[0, 0], [0.3, 0], [0.3, 0.05], [0.2, 0.1], [0.19, 0.95], [0, 0.95]]), ch), mesh(tube([[0, 0.9, 0], [0, 2.3, 0], [0, 2.85, 0.45], [0, 2.75, 1.15], [0, 2.2, 1.4], [0, 1.95, 1.42]], 0.12, 90, 24), ch), mesh(cyl(0.14, 0.14, 0.16), mat.rubber("#2a2a2c"), [0, 1.82, 1.42]), lev);
  return { g: G, r: 0.4, h: 2.9, spout: V(0, 1.8, 1.42), parts: { water: part(group(), { off: at(0, 0, 0), run: at(0, 0, 0) }, "off"), lever: part(lev, { off: at(0.12, 0.6, 0), on: at(0.12, 0.6, 0, [0, 0, 30]) }, "off") }, anchors: { main: { p: V(0, 1.8, 1.42) } } };
};
M.bottle = (o) => {
  const c = o.color || "#b99a2e", oil = !/^#f/i.test(c);
  const prof = [[0, 0], [0.31, 0], [0.34, 0.04], [0.34, 1.35], [0.31, 1.52], [0.16, 1.75], [0.12, 1.9], [0.12, 2.2]];
  const inner = [[0, 0.04], [0.3, 0.04], [0.3, 1.3], [0.27, 1.44], [0, 1.44]];
  const G = group();
  if (oil) G.add(mesh(lathe(inner), mat.liquid(c, 0.93)), mesh(lathe(prof), mat.glass("#cfd9a0", 0.28)));
  else G.add(mesh(lathe(prof), mat.gloss(c)));
  G.add(mesh(cyl(0.135, 0.135, 0.2), oil ? mat.matt("#2c3a22") : mat.gloss("#2f6db5"), [0, 2.16, 0]));
  G.add(mesh(new T.CylinderGeometry(0.348, 0.348, 0.72, 64, 1, true).rotateY(-Math.PI / 2).translate(0, 0.72, 0), phys({ map: label(o.name || "Oil", oil ? "#efe6cb" : "#ffffff", oil ? "#4a5a24" : "#2f6db5"), roughness: 0.8 })));
  return { g: G, r: 0.36, h: 2.36, grip: { ...ROUND, r: 0.34, p: V(0, 0.95, 0) }, mouth: V(0, 2.36, 0), anchors: { main: { p: V(0, 2.3, 0) } }, liquid: c };
};

function jarLike(o, lid, glass) {
  const c = o.color || "#8a5a30", G = group();
  G.add(mesh(lathe([[0, 0], [0.33, 0], [0.37, 0.04], [0.37, 0.8], [0.33, 0.92], [0.33, 1.0]]), glass ? mat.glass() : mat.gloss(c)));
  if (glass) G.add(mesh(lathe([[0, 0.05], [0.33, 0.05], [0.33, 0.68], [0.2, 0.74], [0, 0.72]]), mat.matt(c)));
  G.add(mesh(cyl(0.35, 0.35, 0.16), lid, [0, 0.96, 0]));
  G.add(mesh(new T.CylinderGeometry(0.378, 0.378, 0.42, 64, 1, true).rotateY(-Math.PI / 2).translate(0, 0.42, 0), phys({ map: label(o.name || "Jar", "#f4efe2", "#3b332a"), roughness: 0.85 })));
  return { g: G, r: 0.4, h: 1.12, grip: { ...ROUND, r: 0.37, p: V(0, 0.5, 0) }, mouth: V(0, 1.12, 0), anchors: { main: { p: V(0, 1.12, 0) } } };
}
M.jar = (o) => jarLike(o, mat.steel("#b8b8b8", 0.35), true);
M.shaker = (o) => {
  const c = o.color || "#ffffff", dark = parseInt(c.slice(1, 3), 16) < 100, G = group();
  G.add(mesh(lathe([[0, 0], [0.2, 0], [0.23, 0.03], [0.21, 0.72], [0.2, 0.78]]), mat.glass()));
  G.add(mesh(lathe([[0, 0.04], [0.195, 0.04], [0.185, 0.55], [0, 0.57]]), mat.matt(c)));
  G.add(mesh(lathe([[0.22, 0.74], [0.225, 0.86], [0.19, 0.97], [0.1, 1.02], [0, 1.03]]), mat.steel()));
  for (let k = 0; k < 7; k++) G.add(mesh(new T.SphereGeometry(0.014, 8, 6), mat.matt("#222"), k ? [0.08 * Math.cos(k * 1.05), 1.02, 0.08 * Math.sin(k * 1.05)] : [0, 1.032, 0], [0, 0, 0], false));
  G.add(mesh(new T.CylinderGeometry(0.226, 0.232, 0.26, 48, 1, true).rotateY(-Math.PI / 2).translate(0, 0.3, 0), phys({ map: label(o.name || "Salt", dark ? "#2b2b2b" : "#ffffff", dark ? "#ffffff" : "#333333"), roughness: 0.8 })));
  return { g: G, r: 0.25, h: 1.03, grip: { ...ROUND, type: "wide", r: 0.22, p: V(0, 0.42, 0) }, mouth: V(0, 1.03, 0), anchors: { main: { p: V(0, 1.03, 0) } } };
};
M.bag = (o) => {
  const c = o.color || "#f0e2b0", s = new T.PlaneGeometry(1.3, 1.7, 24, 30), mk = (sg) => {
    const g = s.clone(), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { const x = p.getX(i) / 0.65, y = p.getY(i) / 0.85, f = Math.max(0, 1 - x * x) ** 0.5 * Math.max(0, 1 - Math.abs(y) ** 4) ** 0.6; p.setZ(i, sg * (0.26 * f * (1 - 0.35 * y) + 0.012 * Math.sin(x * 9 + y * 4) * f)); }
    g.translate(0, 0.85, 0); g.computeVertexNormals(); return g;
  };
  const front = phys({ map: canvasTex("bag" + o.name + c, 512, 668, (x, w, h) => {
    x.fillStyle = c; x.fillRect(0, 0, w, h); x.fillStyle = "#2f6b46"; x.fillRect(0, 90, w, 190); x.fillStyle = "#fff"; x.textAlign = "center";
    let z = 84; do { x.font = `700 ${z}px Georgia, serif`; z -= 4; } while (x.measureText(o.name).width > 440); x.fillText(o.name, w / 2, 212);
    x.fillStyle = "rgba(0,0,0,.12)"; x.fillRect(0, 0, w, 34); }), roughness: 0.42, clearcoat: 0.4, side: T.DoubleSide });
  return { g: group(mesh(mk(1), front), mesh(mk(-1), front)), r: 0.66, h: 1.7, grip: { ...ROUND, r: 0.3, p: V(0.18, 0.75, 0) }, mouth: V(0, 1.68, 0), anchors: { main: { p: V(0, 1.6, 0) } } };
};
M.box = (o) => ({ g: group(mesh(box(0.9, 0.36, 0.62, 0.03), mat.paint(o.color || "#b8452f", 0.7), [0, 0.18, 0]), mesh(new T.PlaneGeometry(0.8, 0.3), phys({ map: label(o.name || "Kit", "#f6f1e4", "#3b332a"), roughness: 0.8 }), [0, 0.365, 0], [-90, 0, 0])), r: 0.6, h: 0.37, grip: { ...OVER(0.18), p: V(0, 0.2, 0.1) }, anchors: { main: { p: V(0, 0.37, 0) } } });
M.block = (o) => ({ g: group(mesh(box(0.8, 0.5, 0.6, 0.06), mat.paint(o.color || "#8d97a8"), [0, 0.25, 0])), r: 0.5, h: 0.5, grip: { ...OVER(0.25), p: V(0, 0.28, 0) }, anchors: { main: { p: V(0, 0.5, 0) } } });

// ---------------- tableware and kitchen
M.plate = (o) => ({ g: group(mesh(lathe([[0, 0.05], [0.7, 0.05], [0.74, 0], [0.82, 0], [0.86, 0.06], [1.32, 0.2], [1.36, 0.235], [1.33, 0.255], [0.88, 0.13], [0.8, 0.09], [0, 0.085]], 96), mat.gloss(o.color || "#f4f1ea"))), big: true, r: 1.4, h: 0.26, area: { y: 0.09, rx: 0.78, rz: 0.78 }, grip: { ...OVER(0.1), p: V(0.9, 0.1, 0.6) }, anchors: { main: { p: V(0, 0.1, 0) }, bed: { p: V(-0.28, 0.3, 0.1), axis: V(1, 0, 0) } } });
M.bowl = (o) => ({ g: group(mesh(lathe([[0, 0.04], [0.42, 0.04], [0.44, 0], [0.5, 0], [0.54, 0.05], [0.9, 0.36], [1.1, 0.85], [1.12, 0.9], [1.07, 0.9], [1.03, 0.82], [0.84, 0.42], [0.5, 0.12], [0, 0.1]], 96), mat.gloss(o.color || "#dfe7ea")), /water/i.test(o.name) && mesh(new T.CircleGeometry(1.0, 64), mat.liquid("#9fc9d8", 0.72), [0, 0.74, 0], [-90, 0, 0], false)), big: true, r: 1.15, h: 0.9, area: { y: 0.6, rx: 0.92, rz: 0.92, low: 0.13, foot: 0.5 }, grip: { ...ROUND, r: 0.6, p: V(0.5, 0.5, 0) }, mouth: V(-1.1, 0.9, 0), anchors: { main: { p: V(0, 0.72, 0) }, bed: { p: V(-0.28, 0.42, 0.1), axis: V(1, 0, 0) } } });
M.board = (o) => {
  const g = shapeGeo((s) => { const w = 1.75, h = 1.1, r = 0.16; s.moveTo(-w + r, -h); s.lineTo(w - r, -h); s.quadraticCurveTo(w, -h, w, -h + r); s.lineTo(w, h - r); s.quadraticCurveTo(w, h, w - r, h); s.lineTo(-w + r, h); s.quadraticCurveTo(-w, h, -w, h - r); s.lineTo(-w, -h + r); s.quadraticCurveTo(-w, -h, -w + r, -h); const c = new T.Path(); c.absellipse(1.45, 0.78, 0.13, 0.13, 0, Math.PI * 2); s.holes.push(c); }, 0.14, 0.03);
  g.rotateX(-Math.PI / 2); g.translate(0, 0.03, 0);
  const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 0.3, uv.getY(i) * 0.3);
  return { g: group(mesh(g, mat.wood(o.color || "#c4925a", "#7a4c26"))), big: true, r: 1.8, h: 0.2, area: { y: 0.2, rx: 1.0, rz: 0.45 }, grip: { type: "power", p: V(1.62, 0.1, 0.25), axis: V(0, 0, -1), local: true, arm: V(0.9, 0.25, 0.4), r: 0.1 }, mouth: V(-1.75, 0.2, 0), anchors: { main: { p: V(-0.1, 0.2, 0.05) } } };
};
M.pan = (o) => {
  const G = group(mesh(lathe([[0, 0.02], [0.92, 0.02], [0.98, 0], [1.04, 0.05], [1.06, 0.14], [1.08, 0.98], [1.11, 1.03], [1.08, 1.06], [1.04, 1.02], [1.02, 0.14], [0.96, 0.07], [0, 0.07]], 96), mat.steel(o.color && !/^#4/i.test(o.color) ? o.color : "#b4b8bc", 0.24)));
  G.add(mesh(box(1.7, 0.1, 0.2, 0.05), mat.rubber("#222326"), [2.0, 0.93, 0]), mesh(box(0.3, 0.07, 0.22, 0.03), mat.steel(), [1.17, 0.93, 0]));
  return { g: G, big: true, r: 1.1, h: 1.06, area: { y: 0.42, rx: 0.98, rz: 0.98, low: 0.09 }, grip: HANDLE(V(2.15, 0.93, 0), V(-1, 0, 0), 0.09), mouth: V(-1.05, 1.05, 0), anchors: { main: { p: V(0, 0.45, 0) }, bed: { p: V(-0.28, 0.3, 0.1), axis: V(1, 0, 0) } }, yaw: -62 };
};
M.fryingpan = () => {
  const G = group(mesh(lathe([[0, 0], [0.95, 0], [1.02, 0.03], [1.28, 0.38], [1.31, 0.4], [1.29, 0.43], [1.24, 0.4], [0.98, 0.075], [0, 0.06]], 96), phys({ color: "#2b2c2f", roughness: 0.42, metalness: 0.35 })));
  G.add(mesh(box(1.75, 0.11, 0.22, 0.05), mat.rubber("#1b1b1d"), [2.25, 0.46, 0], [0, 0, 6]));
  return { g: G, big: true, r: 1.3, h: 0.43, area: { y: 0.09, rx: 0.9, rz: 0.9, low: 0.07 }, grip: HANDLE(V(2.3, 0.47, 0), V(-1, 0, 0), 0.1), mouth: V(-1.25, 0.42, 0), anchors: { main: { p: V(0, 0.08, 0) } }, yaw: -62 };
};
M.pot = (o) => { const m = M.pan(o); m.anchors.main.p.y = 0.5; return m; };
M.cup = (o) => ({ g: group(mesh(lathe([[0, 0.05], [0.26, 0.05], [0.28, 0], [0.33, 0.02], [0.4, 0.2], [0.42, 0.85], [0.41, 0.88], [0.38, 0.85], [0.36, 0.2], [0.28, 0.1], [0, 0.09]], 72), mat.gloss(o.color || "#e9e2d3")), mesh(tube([[0.4, 0.7, 0], [0.62, 0.7, 0], [0.7, 0.5, 0], [0.6, 0.28, 0], [0.38, 0.24, 0]], 0.05, 40, 14), mat.gloss(o.color || "#e9e2d3"))), r: 0.55, h: 0.88, area: { y: 0.66, rx: 0.37, rz: 0.37, low: 0.12 }, grip: { ...ROUND, r: 0.4, p: V(0, 0.45, 0) }, mouth: V(-0.4, 0.88, 0), anchors: { main: { p: V(0, 0.75, 0) } } });
M.jug = (o) => {
  const pts = [[0, 0], [0.48, 0], [0.54, 0.05], [0.56, 0.6], [0.5, 1.25], [0.54, 1.55]], g = lathe(pts, 72), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) if (p.getY(i) > 1.4 && p.getX(i) < -0.4) p.setX(i, p.getX(i) - 0.16);
  g.computeVertexNormals();
  return { ...(o.empty && { area: { y: 1.25, low: 0.06, rx: 0.47, rz: 0.47, deep: true } }), g: group(o.empty ? group() : mesh(lathe([[0, 0.05], [0.49, 0.05], [0.51, 0.6], [0.465, 1.1], [0, 1.1]]), mat.liquid("#a9d3e3", 0.55)), mesh(g, mat.glass("#e3f2f6", 0.26)), mesh(tube([[0.5, 1.3, 0], [0.85, 1.32, 0], [0.98, 0.95, 0], [0.86, 0.5, 0], [0.53, 0.42, 0]], 0.065, 44, 14), mat.glass("#cfe6ee", 0.5))), r: 0.7, h: 1.55, grip: { type: "power", p: V(0.95, 0.9, 0), axis: V(0, 1, 0), local: true, arm: V(0.6, 0.1, 0.9), r: 0.08 }, mouth: V(-0.68, 1.55, 0), anchors: { main: { p: V(0, 1.4, 0) } }, liquid: "#a9d3e3" };
};
M.kettle = (o) => {
  const m = mat.steel(o.color || "#c9ccd0", 0.16);
  return { g: group(mesh(lathe([[0, 0], [0.72, 0], [0.8, 0.08], [0.78, 0.4], [0.6, 0.95], [0.44, 1.12], [0, 1.16]], 80), m), mesh(cyl(0.12, 0.09, 0.14), mat.rubber(), [0, 1.16, 0]), mesh(tube([[-0.68, 0.55, 0], [-1.0, 0.75, 0], [-1.12, 1.05, 0], [-1.28, 1.2, 0]], 0.09, 40, 16), m), mesh(tube([[0.5, 1.06, 0], [0.85, 1.3, 0], [1.15, 1.05, 0], [1.1, 0.6, 0], [0.92, 0.35, 0]], 0.085, 44, 14), mat.rubber("#242527"))), r: 1.05, h: 1.3, grip: { type: "power", p: V(1.13, 0.85, 0), axis: V(0, 1, 0), local: true, arm: V(0.6, 0.1, 0.9), r: 0.09 }, mouth: V(-1.31, 1.22, 0), anchors: { main: { p: V(0, 1.2, 0) } }, liquid: "#c5dde6" };
};
M.press = () => {
  const st = mat.chrome(), body = group(mesh(lathe([[0, 0.12], [0.44, 0.12], [0.46, 0.16], [0.46, 1.5], [0.49, 1.56]], 72), mat.glass("#eaf4f6", 0.2)));
  for (const y of [0.1, 0.62, 1.3]) body.add(mesh(new T.TorusGeometry(0.485, 0.025, 12, 72), st, [0, y, 0], [90, 0, 0]));
  for (let k = 0; k < 4; k++) body.add(mesh(cyl(0.025, 0.025, 1.34, 12), st, [0.49 * Math.cos(k * 1.571 + 0.78), 0, 0.49 * Math.sin(k * 1.571 + 0.78)]));
  body.add(mesh(tube([[0.48, 1.25, 0], [0.86, 1.25, 0], [0.92, 0.75, 0], [0.8, 0.45, 0], [0.48, 0.45, 0]], 0.065, 40, 14), mat.rubber("#1d1d1f")));
  const lid = group(mesh(lathe([[0.52, 0], [0.53, 0.06], [0.4, 0.17], [0, 0.2]]), st));
  const plunger = group(mesh(cyl(0.022, 0.022, 1.5, 12), st), mesh(new T.SphereGeometry(0.11, 24, 18), mat.rubber(), [0, 1.55, 0]), mesh(cyl(0.43, 0.43, 0.05), mat.steel("#a9adb2", 0.5), [0, -0.02, 0]));
  const lidAll = group(lid); lid.add(plunger); plunger.position.y = 0.02 - 0.2;
  const G = group(body, lidAll);
  return { g: G, r: 0.95, h: 1.6, big: true, area: { y: 1.05, rx: 0.44, rz: 0.44, low: 0.18, deep: true }, grip: { type: "power", p: V(0.9, 0.85, 0), axis: V(0, 1, 0), local: true, arm: V(0.6, 0.1, 0.9), r: 0.08 }, mouth: V(-0.5, 1.56, 0),
    parts: { lid: part(lidAll, { off: at(1.75, 0.02, -0.3, [0, 0, 0]), on: at(0, 1.55, 0) }, "off"), plunger: part(plunger, { up: at(0, -0.18, 0), down: at(0, -1.22, 0) }, "up") },
    anchors: { main: { p: V(0, 1.55, 0) }, lid: { p: V(0, 0.2, 0), part: "lid", grip: { ...OVER(0.12), arm: V(0.2, 0.3, 1) } }, plunger: { p: V(0, 1.62, 0), part: "plunger", grip: { ...FLAT, type: "press" } } } };
};
M.spoon = (o) => {
  const m = mat.wood("#b98250", "#6e4320"), b = mesh(new T.SphereGeometry(0.2, 32, 20), m, [0, 0.24, 0]); b.scale.set(0.95, 1.35, 0.32);
  return { g: group(b, mesh(cyl(0.05, 0.065, 2.0, 20), m, [0, 0.42, 0])), r: 0.3, h: 2.4, tool: true, tip: V(0, 0, 0), tilt: 24, grip: { ...UPRIGHT(V(0, 1.75, 0), 0.06), type: "power" }, lay: { q: euler(90, 0, 0), y: 0.08 }, anchors: { main: { p: V() } } };
};
M.towel = (o) => {
  const g = new T.PlaneGeometry(1.5, 1.2, 48, 40), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i); p.setZ(i, 0.115 + 0.045 * Math.sin(x * 4 + y * 2.6) + 0.04 * Math.sin(y * 5.2 - x * 1.7) + 0.02 * Math.sin(x * 11)); p.setX(i, x * (1 + 0.05 * Math.sin(y * 4))); }
  g.rotateX(-Math.PI / 2); g.computeVertexNormals(); const paper = /paper/i.test(o.name || "");
  const c = paper ? "#f6f4ef" : o.color || "#7fa3bf"; const m = mesh(g, mat.cloth(c, paper ? "" : "rgba(255,255,255,.55)", 5, 4));
  return { g: group(m), r: 0.8, h: 0.14, tip: V(), grip: { ...FLAT, p: V(0, 0.12, 0.1) }, anchors: { main: { p: V(0, 0.1, 0) } }, cloth: true };
};
M.knife = () => {
  const blade = shapeGeo((s) => { s.moveTo(0, 0); s.lineTo(1.7, 0); s.lineTo(1.7, 0.36); s.lineTo(0.55, 0.36); s.quadraticCurveTo(-0.35, 0.33, -0.62, 0.02); s.quadraticCurveTo(-0.3, 0, 0, 0); }, 0.012, 0.004); blade.translate(-0.35, 0, -0.01);
  const h = mat.rubber("#1f2023");
  return { g: group(mesh(blade, mat.steel("#d8dbde", 0.16)), mesh(box(1.15, 0.26, 0.17, 0.07), h, [1.95, 0.25, 0]), mesh(box(0.1, 0.34, 0.15, 0.03), mat.steel(), [1.38, 0.2, 0]), ...[1.65, 1.95, 2.25].map((x) => mesh(new T.CylinderGeometry(0.03, 0.03, 0.178, 14), mat.steel(), [x, 0.26, 0], [90, 0, 0]))), r: 0.4, h: 0.4, tool: true, long: 2.9, tip: V(0.45, 0, 0), useYaw: -72, grip: HANDLE(V(1.85, 0.25, 0), V(-1, 0, 0), 0.11), lay: { q: euler(0, -80, 0).multiply(euler(90, 0, 0)), y: 0.09 }, anchors: { main: { p: V() } } };
};
M.stove = () => {
  const G = group(mesh(box(5.4, 0.1, 3.6, 0.05), phys({ color: "#101114", roughness: 0.07, clearcoat: 1, clearcoatRoughness: 0.03 }), [0, 0.02, 0]), mesh(box(5.5, 0.06, 3.7, 0.03), mat.steel("#a9adb1"), [0, 0.0, 0])), hot = phys({ color: "#2a0703", emissive: "#ff3a0a", emissiveIntensity: 0, roughness: 0.4 });
  for (const x of [-1.35, 1.35]) for (const r of [1.0, 0.68, 0.36]) G.add(mesh(new T.TorusGeometry(r, 0.02, 8, 80), x < 0 ? hot : mat.matt("#3c3e44"), [x, 0.072, -0.1], [90, 0, 0], false));
  const glow = mesh(new T.CircleGeometry(1.05, 64), hot, [-1.35, 0.0725, -0.1], [-90, 0, 0], false); G.add(glow);
  return { g: G, big: true, r: 2.8, h: 0.08, hot, anchors: { main: { p: V(-1.35, 0.08, -0.1) } }, flush: true };
};
M.sink = () => {
  const W = 2.1, Z = 1.55, d = 1.45, st = mat.steel("#c2c6ca", 0.3), G = group(), r = 0.35;
  const loop = (w, z, k) => { const a = []; for (let i = 0; i < 64; i++) { const t = (i / 64) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), n = 7; a.push(V(w * Math.sign(c) * Math.abs(c) ** (2 / n), k, z * Math.sign(s) * Math.abs(s) ** (2 / n))); } return a; };
  const rings = [loop(W + 0.22, Z + 0.22, 0.03), loop(W + 0.2, Z + 0.2, 0.06), loop(W + 0.02, Z + 0.02, 0.05), loop(W, Z, 0.0), loop(W - 0.06, Z - 0.06, -d * 0.5), loop(W - 0.12, Z - 0.12, -d + 0.22), loop(W - 0.3, Z - 0.3, -d + 0.03), loop(W - 0.8, Z - 0.7, -d), loop(0.3, 0.3, -d - 0.03)];
  const pos = [], idx = []; rings.forEach((R) => R.forEach((v) => pos.push(v.x, v.y, v.z)));
  for (let a = 0; a < rings.length - 1; a++) for (let i = 0; i < 64; i++) { const j = (i + 1) % 64, A = a * 64; idx.push(A + i, A + j, A + 64 + i, A + j, A + 64 + j, A + 64 + i); }
  const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); st.side = T.DoubleSide; G.add(mesh(g, st));
  G.add(mesh(new T.TorusGeometry(0.3, 0.04, 12, 48), mat.chrome(), [0, -d - 0.01, 0], [90, 0, 0]), mesh(new T.CircleGeometry(0.29, 40), mat.matt("#121314"), [0, -d - 0.02, 0], [-90, 0, 0]));
  for (let k = -2; k <= 2; k++) G.add(mesh(box(0.03, 0.03, 0.54 - Math.abs(k) * 0.09, 0.01), mat.chrome(), [k * 0.1, -d, 0]));
  G.add(mesh(new T.CircleGeometry(0.12, 24), mat.matt("#17181a"), [0, -0.38, -Z + 0.045], [4, 0, 0], false), mesh(new T.TorusGeometry(0.14, 0.03, 10, 30), mat.chrome(), [0, -0.38, -Z + 0.05], [4, 0, 0]));
  const edge = new T.Shape(loop(W - 0.07, Z - 0.07, 0).map((v) => new T.Vector2(v.x, v.z))), water = mesh(new T.ShapeGeometry(edge), mat.liquid("#8fb3bb", 0.62), [0, -0.72, 0], [-90, 0, 0], false);
  return { g: G, big: true, r: 2.4, h: 0.06, hole: { x: W + 0.1, z: Z + 0.1 }, parts: { water: part(group(water), { none: at(0, -0.6, 0, [0, 0, 0], { hide: true }), standing: at(0, 0, 0), drained: at(0, -0.66, 0, [0, 0, 0], { hide: true, s: 0.72 }) }, "none") },
    anchors: { main: { p: V(0, -0.25, 0) }, plug: { p: V(0, -d, 0) }, overflow: { p: V(0, -0.38, -Z + 0.07), axis: V(0, 0, 1) }, deck: { p: V(0, 0.05, -Z - 0.55) }, stream: { p: V(0, 0.35, -0.55) }, bottom: { p: V(0, -d + 0.05, 0.05) } } };
};

// A pillar tap that comes apart: cap, screw, handle, headgear and washer. "off" pieces lie on the worktop.
M.tap = () => {
  const ch = mat.chrome(), G = group();
  G.add(mesh(lathe([[0, 0], [0.42, 0], [0.42, 0.05], [0.3, 0.12], [0.26, 0.2], [0.27, 1.02], [0.33, 1.1], [0.33, 1.28], [0.2, 1.28], [0.2, 0.9], [0, 0.9]]), ch));
  G.add(mesh(tube([[0, 0.78, 0.18], [0, 0.98, 0.5], [0, 1.06, 0.95], [0, 0.98, 1.35], [0, 0.72, 1.5]], 0.155, 60, 28), ch), mesh(new T.TorusGeometry(0.15, 0.03, 12, 36), ch, [0, 0.7, 1.505], [78, 0, 0]));
  const br = mat.brass(), washer = group(mesh(lathe([[0.045, 0], [0.14, 0], [0.15, 0.015], [0.15, 0.06], [0.14, 0.075], [0.045, 0.075], [0.045, 0]]), mat.rubber("#151517")), mesh(new T.TorusGeometry(0.1, 0.012, 8, 24), mat.matt("#4a4036"), [0, 0.001, 0], [90, 0, 0]));
  const head = group(mesh(cyl(0.18, 0.18, 0.34, 40), br, [0, -0.34, 0]), hexMesh(0.33, 0.2, br, [0, 0.1, 0]), mesh(cyl(0.2, 0.17, 0.2, 32), br, [0, 0.2, 0]), mesh(cyl(0.075, 0.075, 0.42, 20), br, [0, 0.38, 0]), mesh(cyl(0.05, 0.05, 0.12, 16), br, [0, -0.46, 0]));
  for (let k = 0; k < 5; k++) head.add(mesh(new T.TorusGeometry(0.18, 0.012, 6, 40), br, [0, -0.06 - k * 0.055, 0], [90, 0, 0]));
  const fresh = group(mesh(lathe([[0.045, 0], [0.14, 0], [0.15, 0.015], [0.15, 0.06], [0.14, 0.075], [0.045, 0.075], [0.045, 0]]), mat.rubber("#1c1c1e"))); head.add(washer, fresh);
  const handle = group(mesh(lathe([[0.16, 0], [0.25, 0.02], [0.27, 0.12], [0.24, 0.3], [0.2, 0.33], [0.16, 0.33]]), ch));
  for (let k = 0; k < 4; k++) { const a = k * 90 + 45; handle.add(mesh(new T.CapsuleGeometry(0.085, 0.34, 8, 20), ch, [0.42 * Math.cos(D(a)), 0.17, -0.42 * Math.sin(D(a))], [0, 0, 90]).rotateOnWorldAxis(UP, D(a))); }
  const cap = group(mesh(lathe([[0, 0], [0.17, 0], [0.175, 0.03], [0.14, 0.07], [0, 0.085]]), ch), mesh(new T.CircleGeometry(0.1, 32), mat.gloss("#c62f2f"), [0, 0.087, 0], [-90, 0, 0], false));
  const screw = group(mesh(lathe([[0, 0], [0.09, 0], [0.1, 0.03], [0.07, 0.06], [0, 0.065]]), mat.steel()), mesh(box(0.15, 0.02, 0.025, 0.004), mat.matt("#26282b"), [0, 0.06, 0]), mesh(cyl(0.035, 0.035, 0.25, 12), mat.steel(), [0, -0.25, 0]));
  G.add(head, handle, cap, screw);
  const drop = mesh(new T.SphereGeometry(0.05, 16, 12), mat.liquid("#bfe0ea", 0.85));
  return { g: G, r: 0.6, h: 2.1, drop, spout: V(0, 0.66, 1.52), parts: {
    cap: part(cap, { on: at(0, 1.98, 0), off: at(1.75, 0.0, 0.3) }, "on"),
    screw: part(screw, { on: at(0, 1.9, 0), off: at(2.15, 0.1, 0.32, [0, 0, 78]) }, "on"),
    handle: part(handle, { on: at(0, 1.66, 0), off: at(2.35, 0, -0.55, [0, 20, 0]) }, "on"),
    headgear: part(head, { on: at(0, 1.28, 0), out: at(1.0, 0.2, -0.1, [0, 0, 112]) }, "on"),
    washer: part(washer, { old: at(0, -0.535, 0), gone: at(1.3, 0.01, 0.3, [0, 0, 0], { world: true }), hidden: at(0, -0.535, 0, [0, 0, 0], { hide: true }) }, "old"), fresh: part(fresh, { no: at(0, -0.535, 0, [0, 0, 0], { hide: true }), yes: at(0, -0.535, 0) }, "no"),
    water: part(group(), { drip: at(0, 0, 0), off: at(0, 0, 0), run: at(0, 0, 0) }, "drip") },
    anchors: { main: { p: V(0, 0.17, 0), part: "handle", grip: { ...OVER(0.2), arm: V(1, 0.42, 0.55), axis: V(-0.3, 0.1, 1), p: V(0, 0.0, 0) } }, handle: { p: V(0, 0.17, 0), part: "handle", grip: { ...OVER(0.2), arm: V(1, 0.42, 0.55), axis: V(-0.3, 0.1, 1) } }, cap: { p: V(0.14, 0.02, 0.05), part: "cap", axis: V(0.75, 0.6, 0.3) }, screw: { p: V(0, 0.06, 0), part: "screw" }, headgear: { p: V(0, 0.1, 0), part: "headgear" }, washer: { p: V(0, 0.04, 0), part: "washer", axis: V(0, -1, 0), grip: PINCH }, stem: { p: V(0, -0.5, 0), part: "headgear", axis: V(0, -1, 0) }, spout: { p: V(0, 0.66, 1.52), axis: V(0, 0.3, 1) } } };
};
M.valve = () => {
  const cu = mat.copper(), br = mat.brass(), G = group(mesh(box(4.4, 3.6, 0.1, 0.02), mat.paint("#e9e4da", 0.8), [0, 1.8, -0.8]), mesh(box(4.4, 0.1, 2.4, 0.02), mat.wood("#cdb491", "#94734a", 1, 1), [0, 0.02, 0.35]));
  for (const s of [-1, 1]) G.add(mesh(box(0.1, 3.6, 2.4, 0.02), mat.paint("#dcd6ca", 0.8), [s * 2.2, 1.8, 0.35]));
  G.add(mesh(cyl(0.15, 0.15, 3.7), cu, [0, 0.0, 0]), mesh(cyl(0.2, 0.2, 0.9), br, [0, 1.35, 0]), hexMesh(0.29, 0.26, br, [0, 1.42, 0]), hexMesh(0.29, 0.26, br, [0, 2.18, 0]), mesh(cyl(0.2, 0.2, 0.2, 32), br, [0, 1.8, 0.05], [90, 0, 0]));
  G.add(mesh(tube([[-1.4, 0.1, -0.3], [-1.4, 1.5, -0.3], [-1.3, 3.6, -0.3]], 0.15, 30, 16), mat.steel("#d7d9da", 0.4)));
  const slot = group(mesh(new T.CylinderGeometry(0.16, 0.16, 0.08, 32), mat.steel("#b9bcc0"), [0, 0, 0], [90, 0, 0]), mesh(box(0.05, 0.26, 0.05, 0.01), mat.matt("#1a1a1a"), [0, 0, 0.025]));
  G.add(slot);
  return { g: G, big: true, r: 2.3, h: 3.6, parts: { slot: part(slot, { on: at(0, 1.8, 0.28), off: at(0, 1.8, 0.28, [0, 0, -90]) }, "on") }, anchors: { main: { p: V(0, 0, 0.05), part: "slot", axis: V(0, 0, 1), fixed: true, grip: PINCH }, slot: { p: V(0, 0, 0.05), part: "slot", axis: V(0, 0, 1), fixed: true } }, view: [-30, 16, 2.3] };
};

// ---------------- tools: the tip that touches the work is at the origin, the tool rises along +y
M.screwdriver = (o) => ({ g: group(mesh(cyl(0.045, 0.045, 0.85, 20), mat.steel("#cfd2d6", 0.18), [0, 0.12, 0]), mesh(box(0.13, 0.2, 0.03, 0.01), mat.steel(), [0, 0.09, 0]), mesh(lathe([[0, 0], [0.09, 0], [0.12, 0.08], [0.17, 0.2], [0.18, 0.8], [0.15, 0.95], [0.08, 1.02], [0, 1.03]], 24), mat.gloss(o.color || "#c9302c"), [0, 0.92, 0])), r: 0.3, h: 1.95, long: 1.95, tool: true, tip: V(), grip: UPRIGHT(V(0, 1.42, 0), 0.17), lay: { q: euler(90, 0, 0), y: 0.18 }, anchors: { main: { p: V() } } });
M.wrench = (o) => {
  const jaw = shapeGeo((s) => { s.moveTo(-0.52, 0.36); s.lineTo(-0.2, 0.36); s.lineTo(0.18, 0.3); s.lineTo(0.18, -0.3); s.lineTo(-0.4, -0.3); s.lineTo(-0.44, -0.52); s.quadraticCurveTo(0.3, -0.75, 0.62, -0.2); s.lineTo(2.8, -0.15); s.quadraticCurveTo(3.02, 0, 2.8, 0.15); s.lineTo(0.62, 0.2); s.quadraticCurveTo(0.35, 0.7, -0.4, 0.64); s.closePath(); const c = new T.Path(); c.absellipse(2.72, 0, 0.07, 0.07, 0, Math.PI * 2); s.holes.push(c); }, 0.1, 0.025);
  jaw.rotateX(-Math.PI / 2); jaw.translate(0, 0.03, 0);
  return { g: group(mesh(jaw, mat.steel("#b9bdc2", 0.3)), mesh(cyl(0.1, 0.1, 0.22, 24), mat.steel("#8d9196", 0.45), [0.42, -0.02, 0.05])), r: 0.5, h: 0.16, long: 3.3, tool: true, tip: V(0, 0.08, 0), useYaw: -52, grip: HANDLE(V(2.05, 0.08, 0), V(-1, 0, 0), 0.12), lay: { q: euler(0, -80, 0), y: 0.03 }, anchors: { main: { p: V() } } };
};
M.hammer = () => ({ g: group(mesh(cyl(0.16, 0.14, 0.55, 32), mat.steel("#9ea3a8", 0.3)), mesh(box(0.24, 0.4, 0.26, 0.05), mat.steel("#9ea3a8", 0.35), [0, 0.7, 0]), mesh(box(0.2, 0.55, 0.12, 0.05), mat.steel("#9ea3a8", 0.35), [0, 1.1, 0.05], [14, 0, 0]), mesh(cyl(0.085, 0.12, 2.5, 24), mat.wood("#cfa066", "#84552a"), [0, 0.7, 0], [90, 0, 0])), r: 0.3, h: 1.4, long: 2.7, tool: true, tip: V(), grip: HANDLE(V(0, 0.7, 1.95), V(0, 0, -1), 0.12), lay: { q: euler(0, 0, 90), y: 0.16 }, anchors: { main: { p: V() } }, swing: V(0, 0.7, 2.3) });
M.nail = () => ({ g: group(mesh(cyl(0.036, 0.036, 0.5, 16), mat.steel("#8d9196"), [0, 0.0, 0]), mesh(cyl(0.1, 0.1, 0.03, 24), mat.steel("#a7abb0"), [0, 0.5, 0]), mesh(new T.ConeGeometry(0.036, 0.09, 16), mat.steel("#a7abb0"), [0, -0.03, 0], [180, 0, 0])), r: 0.1, h: 0.55, tool: true, tip: V(0, -0.06, 0), grip: { ...PINCH, p: V(0, 0.28, 0) }, lay: { q: euler(0, 0, 90), y: 0.055 }, anchors: { main: { p: V(0, 0.52, 0) } } });
M.pencil = () => ({ g: group(mesh(hexG(0.045, 1.5), mat.gloss("#e0a52a"), [0, 0.95, 0]), mesh(new T.ConeGeometry(0.046, 0.2, 6), mat.wood("#e2bd8c", "#a9814f"), [0, 0.1, 0], [180, 0, 0]), mesh(new T.ConeGeometry(0.014, 0.06, 8), mat.matt("#222"), [0, 0.03, 0], [180, 0, 0], false), mesh(cyl(0.05, 0.05, 0.12), mat.steel(), [0, 1.68, 0]), mesh(cyl(0.045, 0.045, 0.1), mat.matt("#d88"), [0, 1.8, 0])), r: 0.1, h: 1.9, long: 1.9, tool: true, tip: V(), tilt: 30, grip: { ...PINCH, p: V(0, 0.6, 0) }, lay: { q: euler(90, 0, 0), y: 0.05 }, anchors: { main: { p: V() } } });
function hexG(r, h) { const g = hex(r, h); g.computeVertexNormals(); return g; }
M.plunger = (o) => ({ g: group(mesh(lathe([[0.62, 0], [0.66, 0.04], [0.66, 0.16], [0.56, 0.42], [0.3, 0.6], [0.16, 0.68], [0.14, 0.82], [0, 0.82]]), mat.rubber(o.color || "#a63a28")), mesh(cyl(0.1, 0.1, 3.4, 24), mat.wood("#d2ab74", "#8c6135"), [0, 0.72, 0])), r: 0.7, h: 4.1, tool: true, stand: true, tip: V(), grip: UPRIGHT(V(0, 2.5, 0), 0.1), grip2: { ...UPRIGHT(V(0, 1.7, 0), 0.1), arm: V(-0.4, 0.1, 1) }, anchors: { main: { p: V(0, 0.8, 0) } } });
M.sandpaper = () => ({ g: group(mesh(box(1.0, 0.42, 0.62, 0.06), mat.matt("#c9a26a"), [0, 0.24, 0]), mesh(box(1.02, 0.05, 0.64, 0.01), phys({ map: canvasTex("grit", 128, 128, (x, w, h) => { const r = rng(2); x.fillStyle = "#8a5a34"; x.fillRect(0, 0, w, h); for (let i = 0; i < 2600; i++) { x.fillStyle = r() > 0.5 ? "rgba(40,20,8,.5)" : "rgba(240,200,150,.4)"; x.fillRect(r() * w, r() * h, 1.4, 1.4); } }), roughness: 1 }), [0, 0.02, 0])), r: 0.6, h: 0.45, tool: true, tip: V(), grip: { type: "claw", r: 0.12, p: V(0, 0.3, 0), arm: V(0.35, 0.3, 1), axis: V(-1, 0, 0.2) }, anchors: { main: { p: V(0, 0.45, 0) } } });
M.lever = (o) => { const f = () => { const g = shapeGeo((s) => { s.moveTo(-0.11, 0.1); s.quadraticCurveTo(-0.1, -0.02, 0, -0.02); s.quadraticCurveTo(0.1, -0.02, 0.11, 0.1); s.lineTo(0.13, 1.1); s.quadraticCurveTo(0.12, 1.24, 0, 1.24); s.quadraticCurveTo(-0.12, 1.24, -0.13, 1.1); s.closePath(); }, 0.07, 0.025); return mesh(g, mat.gloss(o.color || "#2f62c4")); }; const a = f(), b = f(); b.position.set(0.34, 0, 0.01); b.rotation.z = -0.06; return { g: group(a, b), r: 0.4, h: 1.25, long: 1.3, tool: true, tip: V(0, 0, 0.03), tilt: 40, grip: { ...PINCH, type: "power", p: V(0.02, 0.85, 0.03), axis: V(0, 1, 0), local: true, r: 0.05, arm: V(0.4, 0.2, 1) }, lay: { q: euler(90, 0, 0), y: 0.02 }, anchors: { main: { p: V() } } }; };
M.washer = M.ring = (o) => ({ g: group(mesh(lathe([[0.045, 0], [0.14, 0], [0.15, 0.015], [0.15, 0.06], [0.14, 0.075], [0.045, 0.075], [0.045, 0]]), mat.rubber(o.color || "#1c1c1e"))), r: 0.2, h: 0.08, tool: true, tip: V(0, 0.04, 0), grip: { ...PINCH, p: V(0, 0.04, 0) }, anchors: { main: { p: V(0, 0.07, 0) } } });
M.scraper = (o) => {
  const m = { g: group(mesh(shapeGeo((s) => { s.moveTo(-0.42, 0); s.lineTo(0.42, 0); s.lineTo(0.16, 0.95); s.lineTo(-0.16, 0.95); s.closePath(); }, 0.015, 0.004), mat.steel("#cdd0d4", 0.2)), mesh(lathe([[0, 0], [0.12, 0], [0.14, 0.1], [0.13, 0.7], [0.17, 1.05], [0.1, 1.15], [0, 1.16]]), mat.gloss(o.color || "#c9302c"), [0, 0.9, 0])), r: 0.45, h: 2, long: 2, tool: true, tip: V(0, 0, 0), tilt: 34, grip: { ...UPRIGHT(V(0, 1.35, 0), 0.13) }, lay: { q: euler(90, 0, 0), y: 0.14 }, anchors: { main: { p: V() } } };
  const dab = mesh(new T.SphereGeometry(0.24, 24, 16), mat.matt("#f4f1ea"), [0, 0.16, -0.06]); dab.scale.set(1.3, 0.8, 0.42); const d = group(dab); m.g.add(d);
  m.parts = { filler: part(d, { no: at(0, 0, 0, [0, 0, 0], { hide: true }), yes: at(0, 0, 0) }, "no") }; return m;
};
M.brush = (o) => ({ g: group(mesh(box(0.66, 0.6, 0.18, 0.04), phys({ map: canvasTex("bristle", 128, 128, (x, w, h) => { const r = rng(6); x.fillStyle = "#d9c19a"; x.fillRect(0, 0, w, h); for (let i = 0; i < 300; i++) { x.fillStyle = `rgba(90,60,30,${r() * 0.35})`; x.fillRect(r() * w, 0, 1.2, h); } }), roughness: 0.9 }), [0, 0.3, 0]), mesh(box(0.7, 0.28, 0.22, 0.03), mat.steel("#c0c3c7", 0.3), [0, 0.7, 0]), mesh(lathe([[0.24, 0], [0.24, 0.15], [0.12, 0.5], [0.1, 0.8], [0.14, 1.15], [0.08, 1.3], [0, 1.31]]), mat.wood("#b77a43", "#5f3718"), [0, 0.8, 0])), r: 0.4, h: 2.1, long: 2.1, tool: true, tip: V(0, 0.02, 0), tilt: 24, grip: UPRIGHT(V(0, 1.45, 0), 0.12), lay: { q: euler(90, 0, 0), y: 0.12 }, anchors: { main: { p: V() } } });
M.trowel = () => { const g = new T.SphereGeometry(0.4, 32, 20, 0, Math.PI, 0.25, Math.PI * 0.72), m = mat.steel("#a9adb1", 0.35); m.side = T.DoubleSide; g.scale(0.8, 1.6, 0.55); g.translate(0, 0.62, -0.1); const s = mesh(new T.SphereGeometry(0.3, 24, 16), phys({ map: tex.soil(), roughness: 1 }), [0, 0.6, 0.0]); s.scale.set(0.85, 1.45, 0.5); return { g: group(mesh(g, m), s, mesh(cyl(0.05, 0.05, 0.5), m, [0, 1.1, 0]), mesh(cyl(0.13, 0.15, 1.0), mat.wood("#b77a43", "#5f3718"), [0, 1.5, 0])), r: 0.4, h: 2.5, long: 2.5, tool: true, tip: V(0, 0.1, 0), tilt: 60, load: s, grip: UPRIGHT(V(0, 2.0, 0), 0.14), lay: { q: euler(90, 0, 0), y: 0.15 }, mouth: V(0, 0.1, 0), anchors: { main: { p: V() } } }; };
M.tub = (o) => ({ g: group(mesh(lathe([[0, 0], [0.55, 0], [0.58, 0.04], [0.64, 0.8], [0.67, 0.84], [0.63, 0.86], [0.6, 0.8]]), mat.gloss(o.color || "#f2f2f0")), mesh(new T.CircleGeometry(0.6, 48), mat.matt(o.fill || "#f4f1ea"), [0, 0.74, 0], [-90, 0, 0]), mesh(new T.CylinderGeometry(0.62, 0.598, 0.42, 64, 1, true).rotateY(-Math.PI / 2).translate(0, 0.4, 0), phys({ map: label(o.name || "Filler", "#2f62c4", "#ffffff"), roughness: 0.6 }))), r: 0.7, h: 0.86, grip: { ...ROUND, r: 0.55, p: V(0, 0.45, 0) }, anchors: { main: { p: V(0, 0.76, 0) } } });

// ---------------- the bike wheel: tyre, tube and rim come apart
M.wheel = () => {
  const R = 3.0, G = group(), al = mat.steel("#c3c7cb", 0.22), rim = group();
  rim.add(mesh(lathe([[R - 0.2, -0.13], [R - 0.05, -0.15], [R + 0.02, -0.12], [R - 0.06, -0.06], [R - 0.06, 0.06], [R + 0.02, 0.12], [R - 0.05, 0.15], [R - 0.2, 0.13], [R - 0.2, -0.13]], 128), al));
  rim.add(mesh(new T.CylinderGeometry(0.16, 0.16, 0.7, 32), al), mesh(new T.CylinderGeometry(0.27, 0.27, 0.05, 32), al, [0, 0.27, 0]), mesh(new T.CylinderGeometry(0.27, 0.27, 0.05, 32), al, [0, -0.27, 0]), mesh(new T.CylinderGeometry(0.05, 0.05, 1.0, 16), mat.steel("#888")));
  const sp = new T.CylinderGeometry(0.011, 0.011, 1, 6), im = new T.InstancedMesh(sp, al, 32), m4 = new T.Matrix4();
  for (let k = 0; k < 32; k++) { const a = (k / 32) * Math.PI * 2, b = a + (k % 4 < 2 ? 0.5 : -0.5), h = k % 2 ? 0.27 : -0.27, p = V(0.25 * Math.cos(b), h, 0.25 * Math.sin(b)), q = V((R - 0.2) * Math.cos(a), 0, (R - 0.2) * Math.sin(a)), d = q.clone().sub(p); m4.compose(p.clone().add(q).multiplyScalar(0.5), new T.Quaternion().setFromUnitVectors(UP, d.clone().normalize()), V(1, d.length(), 1)); im.setMatrixAt(k, m4); }
  im.castShadow = true; rim.add(im);
  const tread = canvasTex("tread", 64, 256, (x, w, h) => { x.fillStyle = "#808080"; x.fillRect(0, 0, w, h); x.fillStyle = "#202020"; for (let y = 0; y < h; y += 32) { x.beginPath(); x.moveTo(0, y); x.lineTo(w, y + 16); x.lineTo(w, y + 22); x.lineTo(0, y + 6); x.fill(); } }, 90, 2, false);
  const tyre = group(mesh(new T.TorusGeometry(R + 0.13, 0.25, 24, 140), phys({ color: "#222225", roughness: 0.82, bumpMap: tread, bumpScale: 1.5 }), [0, 0, 0], [90, 0, 0]), mesh(new T.TorusGeometry(R + 0.13, 0.253, 6, 140, Math.PI * 2), phys({ color: "#7d6a4f", roughness: 0.8, visible: false }), [0, 0, 0], [90, 0, 0], false));
  const thorn = group(mesh(new T.ConeGeometry(0.05, 0.3, 10), mat.gloss("#7a3b1c"), [0, 0.1, 0]));
  G.add(rim, tyre, thorn); const y = 0.3, a = D(62), vx = (R - 0.2) * Math.cos(a), vz = (R - 0.2) * Math.sin(a);
  G.add(mesh(new T.CylinderGeometry(0.035, 0.035, 0.5, 12), mat.brass(), [vx * 0.93, y, vz * 0.93], [0, -62, 90])); rim.position.y = y;
  const front = V((R + 0.05) * Math.cos(D(80)), y + 0.2, (R + 0.05) * Math.sin(D(80)));
  return { g: G, big: true, r: 3.4, h: 0.6, parts: { tyre: part(tyre, { on: at(0, y, 0), loose: at(0, y + 0.42, 0.1, [-5, 0, 0]), flat: at(0, y - 0.03, 0) }, "flat"), thorn: part(thorn, { in: at(front.x + 0.25, y + 0.62, front.z - 0.05, [30, 0, 0]), out: at(1.6, 0.1, 4.0, [0, 0, 88]), hidden: at(front.x + 0.25, y + 0.5, front.z - 0.05, [30, 0, 0], { hide: true }) }, "hidden") },
    anchors: { main: { p: front, grip: { ...FLAT } }, edge: { p: front, axis: V(0, 0.8, 0.6), grip: FLAT }, valve: { p: V(vx * 0.86, y + 0.02, vz * 0.86), axis: V(-0.3, 0.9, -0.3), grip: PINCH }, inside: { p: V(0, y, 0) }, thorn: { p: V(0, 0.2, 0), part: "thorn", grip: PINCH }, tyre: { p: front, grip: FLAT } } };
};
M.tube = () => { const m = phys({ color: "#2b2b30", roughness: 0.5, clearcoat: 0.2 }); const g = new T.TorusGeometry(1, 0.11, 20, 140); g.rotateX(Math.PI / 2); const pos = g.attributes.position; for (let i = 0; i < pos.count; i++) { const a = Math.atan2(pos.getZ(i), pos.getX(i)), k = 1 + 0.07 * Math.sin(a * 2 + 1) + 0.04 * Math.sin(a * 3); pos.setX(i, pos.getX(i) * k * 1.7); pos.setZ(i, pos.getZ(i) * k * 1.35); } g.computeVertexNormals();
  const t = group(mesh(g, m)), vs = mesh(cyl(0.04, 0.04, 0.4, 12), mat.brass(), [-1.35, 0.1, 0.62], [0, 0, 0]);
  const hole = group(mesh(new T.CircleGeometry(0.035, 16), mat.matt("#000"), [0, 0.115, 0], [-90, 0, 0], false)), scuff = group(mesh(new T.CircleGeometry(0.16, 28), mat.matt("#6d6d72"), [0, 0.118, 0], [-90, 0, 0], false)), glue = group(mesh(new T.CircleGeometry(0.17, 28), mat.liquid("#d9cfae", 0.8), [0, 0.121, 0], [-90, 0, 0], false)), patch = group(mesh(lathe([[0, 0.128], [0.12, 0.128], [0.15, 0.12], [0.15, 0.11]]), mat.rubber("#101012")), mesh(new T.TorusGeometry(0.145, 0.012, 6, 32), mat.matt("#d2691e"), [0, 0.12, 0], [90, 0, 0], false));
  const x = 0.35, z = 1.335, spot = group(hole, scuff, glue, patch); t.add(vs, spot); spot.position.set(x, 0, z);
  const st = (d) => ({ yes: at(0, 0, 0), no: at(0, 0, 0, [0, 0, 0], { hide: true }) });
  return { g: t, big: true, r: 2.0, h: 0.25, parts: { hole: part(hole, st(), "yes"), scuff: part(scuff, st(), "no"), glue: part(glue, st(), "no"), patch: part(patch, st(), "no"), air: part(group(), { flat: at(0, 0, 0), firm: at(0, 0, 0) }, "flat") }, pin: V(1.45, 0.1, -0.75), grip: { ...OVER(0.12), p: V(x + 0.7, 0.08, z - 0.05) }, tip: V(x, 0, z), anchors: { main: { p: V(x, 0.12, z) }, hole: { p: V(x, 0.12, z), grip: { ...FLAT, type: "point" } }, valve: { p: V(-1.35, 0.45, 0.62), grip: PINCH } } }; };
M.patch = (o) => ({ g: group(mesh(lathe([[0, 0.05], [0.13, 0.05], [0.16, 0.02], [0.16, 0]]), mat.rubber("#101012")), mesh(new T.TorusGeometry(0.15, 0.014, 6, 32), mat.matt("#d2691e"), [0, 0.02, 0], [90, 0, 0], false)), r: 0.2, h: 0.06, tool: true, tip: V(0, 0, 0), grip: { ...PINCH, p: V(0, 0.05, 0) }, anchors: { main: { p: V(0, 0.05, 0) } } });
M.glue = (o) => ({ g: group(mesh(cyl(0.03, 0.09, 0.22, 20), mat.gloss("#222"), [0, 0, 0]), mesh(lathe([[0.1, 0.2], [0.19, 0.3], [0.2, 1.0]], 40), mat.gloss(o.color || "#d8b22a")), mesh(box(0.44, 0.12, 0.05, 0.02), mat.gloss(o.color || "#d8b22a"), [0, 1.05, 0])), r: 0.25, h: 1.1, long: 1.1, tool: true, tip: V(), tilt: 32, grip: { ...PINCH, type: "wide", r: 0.16, p: V(0, 0.65, 0), axis: V(0, 1, 0), local: true, arm: V(0.4, 0.2, 1) }, lay: { q: euler(90, 0, 0), y: 0.2 }, anchors: { main: { p: V() } } });
M.pump = (o) => {
  const c = mat.gloss(o.color || "#2f8f5b"), st = mat.steel("#c9ccd0", 0.18), rod = group(mesh(cyl(0.045, 0.045, 2.4, 16), st, [0, -2.2, 0]), mesh(new T.CapsuleGeometry(0.12, 1.3, 10, 24), mat.wood("#a56b38", "#5b3415"), [0, 0.22, 0], [0, 0, 90]));
  const G = group(mesh(box(1.5, 0.12, 0.5, 0.05), mat.rubber("#232427"), [0, 0.06, 0]), mesh(cyl(0.17, 0.17, 2.7), c, [0, 0.1, 0]), mesh(cyl(0.2, 0.2, 0.16), mat.rubber(), [0, 2.75, 0]), mesh(new T.CylinderGeometry(0.28, 0.28, 0.14, 36), st, [0, 0.42, 0.2], [90, 0, 0]), mesh(new T.CircleGeometry(0.23, 36), mat.matt("#fbfaf5"), [0, 0.42, 0.275], [0, 0, 0], false), mesh(box(0.02, 0.18, 0.01, 0.004), mat.matt("#c22"), [0.03, 0.48, 0.28], [0, 0, -25], false), rod);
  return { g: G, r: 0.85, h: 3.1, stand: true, big: true, parts: { rod: part(rod, { down: at(0, 2.9, 0), up: at(0, 4.2, 0) }, "down") }, hose: V(0, 0.3, 0.12), anchors: { main: { p: V(0, 0.22, 0), part: "rod" }, rod: { p: V(0.42, 0.22, 0), part: "rod", grip: { type: "power", r: 0.12, axis: V(-1, 0, 0), arm: V(0.2, 0.6, 1) } } } };
};

// ---------------- lamp, picture, plant
M.lamp = () => {
  const br = mat.brass(), G = group(mesh(lathe([[0, 0], [0.75, 0], [0.8, 0.05], [0.72, 0.13], [0.2, 0.2], [0.09, 0.3], [0.08, 1.8], [0.13, 1.86], [0, 1.88]]), br), mesh(lathe([[0.12, 1.84], [0.2, 1.88], [0.2, 2.2], [0.16, 2.2], [0.16, 1.95], [0, 1.95]]), mat.matt("#efe9dc")), mesh(lathe([[0.163, 1.97], [0.163, 2.19]]), br));
  G.add(mesh(tube([[0, 0.06, -0.7], [0.4, 0.05, -1.0], [1.2, 0.05, -0.9], [1.9, 0.05, -1.3]], 0.04, 60, 10), mat.matt("#3b342b")));
  const sw = group(mesh(box(0.2, 0.09, 0.12, 0.03), mat.matt("#2b2723"))); G.add(sw);
  const bulb = bulbGeo(), light = new T.PointLight("#ffd9a0", 0, 14, 1.4); light.position.y = 0.55; bulb.g.add(light); G.add(bulb.g);
  return { g: G, big: true, r: 1.4, h: 3.3, glow: { m: bulb.m, f: bulb.f, light }, parts: { bulb: part(bulb.g, { old: at(0, 2.02, 0), out: at(-1.75, 0.3, 0.3, [0, 0, 80]), none: at(0, 2.02, 0, [0, 0, 0], { hide: true }), "new": at(0, 2.02, 0) }, "old"), power: part(group(), { on: at(0, 0, 0), off: at(0, 0, 0) }, "off"), "switch": part(sw, { off: at(0.95, 0.07, 0.35), on: at(0.95, 0.045, 0.35, [0, 0, 8]) }, "off") },
    anchors: { main: { p: V(0, 2.1, 0) }, bulb: { p: V(0, 0.62, 0), part: "bulb", grip: { ...OVER(0.26), arm: V(0.3, 0.7, 0.9) } }, socket: { p: V(0, 2.02, 0) }, "switch": { p: V(0, 0.06, 0), part: "switch", grip: { ...PINCH, type: "point", arm: V(0.5, 0.65, 0.8) } } } };
};
function bulbGeo(old = false) {
  const m = phys({ color: old ? "#b9b2a3" : "#fffdf6", roughness: 0.35, emissive: "#ffcf87", emissiveIntensity: 0, clearcoat: 0.8 }), th = mat.steel("#c0b48c", 0.35), g = group(mesh(lathe([[0.13, 0.22], [0.15, 0.3], [0.27, 0.55], [0.3, 0.74], [0.25, 0.92], [0.12, 1.04], [0, 1.06]], 56), m), mesh(cyl(0.13, 0.13, 0.22, 32), th, [0, 0.02, 0]), mesh(cyl(0.05, 0.04, 0.05), mat.rubber(), [0, -0.03, 0]));
  for (let k = 0; k < 4; k++) g.add(mesh(new T.TorusGeometry(0.132, 0.014, 6, 36), th, [0, 0.05 + k * 0.05, 0], [90, 0, 0]));
  return { g, m };
}
M.bulb = () => { const b = bulbGeo(); return { g: b.g, glass: b.m, r: 0.32, h: 1.06, tip: V(), grip: { ...OVER(0.26), arm: V(0.3, 0.7, 0.9), p: V(0, 0.62, 0) }, lay: { q: euler(0, 0, 100), y: 0.3 }, anchors: { main: { p: V(0, 1.0, 0) } } }; };
M.outlet = () => {
  const G = group(mesh(box(1.1, 1.1, 0.12, 0.08), mat.gloss("#fafaf7"), [0, 1.65, 0.04]));
  for (const [x, y, w, h] of [[0, 1.82, 0.09, 0.2], [-0.2, 1.5, 0.18, 0.08], [0.2, 1.5, 0.18, 0.08]]) G.add(mesh(box(w, h, 0.02, 0.005), mat.matt("#222"), [x, y, 0.1], [0, 0, 0], false));
  const plug = group(mesh(box(0.72, 0.72, 0.4, 0.12), mat.gloss("#f2f0ea"), [0, 0, 0.26]), mesh(box(0.07, 0.16, 0.22, 0.01), mat.brass(), [0, 0.17, 0]), mesh(box(0.15, 0.07, 0.2, 0.01), mat.brass(), [-0.2, -0.15, 0]), mesh(box(0.15, 0.07, 0.2, 0.01), mat.brass(), [0.2, -0.15, 0]), mesh(tube([[0, -0.3, 0.3], [0, -0.6, 0.35], [0.1, -1.0, 0.5], [0.3, -1.3, 0.7]], 0.045, 30, 10), mat.matt("#3b342b"))); G.add(plug);
  return { g: G, big: true, back: true, wall: "#cfd8d6", skirting: true, r: 1.9, h: 3, view: [-26, 14, 1.9], parts: { plug: part(plug, { "in": at(0, 1.65, 0.14), out: at(0.25, 1.35, 1.3, [0, 12, 0]) }, "in") }, anchors: { main: { p: V(0, 0, 0.3), part: "plug", axis: V(0, 0, 1), grip: { type: "claw", r: 0.26, axis: V(-0.3, 0.9, 0), arm: V(0.5, 0.1, 1) } }, plug: { p: V(0, 0, 0.3), part: "plug", axis: V(0, 0, 1), grip: { type: "claw", r: 0.26, axis: V(-0.3, 0.9, 0), arm: V(0.5, 0.1, 1) } } } };
};
M.wall = (o) => {
  const c = o.color || "#b9c7c2", G = group();
  const crater = group(mesh(new T.CircleGeometry(0.15, 9), mat.matt("#3b342c"), [0, 0, 0.004], [0, 0, 0], false), mesh(new T.RingGeometry(0.13, 0.25, 11, 2), mat.matt("#ece7dc"), [0, 0, 0.003], [0, 0, 0], false)), blob = mesh(new T.SphereGeometry(0.3, 28, 18), mat.matt("#f4f1ea")); blob.scale.set(1.2, 1, 0.24);
  const flat = mesh(new T.CircleGeometry(0.4, 30), mat.matt("#f6f3ec"), [0, 0, 0.007], [0, 0, 0], false), mark = group(mesh(box(0.22, 0.02, 0.004, 0.001), mat.matt("#2a2a2a")), mesh(box(0.02, 0.22, 0.004, 0.001), mat.matt("#2a2a2a")));
  const spot = [0, 2.9, 0.005], st = () => ({ yes: at(...spot), no: at(...spot, [0, 0, 0], { hide: true }) }), pt = { crater: part(crater, st(), "no"), blob: part(group(blob), st(), "no"), flat: part(group(flat), st(), "no"), mark: part(mark, st(), "no") };
  const pp = mesh(new T.CircleGeometry(0.62, 40), mat.paint(c, 0.9), [0, 0, 0.011], [0, 0, 0], false); pt.paint = part(group(pp), st(), "no");
  for (const k of Object.values(pt)) G.add(k.o);
  return { g: G, big: true, r: 3.4, h: 5.6, back: true, wall: c, view: [-26, 9, 2.2], parts: pt, anchors: { main: { p: V(0, 2.9, 0.02), axis: V(0, 0, 1) }, nail: { p: V(0, 2.9, 0.0), axis: V(0, 0.18, 1) }, nailin: { p: V(0, 2.87, -0.3), axis: V(0, 0.18, 1) }, hook: { p: V(0, 2.95, 0.05), axis: V(0, 1, 0) } } };
};
M.picture = () => {
  const art = canvasTex("art", 512, 384, (x, w, h) => { const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, "#f3c98b"); g.addColorStop(0.55, "#e89a72"); g.addColorStop(0.56, "#5b7f8c"); g.addColorStop(1, "#2f4c5c"); x.fillStyle = g; x.fillRect(0, 0, w, h); x.fillStyle = "#fff1cf"; x.beginPath(); x.arc(360, 150, 38, 0, 7); x.fill(); for (const [a, c, y] of [[0, "#8f6a78", 190], [120, "#6d5870", 205]]) { x.fillStyle = c; x.beginPath(); x.moveTo(a - 60, 216); x.lineTo(a + 90, y - 100); x.lineTo(a + 240, 216); x.fill(); } });
  const w = 2.5, h = 1.95, f = mat.wood("#7a4d2a", "#3f2410"), G = group(mesh(new T.PlaneGeometry(w, h), phys({ map: art, roughness: 0.5 }), [0, 0, 0.05]));
  G.add(mesh(box(w + 0.3, 0.18, 0.14, 0.03), f, [0, h / 2 + 0.05, 0.05]), mesh(box(w + 0.3, 0.18, 0.14, 0.03), f, [0, -h / 2 - 0.05, 0.05]), mesh(box(0.18, h + 0.2, 0.14, 0.03), f, [w / 2 + 0.05, 0, 0.05]), mesh(box(0.18, h + 0.2, 0.14, 0.03), f, [-w / 2 - 0.05, 0, 0.05]), mesh(box(w, h, 0.03, 0.01), mat.matt("#a58a66"), [0, 0, 0]));
  G.children.forEach((c) => (c.position.y -= 1.35)); G.add(mesh(tube([[-0.9, -0.55, -0.03], [0, 0, -0.02], [0.9, -0.55, -0.03]], 0.012, 20, 6), mat.steel()));
  const g = group(G);
  return { g, r: 1.4, h: 2.2, lean: true, tool: true, wide: true, tip: V(0, 0, -0.03), wallHung: true, grip: { type: "wide", r: 0.1, p: V(1.35, -1.5, 0.05), axis: V(0, 1, 0), local: true, arm: V(0.7, 0.05, 0.8) }, grip2: { type: "wide", r: 0.1, p: V(-1.35, -1.5, 0.05), axis: V(0, 1, 0), local: true, arm: V(-0.7, 0.05, 0.8) }, lay: { q: euler(-14, 0, 0), y: 2.5 }, anchors: { main: { p: V(1.3, -0.5, 0.1), axis: V(0, 0, 1) }, corner: { p: V(1.3, -0.45, 0.12), axis: V(0, 0, 1), grip: { ...PINCH, arm: V(0.6, 0.2, 1) } } } };
};
function leaves(G, n, seed, y0) {
  const r = rng(seed), g = shapeGeo((s) => { s.moveTo(0, 0); s.bezierCurveTo(0.3, 0.2, 0.3, 0.75, 0, 1.15); s.bezierCurveTo(-0.3, 0.75, -0.3, 0.2, 0, 0); }, 0.004, 0), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const y = p.getY(i), x = p.getX(i); p.setZ(i, p.getZ(i) - 0.42 * y * y * 0.6 + 0.5 * Math.abs(x)); } g.computeVertexNormals();
  for (let k = 0; k < n; k++) { const a = k * 2.4, tl = 18 + 52 * (k / n), s = 0.75 + r() * 0.4, c = new T.Color("#3f7d3a").lerp(new T.Color("#79a94c"), r()); const l = mesh(g, phys({ color: c, roughness: 0.5, side: T.DoubleSide, clearcoat: 0.25 })); const h = group(l); l.rotation.x = D(tl); l.scale.setScalar(s); h.rotation.y = a; h.position.y = y0 + 0.5 - 0.35 * (k / n); G.add(h); }
  G.add(mesh(cyl(0.05, 0.07, 0.55, 10), mat.matt("#5b7a35"), [0, y0, 0]));
}
// seedlings: two little leaves each, then more
function shoots(n, tall) {
  const G = group(), r = rng(31), c = phys({ color: "#6fae45", roughness: 0.5, side: T.DoubleSide }), st = mat.matt("#a9c77a"), lf = new T.SphereGeometry(1, 14, 10);
  for (let k = 0; k < n; k++) { const R = 0.68 * Math.sqrt((k + 0.5) / n), a = k * 2.4, h = (tall ? 0.62 : 0.24) * (0.75 + 0.5 * r()), s = group(mesh(cyl(0.012, 0.016, h, 8), st)); for (let L = 0; L < (tall ? 3 : 1); L++) for (const d of [-1, 1]) { const y = h * (1 - L * 0.3), w = (tall ? 0.15 : 0.075) * (1 - L * 0.12), l = mesh(lf, c, [0, 0, 0]); l.scale.set(w, 0.012, w * 0.6); l.position.set(d * w * 0.95, 0.02, 0); l.rotation.z = d * 0.35; const q = group(l); q.position.y = y; q.rotation.y = a + L * 1.57; s.add(q); } s.position.set(R * Math.cos(a), 0, R * Math.sin(a)); s.rotation.z = (r() - 0.5) * 0.2; G.add(s); }
  return G;
}
function sprig() { const G = shoots(1, true); G.children.forEach((c) => c.position.set(0, c.position.y, 0)); return group(G); }
function scatter(n, R, m) { const im = new T.InstancedMesh(new T.IcosahedronGeometry(0.034, 1), m, n), d = new T.Object3D(), r = rng(13); for (let k = 0; k < n; k++) { const a = r() * 6.28, q = R * Math.sqrt(r()); d.position.set(q * Math.cos(a), 0.015, q * Math.sin(a)); d.scale.set(1, 0.7, 1.4); d.rotation.y = r() * 6; d.updateMatrix(); im.setMatrixAt(k, d.matrix); } im.castShadow = true; return im; }
const potGeo = (s) => lathe([[0, 0], [0.62 * s, 0], [0.66 * s, 0.05], [0.88 * s, 1.15 * s], [0.98 * s, 1.17 * s], [0.99 * s, 1.42 * s], [0.96 * s, 1.44 * s], [0.88 * s, 1.42 * s], [0.84 * s, 1.1 * s], [0.6 * s, 0.1], [0, 0.1]], 72);
M.planter = (o) => { const soil = phys({ map: tex.soil(), roughness: 1 }), s1 = mesh(new T.CylinderGeometry(1, 0.8, 0.1, 48), soil), g = group(mesh(potGeo(1.05), mat.matt(o.color || "#b5613c")), s1), low = group(s1); g.add(low);
  return { g, big: true, r: 1.1, h: 1.5, soilTop: s1, parts: { soil: part(low, { none: at(0, 0.3, 0, [0, 0, 0], { hide: true, s: 0.7 }), low: at(0, 0.52, 0, [0, 0, 0], { s: 0.75 }), full: at(0, 1.34, 0, [0, 0, 0], { s: 0.92 }) }, "none"), seeds: part(group(scatter(46, 0.7, mat.matt("#d9c391"))), { no: at(0, 1.4, 0, [0, 0, 0], { hide: true }), yes: at(0, 1.4, 0) }, "no"), shoots: part(shoots(17, false), { no: at(0, 1.39, 0, [0, 0, 0], { hide: true, s: 0.1 }), yes: at(0, 1.39, 0), grown: at(0, 1.39, 0, [0, 0, 0], { hide: true }) }, "no"), sprig: part(sprig(), { no: at(0.12, 1.62, 0.32, [0, 0, 0], { hide: true, s: 0.42 }), yes: at(0.12, 1.62, 0.32), picked: at(1.75, 0.07, 1.0, [0, 30, 80]) }, "no"), herbs: part(shoots(15, true), { no: at(0, 1.39, 0, [0, 0, 0], { hide: true, s: 0.42 }), yes: at(0, 1.39, 0) }, "no") }, anchors: { main: { p: V(0, 0.9, 0) }, herbs: { p: V(0.1, 1.95, 0.1) }, sprig: { p: V(0, 0.3, 0), part: "sprig", grip: { ...PINCH, arm: V(1, 0.5, 0.3), axis: V(-0.3, 0, 1) } }, soil: { p: V(0.45, 0.05, 0.35), part: "soil", grip: FLAT }, seat: { p: V(0, 0.55, 0) }, top: { p: V(0.4, 1.5, 0.3) } } }; };
M.plant = (o) => { const G = group(), ball = mesh(lathe([[0, 0], [0.42, 0], [0.5, 0.06], [0.62, 0.8], [0.55, 0.86], [0, 0.9]], 40), phys({ map: tex.soil(), roughness: 1 })); G.add(ball); leaves(G, 15, 4, 0.8); const pot = group(mesh(potGeo(0.76), mat.gloss("#3a3b3e"))); G.add(pot);
  return { g: G, r: 0.95, h: 2.4, big: true, parts: { pot: part(pot, { on: at(0, -0.13, 0), off: at(1.9, 0.68, 0.4, [0, 0, 96]), hidden: at(0, 0, 0, [0, 0, 0], { hide: true }) }, "on") }, base: 0.13, tip: V(), grip: { ...ROUND, r: 0.56, p: V(0, 0.45, 0) }, anchors: { main: { p: V(0, 0.9, 0) }, pot: { p: V(0, 0.55, 0), part: "pot", grip: { ...ROUND, r: 0.6 } } } }; };
M.sack = (o) => { const m = M.bag({ ...o, name: o.name || "Compost", color: o.color || "#d8c7a0" }); m.g.scale.setScalar(1.25); m.h *= 1.25; m.r *= 1.25; for (const a of Object.values(m.anchors)) a.p.multiplyScalar(1.25); m.mouth.multiplyScalar(1.25); m.grip.p.multiplyScalar(1.25); return m; };

more({ M, V, D, UP, euler, rng, canvasTex, tex, mat, phys, mesh, lathe, cyl, box, tube, group, shapeGeo, hexMesh, label, part, at, OVER, ROUND, PINCH, FLAT, HANDLE, UPRIGHT });
knots({ M, V, D, canvasTex, tex, mat, phys, mesh, lathe, cyl, tube, group, part, at, OVER });

export const SHAPES = Object.keys(M);
export function build(o) {
  const m = o.shape === "custom" && o.build?.length ? custom(o, { mat, grips: { PINCH, ROUND, OVER, HANDLE, UPRIGHT, FLAT } }) : (M[o.shape] || M.block)(o); m.id = o.id; m.parts ||= {}; m.anchors ||= { main: { p: V(0, m.h, 0) } }; m.tip ||= V(); m.base ||= 0; m.grip ||= { ...OVER(0.3), p: V(0, m.h * 0.6, 0) };
  for (const [k, v] of Object.entries(o.parts || {})) if (m.parts[k]?.states[v]) m.parts[k].now = v;
  for (const p of Object.values(m.parts)) if (!p.o.parent) m.g.add(p.o);
  for (const a of Object.values(m.anchors)) a.axis ||= V(0, 1, 0);
  return m;
}
export { group, tube, cyl, box, lathe, hang };
