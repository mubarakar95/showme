// ShowMe web client: camera, photo or writing pad -> server (fast + slow loop) -> SVG overlay pinned
// to the paper with a perspective transform.
"use strict";

const $ = (s) => document.querySelector(s);
const video = $("#video"), host = $("#overlay-host"), svg = $("#overlay"), layer = $("#items");
const NS = "http://www.w3.org/2000/svg";
const SEND_WIDTH = 640;          // frames are downscaled before sending
const PAGE = [1000, 1414];

let mode = "camera", pad = null, waiting = null;       // waiting: a still page to send as soon as the last one is answered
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

$("#start-btn").addEventListener("click", startCamera);
$("#write-btn").addEventListener("click", startPad);
$("#photo-btn").addEventListener("click", () => $("#photo-file").click());
document.querySelectorAll("#start button").forEach((b) => { b.disabled = false; });      // off in the page until here, so that no early click is lost
$("#photo-file").addEventListener("change", (e) => { if (e.target.files[0]) startPhoto(e.target.files[0]); e.target.value = ""; });
document.querySelectorAll("#pad-tools button").forEach((b) => b.addEventListener("click", () => {
  if (b.dataset.pad === "back") leave(); else pad?.[b.dataset.pad]?.();
}));
document.querySelectorAll(".seg button").forEach((b) =>
  b.addEventListener("click", () => setHint(+b.dataset.hint)));

async function startCamera() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
    });
    video.srcObject = stream;
    begin("camera");
    await video.play();
  } catch (e) {
    if (mode === "camera") leave();
    $("#start-err").textContent = "Camera unavailable: " + e.message;
    return;
  }
}

// The same page serves three ways in; what differs is the surface the drawings are pinned to.
function begin(how) {
  mode = how;
  $("#start").hidden = true; $("#bar").hidden = false; $("#start-err").textContent = ""; $("#say").textContent = ""; $("#ask").hidden = true;
  $("#video").hidden = how !== "camera"; $("#photo").hidden = how !== "photo"; $("#pad").hidden = how !== "pad";
  $("#pad-tools").hidden = how === "camera"; $("#pad-tools").classList.toggle("photo", how === "photo");
  overlay = null; layer.replaceChildren(); target = shown = prev = vel = null; host.style.opacity = 0;
  if (!ws) connect(); else status(READY[how], "wait");
  if (!tick.on) { tick.on = true; requestAnimationFrame(tick); }
}

function leave() {
  video.srcObject?.getTracks().forEach((t) => t.stop());
  video.srcObject = null; pad?.stop();
  mode = ""; target = shown = null; host.style.opacity = 0;
  $("#start").hidden = false; $("#bar").hidden = $("#pad-tools").hidden = $("#video").hidden = $("#photo").hidden = $("#pad").hidden = true;
}

const READY = { camera: "Looking for your page…", photo: "Reading the photo…", pad: "Write a line" };

function startPad() {
  begin("pad");
  pad ??= new Pad($("#pad"), (page) => sendStill(page, 2));
  pad.start();
}

async function startPhoto(file) {
  let img;
  try { img = await createImageBitmap(file, { imageOrientation: "from-image" }); } catch { $("#start-err").textContent = "That file isn't a picture I can open."; return; }
  const c = $("#photo"), k = Math.min(1, 2000 / Math.max(img.width, img.height));
  c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
  c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
  begin("photo");
  sendStill(c, 3);
}

// A page that doesn't move: sent once, whenever it has changed. Only the latest one matters.
function sendStill(surface, kind) {
  if (!ws || ws.readyState !== 1 || inFlight) { waiting = [surface, kind]; return; }
  waiting = null; inFlight = true; sentAt = performance.now();
  status("Reading your working…", "busy");
  surface.toBlob((blob) => post(blob, kind), "image/jpeg", 0.92);
}

function post(blob, kind) {
  if (!blob || ws.readyState !== 1) { inFlight = false; return; }
  blob.arrayBuffer().then((buf) => {
    const msg = new Uint8Array(buf.byteLength + 1);
    msg[0] = kind;
    msg.set(new Uint8Array(buf), 1);
    ws.send(msg);
  });
}

function connect() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  // On the website there is no server: the same code runs in a worker (site/local.js), which answers like a socket.
  ws = window.localSocket ? window.localSocket(status) : new WebSocket(`${proto}://${location.host}/ws`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => { setHint(hint); status(READY[mode] || "Ready", "wait"); if (waiting) sendStill(...waiting); };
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
  if (mode !== "camera" || !ws || ws.readyState !== 1 || inFlight || !video.videoWidth) return;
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
  canvas.toBlob((blob) => post(blob, key ? 1 : 0), "image/jpeg", key ? 0.9 : 0.72);
}

function onReply(r) {
  if (r.hello) return;
  if ("hint" in r) { show(r); return; }          // the same page, with more or less help
  inFlight = false;
  rtt = 0.8 * rtt + 0.2 * (performance.now() - sentAt);
  if ("want_keyframe" in r) wantKeyframe = r.want_keyframe;
  const isKeyReply = !("want_keyframe" in r);
  if (r.writing) lastKeyframe = performance.now() - KEYFRAME_EVERY_MS / 2;      // look again soon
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
  show(r);
  if (mode === "photo" && r.page) vel = null;
  if (waiting) sendStill(...waiting);

  if (r.error) status("Reader error: " + r.error, "err");
  else if (waiting || inFlight) status("Reading your working…", "busy");
  else if (!r.page && !isKeyReply) status("Looking for your page…", "wait");
  else if (r.busy) status("Reading your working…", "busy");
  else if (!r.stable && !overlay) status("Hold still a moment…", "wait");
  else if (overlay) status(stateLabel(overlay.state), overlay.state);

  const t = r.timings || {};
  $("#hud").textContent = [t.track_ms && `page found in ${t.track_ms} ms`, t.read_ms && `read in ${t.read_ms} ms (${t.reader})`, `answer in ${Math.round(rtt)} ms`].filter(Boolean).join(" · ");
}

function show(r) {
  if (!r.overlay || r.version === lastVersion) return;
  lastVersion = r.version; overlay = r.overlay; render(overlay);
  if ("hint" in r) status(stateLabel(overlay.state), overlay.state);
}

function stateLabel(s) {
  return { waiting: "Waiting for working", error: "Found a slip", next: "Looking good", solved: "Solved!",
           unsupported: "Can't help with this one yet", unclear: "Can't read a line", unsure: "Did I read that right?" }[s] || "Ready";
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
  if (mode === "pad") {
    const box = $("#pad").getBoundingClientRect(), k = box.width / PAGE[0];
    svg.style.transform = `translate(${box.left}px, ${box.top}px) scale(${k})`;
    host.style.opacity = 1;
  } else if (target) {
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
  const on = mode === "photo" ? $("#photo") : video, box = on.getBoundingClientRect();
  const vw = on.videoWidth || on.width, vh = on.videoHeight || on.height;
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

// A line the reader may have got wrong: the student says what it is, and it is never called a slip before that.
function question(q) {
  const box = $("#ask"), two = q && q.options.length > 1; box.hidden = !q; box.replaceChildren();
  for (const o of q ? [...q.options, null] : []) {
    const b = document.createElement("button"); b.type = "button"; b.textContent = o === null ? (two ? "Neither" : "No") : two ? o : "Yes";
    b.onclick = () => { box.hidden = true; ws.send(JSON.stringify({ answer: q.line, text: o })); }; box.append(b);
  }
}

function render(ov) {
  layer.replaceChildren(); question(ov.ask);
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
