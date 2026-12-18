// ShowMe web client: camera -> server (fast + slow loop) -> SVG overlay pinned
// to the paper with a perspective transform.
"use strict";

const $ = (s) => document.querySelector(s);
const video = $("#video"), host = $("#overlay-host"), svg = $("#overlay"), layer = $("#items");
const NS = "http://www.w3.org/2000/svg";
const SEND_WIDTH = 640;          // frames are downscaled before sending
const PAGE = [1000, 1414];

let ws, hint = 1, overlay = null, lastVersion = -1;
let target = null, shown = null;  // page corners (normalised): target from server, shown = smoothed
let prev = null, prevAt = 0, vel = null, targetAt = 0;  // for motion prediction
let lostAt = 0, inFlight = false, sentAt = 0, rtt = 0, lastSay = "";
let wantKeyframe = false, lastKeyframe = 0;
const KEYFRAME_EVERY_MS = 1000;
const PREDICT = new URLSearchParams(location.search).get("predict") !== "0";   // full-resolution frame for reading, while the page is steady
const canvas = document.createElement("canvas");
const ctx = canvas.getContext("2d");

// ---------------------------------------------------------------- startup

$("#start-btn").addEventListener("click", start);
document.querySelectorAll(".seg button").forEach((b) =>
  b.addEventListener("click", () => setHint(+b.dataset.hint)));

async function start() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
    });
    video.srcObject = stream;
    await video.play();
  } catch (e) {
    $("#start-err").textContent = "Camera unavailable: " + e.message;
    return;
  }
  $("#start").hidden = true;
  $("#bar").hidden = false;
  connect();
  requestAnimationFrame(tick);
}

function connect() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => { setHint(hint); status("Looking for your page…", "wait"); };
  ws.onmessage = (ev) => onReply(JSON.parse(ev.data));
  ws.onclose = () => { status("Disconnected. Reconnecting…", "err"); inFlight = false; setTimeout(connect, 1500); };
}

function setHint(level) {
  hint = level;
  document.querySelectorAll(".seg button").forEach((b) =>
    b.setAttribute("aria-checked", String(+b.dataset.hint === level)));
  if (ws && ws.readyState === 1) ws.send(JSON.stringify({ hint: level }));
}

// ---------------------------------------------------------------- fast loop

function sendFrame() {
  if (!ws || ws.readyState !== 1 || inFlight || !video.videoWidth) return;
  // Small frames for tracking; a full-resolution keyframe when the server is
  // ready to read, because handwriting needs pixels.
  const now = performance.now();
  const key = wantKeyframe && now - lastKeyframe > KEYFRAME_EVERY_MS;
  const width = key ? video.videoWidth : SEND_WIDTH;
  const s = width / video.videoWidth;
  canvas.width = width;
  canvas.height = Math.round(video.videoHeight * s);
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  inFlight = true;
  sentAt = now;
  if (key) { lastKeyframe = now; wantKeyframe = false; }
  canvas.toBlob((blob) => {
    if (!blob || ws.readyState !== 1) { inFlight = false; return; }
    blob.arrayBuffer().then((buf) => {
      const msg = new Uint8Array(buf.byteLength + 1);
      msg[0] = key ? 1 : 0;
      msg.set(new Uint8Array(buf), 1);
      ws.send(msg);
    });
  }, "image/jpeg", key ? 0.9 : 0.72);
}

function onReply(r) {
  if (r.hello) return;
  inFlight = false;
  rtt = 0.8 * rtt + 0.2 * (performance.now() - sentAt);
  if ("want_keyframe" in r) wantKeyframe = r.want_keyframe;
  const isKeyReply = !("want_keyframe" in r);
  if (r.page) {
    // Corners describe the frame we sent half a round trip ago; estimate each
    // corner's velocity so tick() can project the overlay to "now".
    const now = performance.now();
    if (prev && now - prevAt < 400) {
      const dt = Math.max(1, now - prevAt);
      const v = r.page.corners.map((p, i) => [(p[0] - prev[i][0]) / dt, (p[1] - prev[i][1]) / dt]);
      vel = vel ? vel.map((o, i) => [0.5 * o[0] + 0.5 * v[i][0], 0.5 * o[1] + 0.5 * v[i][1]]) : v;
    } else vel = null;
    prev = r.page.corners; prevAt = now;
    target = r.page.corners; targetAt = now; lostAt = 0;
  }
  else if (!isKeyReply && !lostAt) lostAt = performance.now();
  if (r.overlay && r.version !== lastVersion) { lastVersion = r.version; overlay = r.overlay; render(overlay); }

  if (r.error) status("Reader error: " + r.error, "err");
  else if (!r.page && !isKeyReply) status("Looking for your page…", "wait");
  else if (r.busy) status("Reading your working…", "busy");
  else if (!r.stable && !overlay) status("Hold still a moment…", "wait");
  else if (overlay) status(stateLabel(overlay.state), overlay.state);

  const t = r.timings || {};
  $("#hud").textContent = `track ${t.track_ms ?? "–"}ms · read ${t.read_ms ?? "–"}ms (${t.reader ?? "–"}) · rtt ${Math.round(rtt)}ms`;
}

function stateLabel(s) {
  return { waiting: "Waiting for working", error: "Found a slip", next: "Looking good", solved: "Solved!",
           unsupported: "Can't help with this one yet", unclear: "Can't read a line" }[s] || "Ready";
}

function status(text, kind) {
  $("#status-text").textContent = text;
  $("#status").dataset.kind = kind;
}

