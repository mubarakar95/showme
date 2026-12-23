// The camera's view for the homework scene: a sheet of ruled paper on a wooden desk, written on with the pen strokes of
// web/pad.js, then pushed across the desk. A rendered scene, so the film needs nobody's handwriting.
import * as T from "/static/vendor/three.bundle.js";

const ease = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
const TEXT = ["3x + 5 = 20", "3x = 25"], SPEED = 1150;                  // page units a second
let seed = 5; const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

function wood() {
  const c = document.createElement("canvas"); c.width = 2048; c.height = 2048; const x = c.getContext("2d");
  x.fillStyle = "#6d4a30"; x.fillRect(0, 0, 2048, 2048);
  for (let p = 0; p < 5; p++) {
    const y0 = p * 410, l = (random() - 0.5) * 12; x.fillStyle = `hsl(26 ${38 + l / 3}% ${30 + l / 2}%)`; x.fillRect(0, y0, 2048, 410);
    x.save(); x.beginPath(); x.rect(0, y0, 2048, 408); x.clip();
    const mid = y0 + random() * 410, wave = random() * 9;
    for (let i = 0; i < 150; i++) {
      const y = y0 + i * 2.8, far = Math.abs(y - mid) / 200;
      x.strokeStyle = `hsla(${22 + random() * 8} 42% ${14 + random() * 26}% / ${0.10 + random() * 0.2})`; x.lineWidth = 0.6 + random() * 2.2; x.beginPath();
      for (let u = 0; u <= 2048; u += 32) x.lineTo(u, y + Math.sin(u / 330 + wave) * 9 / (1 + far) + Math.sin(u / 90 + i) * 0.8);
      x.stroke();
    }
    x.restore(); x.fillStyle = "#2a1a10"; x.fillRect(0, y0 + 407, 2048, 3);
  }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
}

export async function desk(canvas) {
  if (!window.Pad) await new Promise((ok, no) => { const s = document.createElement("script"); s.src = "/static/pad.js"; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  const strokes = await new Promise((ok) => { const s = document.createElement("script"); window.gotHand = ok; s.textContent = "gotHand(handwrite)"; document.head.appendChild(s); });
  const r = new T.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true }); r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap;
  r.toneMapping = T.NoToneMapping;
  const S = new T.Scene(), cam = new T.PerspectiveCamera(30, canvas.width / canvas.height, 0.1, 50);
  const top = new T.Mesh(new T.PlaneGeometry(6, 6), new T.MeshStandardMaterial({ map: wood(), roughness: 0.75 })); top.rotation.x = -Math.PI / 2; top.receiveShadow = true; S.add(top);
  const sun = new T.DirectionalLight("#fff1dd", 2.5); sun.position.set(-1.6, 3.4, -1.2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -1.6, right: 1.6, top: 1.6, bottom: -1.6 }); sun.shadow.radius = 5; S.add(sun, new T.AmbientLight("#dfe8ff", 1.35));

  // the sheet, 1000 x 1414 units, a little curled at one corner
  const pc = document.createElement("canvas"); pc.width = 1500; pc.height = 2121; const px = pc.getContext("2d"), map = new T.CanvasTexture(pc); map.colorSpace = T.SRGBColorSpace; map.anisotropy = 16;
  const geo = new T.PlaneGeometry(1, 1.414, 40, 56), g = geo.attributes.position;
  for (let i = 0; i < g.count; i++) g.setZ(i, 0.004 + 0.022 * Math.max(0, g.getX(i) + 0.1 + (-g.getY(i) - 0.45)) ** 2);
  geo.computeVertexNormals();
  const sheet = new T.Mesh(geo, new T.MeshStandardMaterial({ map, roughness: 0.95 })); sheet.castShadow = sheet.receiveShadow = true;
  const lay = new T.Group(); sheet.rotation.x = -Math.PI / 2; lay.add(sheet); S.add(lay);

  // when each stroke is written
  const plan = []; let at = 0.5;
  for (const [n, text] of TEXT.entries()) {
    for (const s of strokes(text, 160, 96 + n * 150, 72, random)) {
      let d = 0; for (let i = 1; i < s.length; i++) d += Math.hypot(s[i][0] - s[i - 1][0], s[i][1] - s[i - 1][1]);
      plan.push({ s, at, for: d / SPEED + 0.05 }); at += d / SPEED + 0.13;
    }
    at += 0.55;
  }
  let inked = -1;
  function ink(t) {
    const now = Math.min(t, at); if (now === inked) return; inked = now;
    px.setTransform(1.5, 0, 0, 1.5, 0, 0); px.fillStyle = "#f6f4ee"; px.fillRect(0, 0, 1000, 1414);
    px.fillStyle = "#b9cde6"; for (let y = 90; y < 1400; y += 75) px.fillRect(0, y, 1000, 1.6); px.fillStyle = "#e9a9a9"; px.fillRect(112, 0, 1.8, 1414);
    px.strokeStyle = "#1b2c63"; px.lineWidth = 5.6; px.lineCap = px.lineJoin = "round";
    for (const w of plan) {
      const k = Math.min(1, (now - w.at) / w.for); if (k <= 0) continue;
      const n = Math.max(2, Math.ceil(w.s.length * k)); px.beginPath(); px.moveTo(...w.s[0]);
      for (let i = 1; i < n; i++) px.quadraticCurveTo(...w.s[i - 1], (w.s[i - 1][0] + w.s[i][0]) / 2, (w.s[i - 1][1] + w.s[i][1]) / 2);
      px.stroke();
    }
    map.needsUpdate = true;
  }

  return { async draw(t) {
    ink(t);
    const m = ease((t - 12.4) / 2.2) - ease((t - 15.2) / 2) * 0.72;                             // pushed over, and most of the way back
    lay.position.set(0.02 + 0.2 * m, 0, -0.02 + 0.03 * m); lay.rotation.y = 0.05 - 0.3 * m;
    const near = Math.sin(t * 0.5) * 0.012, sway = Math.sin(t * 0.83) * 0.008;
    cam.position.set(0.02 + sway, 2.72 - 0.06 * m, 1.28 + near); cam.lookAt(0.02 + sway * 0.6, 0, 0.075); r.render(S, cam);
  } };
}
