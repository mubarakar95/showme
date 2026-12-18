// ShowMe cooking client: camera -> server -> instructions pinned to tracked
// objects. Anchors ({obj, u, v}) are resolved on every animation frame from
// the latest object tracks, so drawings follow the pan as it moves.
"use strict";

const $ = (s) => document.querySelector(s);
const NS = "http://www.w3.org/2000/svg";
const video = $("#video"), svg = $("#scene"), layer = $("#items"), dbg = $("#debug");
const SEND_WIDTH = 640;
const DEBUG = new URLSearchParams(location.search).get("debug") === "1";
const RECIPE = new URLSearchParams(location.search).get("recipe");

let ws, inFlight = false, sentAt = 0, rtt = 0, overlay = null, overlayAt = 0, lastSay = "";
let tracks = new Map();   // id -> {name, box (normalised), shown (smoothed), held}
let hands = [];
const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");

// ---------------------------------------------------------------- startup
fetch("/api/recipes").then((r) => r.json()).then((list) => {
  for (const r of list) {
    const o = document.createElement("option");
    o.value = r.id; o.textContent = `${r.name} · ${r.steps} steps`;
    $("#recipe").appendChild(o);
  }
  if (RECIPE) $("#recipe").value = RECIPE;
});
$("#start-btn").addEventListener("click", start);

async function start() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
    video.srcObject = stream;
    await video.play();
  } catch (e) { $("#start-err").textContent = "Camera unavailable: " + e.message; return; }
  $("#start").hidden = true; $("#bar").hidden = false; $("#steps").hidden = false;
  connect();
  requestAnimationFrame(tick);
}

