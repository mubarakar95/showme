// Writes a tutorial the library doesn't have, in the browser: the server's own Python (server/showme/planner.py) in Pyodide.
// Only the language model is somewhere else (writer/), because it is far too big for a web page.
const CDN = "https://cdn.jsdelivr.net/", PYODIDE = CDN + "pyodide/v314.0.8/full/";

const python = Promise.all([import(PYODIDE + "pyodide.mjs"), fetch(new URL("./planner.zip", import.meta.url)).then((r) => { if (!r.ok) throw new Error(`planner.zip: ${r.status}`); return r.arrayBuffer(); })])
  .then(async ([{ loadPyodide }, code]) => {
    const py = await loadPyodide({ indexURL: PYODIDE });
    py.unpackArchive(code, "zip");
    return py.runPython(`
import json
from showme import planner, tutor

async def write(message, ask, tell):
    async def call(a):
        return await ask(json.dumps(a))
    return json.dumps(tutor.written(await planner.awrite(message, call, lambda t: tell(json.dumps(t))), []))

write`);
  });
python.catch(() => {});                                     // reported when it is needed

onmessage = async ({ data: { message, writer } }) => {
  let trouble = null;                                       // why the last question got no answer
  const post = async (body) => {
    for (let go = 0; ; go++) {
      const r = await fetch(writer, { method: "POST", body }).then((x) => x.json(), () => ({ error: "failed" }));
      if (r.text !== undefined) return r.text;
      trouble = r.error;
      if (go || (r.error !== "busy" && r.error !== "failed")) throw new Error(r.error);
      await new Promise((done) => setTimeout(done, 1500));
    }
  };
  // the plan is always asked for first, and needs no Python: it is on its way while that loads
  const plan = post(JSON.stringify({ ask: "plan", blanks: { message } }));
  plan.catch(() => {});
  let first = plan;
  const ask = (a) => { const p = first ?? post(a); first = null; return p; };
  try {
    await plan;
    const write = await python;
    postMessage({ reply: JSON.parse(await write(message, ask, (t) => postMessage({ progress: JSON.parse(t) }))) });
  } catch (e) {
    console.warn(e);
    postMessage({ trouble: trouble ?? "failed" });
  }
};
