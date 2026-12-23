// The maths checker behind the native screens: the website's worker (web/site/worker.js), and the pictures it reads.
//   in   { type: "pad", strokes }, "photo" { data: base64 or data URL }, "hint" { level }
//   out  { type: "up" }, "progress" { text }, "ready", "failed" { why }, "reply" { ...the engine's reply, size? }
import { post } from "./post.js";

const { Pad, PACKED } = window;
const bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const url = (what, type) => URL.createObjectURL(new Blob([what], { type }));
const files = Object.fromEntries(["engine.zip", "ocr.onnx"].map((f) => [f, url(bytes(PACKED[f]), "application/octet-stream")]));
const worker = new Worker(url(`const FILES = ${JSON.stringify(files)};\n${PACKED.worker}`, "text/javascript"), { type: "module" });
let size = null;

worker.onerror = (e) => post({ type: "failed", why: e.message || "This phone's browser engine is too old." });
worker.onmessage = ({ data }) => {
  if (data.progress) post({ type: "progress", text: data.progress });
  else if (data.failed) post({ type: "failed", why: data.failed });
  else if (data.ready) post({ type: "ready" });
  else post({ type: "reply", size, ...JSON.parse(data.reply) });
};

async function send(canvas, kind) {
  const jpg = await new Promise((ok) => canvas.toBlob(ok, "image/jpeg", 0.92)), m = new Uint8Array(jpg.size + 1);
  m[0] = kind; m.set(new Uint8Array(await jpg.arrayBuffer()), 1);
  worker.postMessage(m, [m.buffer]);
}

const commands = {
  pad({ strokes }) { size = null; return send(Pad.prototype.page.call(Object.assign(Object.create(Pad.prototype), { strokes })), 2); },
  async photo({ data }) {
    const raw = bytes(data.slice(data.indexOf(",") + 1)), img = await createImageBitmap(new Blob([raw]), { imageOrientation: "from-image" });
    const k = Math.min(1, 2000 / Math.max(img.width, img.height)), c = document.createElement("canvas");
    c.width = Math.round(img.width * k); c.height = Math.round(img.height * k); c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    size = [c.width, c.height];
    return send(c, 3);
  },
  hint({ level }) { worker.postMessage(JSON.stringify({ hint: level })); },
};
window.receive = (m) => Promise.resolve().then(() => commands[m.type]?.(m)).catch((e) => post({ type: "reply", error: String(e.message || e) }));
post({ type: "up" });
