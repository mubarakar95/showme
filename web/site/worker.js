// Runs ShowMe's homework engine in the browser: the Python of server/showme in Pyodide, its reader in ONNX Runtime Web.
const CDN = "https://cdn.jsdelivr.net/";
const PYODIDE = CDN + "pyodide/v314.0.8/full/", ORT = CDN + "npm/onnxruntime-web@1.31.1/dist/";
const here = (f) => new URL(f, import.meta.url).href, say = (progress) => postMessage({ progress });
let session, ort, reader, queue = [], busy = false;

async function start() {
  say("Loading Python (about 25 MB, first time only)…");
  const [{ loadPyodide }, ortModule, code, model] = await Promise.all([
    import(PYODIDE + "pyodide.mjs"), import(ORT + "ort.wasm.min.mjs"),
    ...["engine.zip", "ocr.onnx"].map((f) => fetch(here(f)).then((r) => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.arrayBuffer(); }))]);
  ort = ortModule;
  Object.assign(ort.env.wasm, { numThreads: 1, wasmPaths: ORT });
  const net = ort.InferenceSession.create(model, { executionProviders: ["wasm"] });
  const py = await loadPyodide({ indexURL: PYODIDE });
  say("Loading the handwriting reader…");
  await py.loadPackage(["numpy", "opencv-python", "sympy"]);
  py.unpackArchive(code, "zip");
  say("Starting…");
  session = py.runPython("from showme.browser import BrowserSession; BrowserSession()");
  reader = await net;
  postMessage({ ready: true });
}

async function handle(m) {
  if (typeof m === "string") { const c = JSON.parse(m); return "answer" in c ? session.answer(c.answer, c.text ?? undefined) : "hint" in c ? session.hint(c.hint) : null; }
  const got = session.begin(m), [reply, lines] = [got.get(0), got.get(1)];
  got.destroy();
  if (!lines) return reply;
  const a = lines.getBuffer("f32"), x = new ort.Tensor("float32", a.data.slice(), a.shape);
  a.release(); lines.destroy();
  try {
    const { logp } = await reader.run({ image: x }).then((o) => ({ logp: Object.values(o)[0] }));
    return session.finish(logp.data, logp.dims);
  } catch (e) { session.fail(String(e.message || e)); throw e; }
}

onmessage = async ({ data }) => {
  queue.push(data);
  if (busy) return;
  busy = true;
  while (queue.length) {
    let reply;
    try { await ready; reply = await handle(queue.shift()); } catch (e) { reply = JSON.stringify({ error: String(e.message || e).split("\n").slice(-2).join(" ").slice(0, 200) }); }
    if (reply) postMessage({ reply });
  }
  busy = false;
};
const ready = start();
ready.catch((e) => postMessage({ failed: String(e.message || e).slice(0, 200) }));
