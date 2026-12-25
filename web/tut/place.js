// Where a job is done: a table, a kitchen worktop, a floor, a wall with a sideboard, paving, a lawn, a road. It is one finite piece that stands on
// the sheet of coloured paper, as large as what lies on it needs, so that everything on it is seen to stand somewhere. The top is always y = 0.
import * as T from "../vendor/three.bundle.js";
import { V, canvasTex, mat, mesh, rng, tex } from "./models.js";

const mix = (a, b, k) => `#${new T.Color(a).lerp(new T.Color(b), k).getHexString()}`, phys = (o) => new T.MeshPhysicalMaterial(o);
const box = (w, h, d, r = 0.05) => new T.RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.01, h / 2.01, d / 2.01));

const CARS = /\b(car|cars|engine bay|bonnet|dashboard|windscreen|motorcycle|motorbike|lorry|truck)\b(?! (key|remote|seat|battery charger|toy))/, GARDEN = /garden|lawn|grass|tree|hammock|tent|hedge|shrub|seedling|plant|soil|spade|rake|bbq|barbecue|campfire|bird|bee|mower|watering|picnic/;
const WET = /shower|bath|toilet|cistern|bidet/, BUST = new Set(["necktie", "bowtie", "windsor"]), BODY = /\b(hair|person|face|neck|torso|wig|mannequin)\b|^head$/;

/** What kind of place it is. ``size``: how far everything reaches. */
export function placeOf(S, size) {
  const all = Object.values(S.m), names = all.map((m) => m.o.name.toLowerCase()).join(", "), shapes = all.map((m) => m.o.shape), scene = S.t.scene, big = all.filter((m) => m.big).map((m) => m.o.name.toLowerCase()).join(", ") || names, about = `${big}, ${S.t.title.toLowerCase()}`;
  const wall = all.some((m) => m.back) || size.hung !== null, floor = all.find((m) => m.floor)?.floor;
  if (floor === "road" || CARS.test(about) && !shapes.includes("remote")) return { kind: "road" };
  if (floor) return { kind: floor === "bathroom" ? "tiles" : "boards", wall };
  if (wall && WET.test(about)) return { kind: "tiles", wall };
  if (shapes.some((s) => BUST.has(s)) || (!wall && BODY.test(big) && size.x1 - size.x0 < 12)) return { kind: "stand" };
  if (shapes.includes("mooring")) return { kind: "deck" };
  if (wall) return { kind: "sideboard", wall };
  if (scene === "outdoors") return { kind: GARDEN.test(about) ? "lawn" : "paving" };
  if (S.t.kind === "cooking" || scene === "kitchen" || all.some((m) => m.hole)) return { kind: size.y1 > 9.5 ? "tiles" : "worktop" };
  if (scene === "floor" || shapes.includes("shoe") || shapes.includes("wheel") || size.x1 - size.x0 > 19 || size.y1 > 9.5) return { kind: WET.test(names) ? "tiles" : "boards" };
  return { kind: "table" };
}