// Every animation frame: send a frame if none is in flight, ease the overlay
// toward the latest page position, and apply the perspective transform.
function tick() {
  sendFrame();
  if (lostAt && performance.now() - lostAt > 700) { target = null; shown = null; }
  if (target) {
    // Predict where the page is now: latency of the measurement (half the
    // round trip) plus time since it arrived, capped so a wrong guess can't fling it.
    const ahead = Math.min(150, rtt / 2 + (performance.now() - targetAt));
    const goal = vel && PREDICT ? target.map((p, i) => [p[0] + vel[i][0] * ahead, p[1] + vel[i][1] * ahead]) : target;
    shown = shown ? shown.map((p, i) => [p[0] + 0.6 * (goal[i][0] - p[0]), p[1] + 0.6 * (goal[i][1] - p[1])])
                  : goal.map((p) => [...p]);
    place(shown);
    host.style.opacity = 1;
  } else {
    host.style.opacity = 0;
  }
  requestAnimationFrame(tick);
}

// Map page corners (normalised to the video frame) to on-screen pixels,
// accounting for object-fit: contain letterboxing.
function place(corners) {
  const box = video.getBoundingClientRect();
  const vw = video.videoWidth, vh = video.videoHeight;
  if (!vw) return;
  const s = Math.min(box.width / vw, box.height / vh);
  const ox = (box.width - vw * s) / 2, oy = (box.height - vh * s) / 2;
  const dst = corners.map(([x, y]) => [ox + x * vw * s, oy + y * vh * s]);
  const src = [[0, 0], [PAGE[0], 0], [PAGE[0], PAGE[1]], [0, PAGE[1]]];
  svg.style.transform = Homography.toMatrix3d(Homography.homography(src, dst));
}

// ---------------------------------------------------------------- renderer

function el(tag, attrs = {}, parent = layer) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  parent.appendChild(e);
  return e;
}

// Slightly wobbly ellipse, so circles look hand-drawn like a teacher's pen.
function roughEllipse([x0, y0, x1, y1]) {
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, rx = (x1 - x0) / 2 + 14, ry = (y1 - y0) / 2 + 8;
  let d = "";
  for (let i = 0; i <= 40; i++) {
    const t = (i / 40) * Math.PI * 2.15 - 0.3;      // overshoot: pen doesn't close perfectly
    const w = 1 + 0.03 * Math.sin(i * 1.7);
    const x = cx + rx * w * Math.cos(t), y = cy + ry * w * Math.sin(t);
    d += (i ? " L" : "M") + x.toFixed(1) + "," + y.toFixed(1);
  }
  return d;
}

// Grow a clip rectangle left to right, so ghost ink appears as if written.
function revealWrite(rect, width, ms) {
  const t0 = performance.now() + 250;
  const step = (now) => {
    const k = Math.min(1, Math.max(0, (now - t0) / ms));
    rect.setAttribute("width", (width * k).toFixed(1));
    if (k < 1 && rect.isConnected) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function render(ov) {
  layer.replaceChildren();
  svg.querySelectorAll("defs clipPath").forEach((c) => c.remove());
  for (const it of ov.items) {
    const tone = it.tone || "hint";
    if (it.type === "circle") {
      const p = el("path", { d: roughEllipse(it.box), class: `stroke tone-${tone} draw` });
      p.style.setProperty("--len", p.getTotalLength());
    } else if (it.type === "highlight") {
      const [x0, y0, x1, y1] = it.box;
      el("rect", { x: x0 - 6, y: y0 - 6, width: x1 - x0 + 12, height: y1 - y0 + 12, rx: 8, class: `hl tone-fill-${tone}` });
    } else if (it.type === "check") {
      const [x, y] = it.at;
      const p = el("path", { d: `M${x},${y} l18,22 l40,-52`, class: `stroke tone-${tone} draw thick` });
      p.style.setProperty("--len", p.getTotalLength());
    } else if (it.type === "arrow") {
      el("line", { x1: it.from[0], y1: it.from[1], x2: it.to[0], y2: it.to[1], class: `stroke tone-${tone}`, "marker-end": "url(#arrowhead)" });
    } else if (it.type === "ghost_ink") {
      const t = el("text", { x: it.at[0], y: it.at[1], class: `ghost tone-fill-${tone}`, "font-size": it.size });
      t.textContent = it.text;
      // "Being written" reveal: a clip rectangle that grows left to right.
      const id = "clip" + Math.random().toString(36).slice(2);
      const bb = t.getBBox();
      const clip = el("clipPath", { id }, svg.querySelector("defs"));
      const r = el("rect", { x: bb.x - 4, y: bb.y - 10, width: 0, height: bb.height + 20 }, clip);
      t.setAttribute("clip-path", `url(#${id})`);
      revealWrite(r, bb.width + 8, 1100);
    } else if (it.type === "note") {
      const g = el("g", { class: `note tone-${tone}` });
      const t = el("text", { x: it.at[0] + 14, y: it.at[1] + 9, class: "note-text" }, g);
      t.textContent = it.text;
      const bb = t.getBBox();
      const bg = el("rect", { x: bb.x - 14, y: bb.y - 8, width: bb.width + 28, height: bb.height + 16, rx: 14, class: "note-bg" }, g);
      g.insertBefore(bg, t);
      if (it.target) {
        const ax = bb.x - 14, ay = bb.y + bb.height / 2;
        const lead = el("line", { x1: ax, y1: ay, x2: it.target[0], y2: it.target[1], class: `stroke thin tone-${tone}` }, g);
        g.insertBefore(lead, bg);
      }
    }
  }
  if (ov.say) {
    $("#say").textContent = ov.say;
    if ($("#speak").checked && ov.say !== lastSay && "speechSynthesis" in window) {
      speechSynthesis.cancel();
      speechSynthesis.speak(new SpeechSynthesisUtterance(ov.say));
    }
    lastSay = ov.say;
  }
}
