// Works out typed maths in the browser: server/showme/maths in Pyodide.
const CDN = "https://cdn.jsdelivr.net/";
const PYODIDE = CDN + "pyodide/v314.0.8/full/";

async function start() {
  postMessage({ progress: "Loading the solver (about 15 MB, first time only)…" });
  const [{ loadPyodide }, code] = await Promise.all([import(PYODIDE + "pyodide.mjs"),
    fetch(new URL("maths.zip", import.meta.url)).then((r) => { if (!r.ok) throw new Error(`maths.zip: ${r.status}`); return r.arrayBuffer(); })]);
  const py = await loadPyodide({ indexURL: PYODIDE });
  await py.loadPackage("sympy");
  py.unpackArchive(code, "zip");
  return py.runPython("import json; from showme.maths.howto import answer; lambda q: json.dumps(answer(q))");
}

const ready = start();
ready.catch((e) => postMessage({ failed: String(e.message || e).slice(0, 200) }));
onmessage = async ({ data: { id, question } }) => {
  const answer = await ready;
  postMessage({ id, started: true });
  postMessage({ id, reply: answer(question) });
};