// ------------------------------------------------------------ what it is made of
const OAK = { peach: ["#9a7253", "#5f4028"], butter: ["#a98260", "#6b4a30"], sand: ["#b08a68", "#725338"], blush: ["#bd9876", "#7d5b3f"] }, PALE = ["#cfae8a", "#8f6c4b"];
const boards = (c, d, n = 4) => canvasTex(`boards${c}${n}`, 1024, 1024, (x, w, h) => {
  const r = rng(21), b = h / n; for (let i = 0; i < n; i++) {
    let at = -r() * w * 0.5; while (at < w) { const l = w * (0.45 + r() * 0.3), k = r(); x.fillStyle = mix(c, k > 0.5 ? "#ffffff" : d, 0.05 + 0.1 * r()); x.fillRect(at, i * b, l, b); x.save(); x.beginPath(); x.rect(at, i * b, l, b); x.clip(); x.strokeStyle = d;
      for (let j = 0; j < 26; j++) { x.globalAlpha = 0.05 + r() * 0.1; x.lineWidth = 0.8 + r() * 2.4; const y = i * b + r() * b, a = r() * 7; x.beginPath(); for (let u = 0; u <= l; u += 24) x.lineTo(at + u, y + a * Math.sin(u / 90 + j)); x.stroke(); }
      x.globalAlpha = 0.5; x.lineWidth = 3; x.strokeRect(at, i * b, l, b); x.restore(); at += l; }
  }
});
const lawn = () => canvasTex("lawn", 1024, 1024, (x, w, h) => { const r = rng(31); x.fillStyle = "#84ab62"; x.fillRect(0, 0, w, h); for (let i = 0; i < 26000; i++) { const k = r(), a = -1.57 + (r() - 0.5) * 1.5, l = 7 + r() * 15, u = r() * w, v = r() * h; x.strokeStyle = `rgba(${90 + k * 80},${140 + k * 62},${62 + k * 52},.55)`; x.lineWidth = 1 + r() * 1.6; x.beginPath(); x.moveTo(u, v); x.lineTo(u + l * Math.cos(a), v + l * Math.sin(a)); x.stroke(); } });
const slabs = (key, c, line, n, soft) => canvasTex(`slabs${key}`, 1024, 1024, (x, w, h) => { const r = rng(17), b = w / n; x.fillStyle = line; x.fillRect(0, 0, w, h); for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { x.fillStyle = mix(c, r() > 0.5 ? "#ffffff" : "#5d6460", r() * 0.09); x.beginPath(); x.roundRect(i * b + soft, j * b + soft, b - 2 * soft, b - 2 * soft, soft * 1.4); x.fill(); } for (let i = 0; i < 5000; i++) { x.fillStyle = `rgba(${r() > 0.5 ? "255,255,255" : "70,72,70"},${r() * 0.12})`; x.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); } });
const stone = () => canvasTex("terrazzo", 1024, 1024, (x, w, h) => { const r = rng(9); x.fillStyle = "#d9d3c6"; x.fillRect(0, 0, w, h); const C = ["#b9b2a3", "#f3efe6", "#a7a99f", "#c9a58a", "#8f9a93"]; for (let i = 0; i < 2100; i++) { x.fillStyle = C[Math.floor(r() * C.length)]; x.globalAlpha = 0.35 + r() * 0.4; x.beginPath(); x.ellipse(r() * w, r() * h, 1 + r() * 6, 1 + r() * 4, r() * 3, 0, 7); x.fill(); } x.globalAlpha = 1; });
const tarmac = () => canvasTex("tarmac", 512, 512, (x, w, h) => { const r = rng(14); x.fillStyle = "#83888b"; x.fillRect(0, 0, w, h); for (let i = 0; i < 9000; i++) { const g = 85 + r() * 100; x.fillStyle = `rgba(${g},${g + 2},${g + 5},.4)`; x.fillRect(r() * w, r() * h, 1 + r() * 2.2, 1 + r() * 2.2); } });
const shade = () => canvasTex("shade", 256, 256, (x, w, h) => { x.clearRect(0, 0, w, h); x.filter = "blur(20px)"; x.fillStyle = "#fff"; x.beginPath(); x.roundRect(52, 52, w - 104, h - 104, 16); x.fill(); x.filter = "none"; });

// a plate with round corners, its top at y, with holes for sinks; its pattern is ``k`` times as fine as a unit
function plate(x0, x1, z0, z1, thick, r, m, k, y = 0, holes = []) {
  const s = new T.Shape(), a = x0, b = x1, c = -z1, d = -z0; s.moveTo(a + r, c); s.lineTo(b - r, c); s.quadraticCurveTo(b, c, b, c + r); s.lineTo(b, d - r); s.quadraticCurveTo(b, d, b - r, d); s.lineTo(a + r, d); s.quadraticCurveTo(a, d, a, d - r); s.lineTo(a, c + r); s.quadraticCurveTo(a, c, a + r, c);
  for (const q of holes) { const h = new T.Path(); for (let i = 0; i <= 64; i++) { const t = (i / 64) * Math.PI * 2, cx = Math.cos(t), sy = Math.sin(t), X = q.x + q.w * Math.sign(cx) * Math.abs(cx) ** (2 / 7), Y = -q.z + q.d * Math.sign(sy) * Math.abs(sy) ** (2 / 7); i ? h.lineTo(X, Y) : h.moveTo(X, Y); } s.holes.push(h); }
  const e = Math.min(0.05, thick / 4), g = new T.ExtrudeGeometry(s, { depth: thick - 2 * e, bevelEnabled: !holes.length, bevelThickness: e, bevelSize: e, bevelOffset: -e, bevelSegments: 3, curveSegments: 10 });
  const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * k, uv.getY(i) * k);
  g.rotateX(-Math.PI / 2); g.translate(0, y - thick + (holes.length ? 2 * e : e), 0); return mesh(g, m);
}