function connect() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/cook?recipe=${encodeURIComponent($("#recipe").value || "chai")}`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => status("Looking at your worktop…", "wait");
  ws.onmessage = (ev) => onReply(JSON.parse(ev.data));
  ws.onclose = () => { status("Disconnected. Reconnecting…", "err"); inFlight = false; setTimeout(connect, 1500); };
}

function sendFrame() {
  if (!ws || ws.readyState !== 1 || inFlight || !video.videoWidth) return;
  const s = SEND_WIDTH / video.videoWidth;
  canvas.width = SEND_WIDTH; canvas.height = Math.round(video.videoHeight * s);
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  inFlight = true; sentAt = performance.now();
  canvas.toBlob((blob) => {
    if (!blob || ws.readyState !== 1) { inFlight = false; return; }
    blob.arrayBuffer().then((buf) => {
      const msg = new Uint8Array(buf.byteLength + 1);
      msg[0] = 0; msg.set(new Uint8Array(buf), 1);
      ws.send(msg);
    });
  }, "image/jpeg", 0.75);
}

function onReply(r) {
  if (r.hello) { $("#recipe-name").textContent = r.recipe; return; }
  if (r.error && !r.tracks) { status(r.error, "err"); return; }
  inFlight = false;
  rtt = 0.8 * rtt + 0.2 * (performance.now() - sentAt);
  const seen = new Set();
  for (const t of r.tracks || []) {
    seen.add(t.id);
    const old = tracks.get(t.id);
    tracks.set(t.id, { ...t, shown: old ? old.shown : [...t.box] });
  }
  for (const id of [...tracks.keys()]) if (!seen.has(id)) tracks.delete(id);
  hands = r.hands || [];
  if (r.overlay) { overlay = r.overlay; overlayAt = performance.now(); onOverlay(overlay); }
  const t = r.timings || {};
  $("#hud").textContent = `hands ${t.hands ?? "–"}ms · detect ${t.detect ?? "–"}ms · rtt ${Math.round(rtt)}ms`;
}

function onOverlay(ov) {
  status({ cooking: "Cooking", mistake: "Hold on", missing: "Looking…", finished: "Done!" }[ov.state] || "Cooking",
         ov.state === "mistake" ? "error" : ov.state === "finished" ? "solved" : "busy");
  $("#say").textContent = ov.say || "";
  const list = $("#step-list");
  list.replaceChildren();
  for (const s of ov.steps || []) {
    const li = document.createElement("li");
    li.textContent = s.say;
    li.className = s.status + (s.id === ov.current ? " current" : "");
    list.appendChild(li);
  }
  const ban = (ov.items || []).find((i) => i.type === "banner");
  const b = $("#banner");
  if (ban) { if (b.textContent !== ban.text || b.hidden) { b.textContent = ban.text; b.className = ban.tone; b.hidden = false; } }
  else b.hidden = true;
  if (ov.say && ov.say !== lastSay && $("#speak").checked && "speechSynthesis" in window) {
    speechSynthesis.cancel(); speechSynthesis.speak(new SpeechSynthesisUtterance(ov.say));
  }
  lastSay = ov.say;
}

function status(text, kind) { $("#status-text").textContent = text; $("#status").dataset.kind = kind; }

// ---------------------------------------------------------------- drawing
// Video pixels -> screen: the SVG covers the letterboxed video exactly and uses
// the video's own pixel coordinates.
function fitSvg() {
  const box = video.getBoundingClientRect(), vw = video.videoWidth, vh = video.videoHeight;
  if (!vw) return null;
  const s = Math.min(box.width / vw, box.height / vh);
  svg.setAttribute("viewBox", `0 0 ${vw} ${vh}`);
  Object.assign(svg.style, { left: `${(box.width - vw * s) / 2}px`, top: `${(box.height - vh * s) / 2}px`,
                             width: `${vw * s}px`, height: `${vh * s}px` });
  return [vw, vh];
}

function el(tag, attrs = {}, parent = layer) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent.appendChild(e);
  return e;
}

function boxPx(id, W, H) {
  const t = tracks.get(id);
  if (!t) return null;
  const b = t.shown;
  return [b[0] * W, b[1] * H, b[2] * W, b[3] * H];
}

function anchor(a, W, H) {
  if (!a) return null;
  if (a.xy) return [a.xy[0] * W, a.xy[1] * H];
  const b = boxPx(a.obj, W, H);
  if (!b) return null;
  return [b[0] + (b[2] - b[0]) * a.u, b[1] + (b[3] - b[1]) * a.v];
}

function ghostHand(it, W, H, now) {
  const p = anchor(it.at, W, H);
  if (!p) return;
  const size = 0.085 * W, t = now / 1000;
  let [x, y] = p, rot = 0;
  const g = el("g");
  if (it.gesture === "saw") { x += Math.sin(t * 2 * Math.PI * 1.4) * 0.35 * size; rot = -20; }
  else if (it.gesture === "stir") { x += Math.cos(t * 2 * Math.PI * 0.8) * 0.3 * size; y += Math.sin(t * 2 * Math.PI * 0.8) * 0.15 * size; }
  else if (it.gesture === "pour") {
    rot = -10 - 45 * (0.5 + 0.5 * Math.sin(t * 2 * Math.PI * 0.5));
    for (let k = 0; k < 3; k++) {     // falling drops
      const f = (t * 1.2 + k / 3) % 1;
      el("circle", { cx: x + 0.2 * size, cy: y + 0.2 * size + f * 0.9 * size, r: 4, class: "drop", opacity: 1 - f }, g);
    }
  } else if (it.gesture === "carry" || it.gesture === "transfer") {
    const from = anchor(it.from, W, H);
    if (from) {
      const k = Math.min(1, ((t % 2.2) / 1.6));
      const e = k * k * (3 - 2 * k);
      el("path", { d: `M${from[0]},${from[1]} Q${(from[0] + p[0]) / 2},${Math.min(from[1], p[1]) - 0.6 * size} ${p[0]},${p[1]}`, class: "trail" }, g);
      const mx = (from[0] + p[0]) / 2, my = Math.min(from[1], p[1]) - 0.6 * size;
      x = (1 - e) * (1 - e) * from[0] + 2 * (1 - e) * e * mx + e * e * p[0];
      y = (1 - e) * (1 - e) * from[1] + 2 * (1 - e) * e * my + e * e * p[1];
    }
  }
  el("use", { href: "#hand", x: -size / 2, y: -size * 0.6, width: size, height: size * 1.2, class: "ghost-hand",
              transform: `translate(${x},${y}) rotate(${rot})` }, g);
}

function pill(at, text, tone) {
  const g = el("g");
  const t = el("text", { x: at[0], y: at[1] - 20, class: "pill-text", "font-size": 18 }, g);
  t.textContent = text;
  const bb = t.getBBox();
  const bg = el("rect", { x: bb.x - 10, y: bb.y - 4, width: bb.width + 20, height: bb.height + 8, rx: 12,
                          class: "pill-bg", fill: `var(--${tone || "hint"})` }, g);
  g.insertBefore(bg, t);
}

function draw(now) {
  const size = fitSvg();
  layer.replaceChildren(); dbg.replaceChildren();
  if (!size) return;
  const [W, H] = size;
  for (const t of tracks.values()) {   // ease shown boxes toward the latest
    t.shown = t.shown.map((v, i) => v + 0.5 * (t.box[i] - v));
    if (DEBUG) {
      const [x0, y0, x1, y1] = boxPx(t.id, W, H);
      el("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0, class: "dbg-box" }, dbg);
      el("text", { x: x0 + 4, y: y1 - 6, class: "dbg-text" }, dbg).textContent = `${t.name}${t.held ? " ✋" : ""}`;
    }
  }
  if (DEBUG) for (const h of hands) el("circle", { cx: h.palm[0] * W, cy: h.palm[1] * H, r: h.grip ? 9 : 6, class: "dbg-hand" }, dbg);
  if (!overlay) return;
  for (const it of overlay.items) {
    const tone = it.tone || "hint";
    if (it.type === "outline") {
      const b = boxPx(it.obj, W, H);
      if (!b) continue;
      el("rect", { x: b[0] - 8, y: b[1] - 8, width: b[2] - b[0] + 16, height: b[3] - b[1] + 16, rx: 14,
                   class: `outline tone-${tone}${it.dashed ? " dashed" : " pulse"}`, filter: "url(#glow)" });
    } else if (it.type === "arrow") {
      const a = anchor(it.from, W, H), b = anchor(it.to, W, H);
      if (!a || !b) continue;
      const mx = (a[0] + b[0]) / 2, my = Math.min(a[1], b[1]) - 0.12 * H;
      el("path", { d: `M${a[0]},${a[1]} Q${mx},${my} ${b[0]},${b[1]}`, class: "arrow", stroke: `var(--${tone})`,
                   "marker-end": "url(#head-hint)" });
    } else if (it.type === "ghost_hand") {
      ghostHand(it, W, H, now);
    } else if (it.type === "label") {
      const p = anchor(it.at, W, H);
      if (p) pill(p, it.text, tone);
    } else if (it.type === "timer") {
      const p = anchor(it.at, W, H);
      if (!p) continue;
      const left = Math.max(0, it.left - (now - overlayAt) / 1000), r = 0.045 * W;
      const g = el("g", { transform: `translate(${p[0]},${p[1] - r - 10})` });
      el("circle", { r: r + 8, class: "timer-bg" }, g);
      const c = 2 * Math.PI * r, k = it.total ? left / it.total : 0;
      el("circle", { r, class: "timer-ring", "stroke-dasharray": `${c * k} ${c}`, transform: "rotate(-90)" }, g);
      const m = Math.floor(left / 60), s = Math.floor(left % 60);
      el("text", { class: "timer-text", "font-size": r * 0.6 }, g).textContent = `${m}:${String(s).padStart(2, "0")}`;
    }
  }
}

function tick(now) {
  sendFrame();
  draw(now);
  requestAnimationFrame(tick);
}