/** Puts the place under the things. ``size`` {x0, x1, z0, z1, y1, hung}: see Stage.reaches. Gives the group. */
export function place(S, size, paper) {
  const { kind, wall } = placeOf(S, size), G = new T.Group(), add = (...m) => { G.add(...m); return m[0]; }, name = paper.name || "sky", [wood, dark] = OAK[name] || PALE, top = (o) => phys({ roughness: 0.62, ...o }); G.userData.kind = kind;
  const ground = ["boards", "tiles", "road", "lawn", "paving", "deck"].includes(kind), rim = ground ? 1.5 : 0.75, least = kind === "road" ? [14, 9] : ground ? [11, 8] : [9.5, 6];
  let { x0, x1, z0, z1 } = size; x0 -= rim; x1 += rim; z1 += rim + 0.3; z0 -= rim;
  if (x1 - x0 < least[0]) { const c = (x0 + x1) / 2; x0 = c - least[0] / 2; x1 = c + least[0] / 2; } const back = wall ? size.hung ?? -1.7 : null;
  if (wall) z0 = back; if (z1 - z0 < least[1]) { if (wall) z1 = z0 + least[1]; else { const c = (z0 + z1) / 2; z0 = c - least[1] / 2; z1 = c + least[1] / 2; } }
  const w = x1 - x0, d = z1 - z0, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, holes = Object.values(S.m).filter((m) => m.hole).map((m) => ({ x: S.rest[m.o.id].p.x, z: S.rest[m.o.id].p.z, w: m.hole.x, d: m.hole.z }));
  const falls = (y, grow, k) => { const m = new T.MeshBasicMaterial({ map: shade(), color: paper.shadow, transparent: true, opacity: k, depthWrite: false, toneMapped: false }), f = new T.Mesh(new T.PlaneGeometry((w + grow) * 1.62, (d + grow) * 1.62), m); f.rotation.x = -Math.PI / 2; f.position.set(cx + 0.35, y, cz - 0.3); f.renderOrder = -2; add(f); };
  let low = 0;
  if (kind === "table") {
    const H = 7.2, l = phys({ map: tex.wood(mix(wood, dark, 0.12), dark), roughness: 0.6 }), X = w / 2 - 0.75, Z = d / 2 - 0.75; add(plate(x0, x1, z0, z1, 0.32, 0.45, top({ map: tex.wood(wood, dark) }), 0.11));
    add(mesh(box(w - 1.5, 0.75, 0.16), l, [cx, -0.69, z1 - 0.75]), mesh(box(w - 1.5, 0.75, 0.16), l, [cx, -0.69, z0 + 0.75]), mesh(box(0.16, 0.75, d - 1.5), l, [x0 + 0.75, -0.69, cz]), mesh(box(0.16, 0.75, d - 1.5), l, [x1 - 0.75, -0.69, cz]));
    for (const i of [-1, 1]) for (const j of [-1, 1]) add(mesh(new T.CylinderGeometry(0.3, 0.19, H - 0.3, 24), l, [cx + i * X, -0.3 - (H - 0.3) / 2, cz + j * Z])); low = -H; falls(-H, 0, 0.3);
  } else if (kind === "worktop" || kind === "sideboard") {
    const kitchen = kind === "worktop", H = kitchen ? 7.6 : 5.2, c = kitchen ? mix(paper.bg, paper.shadow, 0.46) : mix(wood, "#ffffff", 0.04), front = kitchen ? mat.paint(c, 0.55) : phys({ map: tex.wood(wood, dark), roughness: 0.6 }), side = kitchen ? mat.paint(mix(c, "#000000", 0.08), 0.6) : front, knob = mat.brass(), t = kitchen ? 0.4 : 0.28;
    add(plate(x0, x1, z0, z1, t, 0.14, kitchen ? phys({ map: stone(), roughness: 0.36, clearcoat: 0.25, clearcoatRoughness: 0.3 }) : top({ map: tex.wood(wood, dark) }), kitchen ? 0.13 : 0.11, 0, holes));
    const a = x0 + 0.2, b = x1 - 0.2, f = z1 - 0.3, h = H - t - 0.7, y = -t - h / 2; add(mesh(box(0.12, h, d - 0.5), side, [a + 0.06, y, cz - 0.05]), mesh(box(0.12, h, d - 0.5), side, [b - 0.06, y, cz - 0.05]), mesh(box(b - a, h, 0.1), side, [cx, y, f - 0.12]), mesh(box(b - a - 0.5, 0.7, 0.1), mat.matt(mix(c, "#000000", 0.45)), [cx, -H + 0.35, f - 0.6]));
    const n = Math.max(2, Math.round((b - a) / 4.4)), q = (b - a) / n; for (let i = 0; i < n; i++) { const X = a + q * (i + 0.5); if (kitchen) { add(mesh(box(q - 0.1, 1.35, 0.14, 0.05), front, [X, -t - 0.75, f]), mesh(box(q - 0.1, h - 1.55, 0.14, 0.05), front, [X, -t - 1.5 - (h - 1.55) / 2, f])); for (const Y of [-t - 0.75, -t - 1.95]) add(mesh(new T.CapsuleGeometry(0.06, 1, 6, 14), knob, [X, Y, f + 0.2], [0, 0, 90])); }
      else { add(mesh(box(q - 0.1, h - 0.1, 0.14, 0.05), front, [X, y, f])); add(mesh(new T.SphereGeometry(0.13, 20, 14), knob, [X + (i % 2 ? -1 : 1) * (q / 2 - 0.4), y + h * 0.18, f + 0.16])); } }
    low = -H; falls(-H, 0, 0.34);
  } else if (kind === "stand") {
    const R = Math.max(w, d) / 2 - 0.4, m = phys({ map: tex.wood(wood, dark), roughness: 0.6 }); for (const [r, y, h] of [[R, 0, 0.5], [R + 0.7, -0.5, 0.5]]) { const g = new T.CylinderGeometry(r, r, h, 96); const uv = g.attributes.uv, p = g.attributes.position, nr = g.attributes.normal; for (let i = 0; i < uv.count; i++) if (Math.abs(nr.getY(i)) > 0.5) uv.setXY(i, p.getX(i) * 0.12, p.getZ(i) * 0.12); add(mesh(g, m, [cx, y - h / 2, cz])); } low = -1; falls(-1, 0.6, 0.34);
  } else {
    const thick = { lawn: 0.34, road: 0.42 }[kind] || 0.36, m = { boards: () => top({ map: boards(wood, dark), roughness: 0.55, clearcoat: 0.15 }), deck: () => top({ map: boards("#b59a7c", "#6b5540", 5), roughness: 0.8 }), tiles: () => phys({ map: slabs("tiles", "#dfe5e2", "#a9b4b0", 6, 5), roughness: 0.3, clearcoat: 0.3 }), paving: () => top({ map: slabs("paving", "#bdbab0", "#8d8f86", 4, 9), roughness: 0.9 }), lawn: () => top({ map: lawn(), roughness: 1 }), road: () => top({ map: tarmac(), roughness: 0.95 }) }[kind]();
    add(plate(x0, x1, z0, z1, thick, 0.5, m, { boards: 0.1, deck: 0.13, tiles: 0.085, paving: 0.09, lawn: 0.12, road: 0.12 }[kind])); low = -thick;
    if (kind === "lawn") { add(plate(x0 + 0.02, x1 - 0.02, z0 + 0.02, z1 - 0.02, 0.9, 0.5, phys({ map: tex.soil(), roughness: 1 }), 0.3, -0.3)); low = -1.2; }
    if (kind === "road" && !Object.values(S.m).some((q) => q.o.shape === "car")) for (let i = x0 + 1.2; i + 2.2 < x1; i += 4) add(plate(i, i + 2.2, z1 - 0.95, z1 - 0.65, 0.02, 0.05, mat.matt("#e9e6da"), 1, 0.008));
    falls(low, 0.4, 0.36);
  }
  if (wall) {
    const h = Math.max(7.5, size.y1 + 1.2), bath = kind === "tiles", m = bath ? phys({ map: tex.tiles(1, 1), roughness: 0.3, clearcoat: 0.3 }) : mat.paint(mix(paper.bg, "#ffffff", 0.36), 0.95), g = new T.PlaneGeometry(1, 1), W = mesh(new T.BoxGeometry(w, h - low, 0.3), mat.paint(mix(paper.bg, "#ffffff", 0.36), 0.95), [cx, (h + low) / 2, back - 0.15]); add(W); g.dispose();
    if (bath) { const p = new T.PlaneGeometry(w, h), uv = p.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * w) / 5, (uv.getY(i) * h) / 2.5); add(mesh(p, m, [cx, h / 2, back + 0.003], [0, 0, 0], false)); }
    if (ground && !bath) add(mesh(new T.BoxGeometry(w, 0.6, 0.12), mat.paint("#f7f5ef"), [cx, 0.3, back + 0.06]));
  }
  return G;
}
