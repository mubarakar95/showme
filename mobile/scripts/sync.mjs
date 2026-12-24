// Brings the parts the app shares with the website into it: node scripts/sync.mjs (npm install runs it).
//   assets/pages/stage.html    the 3D tutorials (web/tutorial.js, web/tut), one file, works offline
//   assets/pages/engine.html   the maths checker: server/showme in Pyodide, the reader in ONNX Runtime Web
//   assets/pages/writer.html   what writes a new tutorial: the planner of server/showme in Pyodide
//   src/shared/*.js            plain functions the native screens call: the library search, the example hand, perspective
import { build } from "esbuild";
import { strToU8, zipSync } from "fflate";
import fs from "node:fs";
import path from "node:path";

const here = path.resolve(import.meta.dirname, ".."), root = path.resolve(here, "..");
const read = (f) => fs.readFileSync(path.join(root, f), "utf8"), b64 = (f) => fs.readFileSync(path.join(root, f)).toString("base64");
const write = (f, s) => { fs.mkdirSync(path.dirname(path.join(here, f)), { recursive: true }); fs.writeFileSync(path.join(here, f), s); };
// Every change has to find its place, so the app cannot quietly drift from the website.
const swap = (s, from, to, what) => { if (!s.includes(from)) throw new Error(`${what}: ${from} is gone`); return s.replace(from, () => to); };
const inline = (js) => js.replace(/<\/(script)/gi, "<\\/$1");
const page = (css, body) => `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no"><style>${css}</style></head><body>${body}</body></html>`;

const files = {
  "stage.js": (s) => swap(s, 'new URL("../vendor/room.exr", import.meta.url).href', "globalThis.FILES.room", "stage.js"),
  "hand.js": (s) => swap(swap(s, 'base + "hand-right.glb"', "globalThis.FILES.right", "hand.js"), 'base + "hand-left.glb"', "globalThis.FILES.left", "hand.js")
    .replace('new URL("../vendor/", import.meta.url).href', '""'),
};
const embed = { name: "embed", setup(b) { b.onLoad({ filter: /web\/tut\/(stage|hand)\.js$/ }, ({ path: p }) => ({ contents: files[path.basename(p)](fs.readFileSync(p, "utf8")), loader: "js" })); } };
const bundle = async (entry, plugins = []) => (await build({ entryPoints: [path.join(here, entry)], bundle: true, minify: true, format: "iife", target: ["chrome100", "safari16"], write: false, plugins, logLevel: "warning" })).outputFiles[0].text;

const css = (s) => s.slice(s.indexOf(".tut-stage {"));
write("assets/pages/stage.html", page(
  ":root{--ok:#30a46c;--hint:#3e63dd}html,body{margin:0;height:100%;font-family:Inter,system-ui,-apple-system,sans-serif;overflow:hidden;background:#cfc9bd;-webkit-user-select:none;user-select:none}" + css(read("web/chat.css"))
  + ".tut-head,.tut-safety,.tut-caption,.tut-controls,.tut-foot,.tut-list,.tut-load{display:none!important}.tut-stage{aspect-ratio:auto;height:56.25vw}",
  `<div id="tut"></div><script>globalThis.FILES=${JSON.stringify({ room: "data:application/octet-stream;base64," + b64("web/vendor/room.exr"), right: "data:model/gltf-binary;base64," + b64("web/vendor/hand-right.glb"), left: "data:model/gltf-binary;base64," + b64("web/vendor/hand-left.glb") })}</script><script>${inline(await bundle("pages/stage.js", [embed]))}</script>`));

const pack = (list) => {
  const packed = {};
  for (const pattern of JSON.parse(read(list))) {
    const dir = path.join("server/showme", path.dirname(pattern));
    const names = pattern.includes("*") ? fs.readdirSync(path.join(root, dir)).filter((n) => n.endsWith(".py")).sort() : [path.basename(pattern)];
    for (const n of names) packed[path.posix.join("showme", path.dirname(pattern), n)] = strToU8(read(path.join(dir, n)));
  }
  return Buffer.from(zipSync(packed)).toString("base64");
};
const holds = (o) => `<script>globalThis.PACKED=${JSON.stringify(o).replace(/<\//g, "<\\/")}</script>`;
const worker = swap(read("web/site/worker.js"), "const here = (f) => new URL(f, import.meta.url).href", "const here = (f) => FILES[f]", "worker.js");
write("assets/pages/engine.html", page("", `${holds({ worker, "engine.zip": pack("tools/engine_files.json"), "ocr.onnx": b64("models/ocr.onnx") })}<script>${inline(read("web/pad.js"))}</script><script>${inline(await bundle("pages/engine.js"))}</script>`));
const planner = swap(read("web/site/planner.js"), 'fetch(new URL("./planner.zip", import.meta.url))', 'fetch(FILES["planner.zip"])', "planner.js");
write("assets/pages/writer.html", page("", `${holds({ worker: planner, "planner.zip": pack("tools/planner_files.json") })}<script>${inline(await bundle("pages/writer.js"))}</script>`));

const note = "// Copied by scripts/sync.mjs. Change the original instead.\n";
const answer = read("web/site/api.js"), hand = read("web/pad.js");
write("src/shared/answer.js", note + answer.slice(0, answer.indexOf("\nlet lib;")) + "\n");
write("src/shared/handwriting.js", note + hand.slice(0, hand.indexOf("\nclass Pad")) + "\nexport { EXAMPLES, handwrite };\n");
write("src/shared/homography.js", note + swap(read("web/homography.js"), "window.Homography = { homography, toMatrix3d };", "export { homography };", "homography.js"));

const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const lib = JSON.parse(fs.readFileSync(path.join(here, "src/shared/library.json"), "utf8"));
const have = lib.items.map((t) => slug(t.title)).filter((s) => fs.existsSync(path.join(here, `assets/posters/${s}.jpg`)));
write("src/shared/posters.js", note + `export const posters = {\n${have.map((s) => `  "${s}": require("../../assets/posters/${s}.jpg"),`).join("\n")}\n};\n`);
for (const f of ["stage", "engine", "writer"]) console.log(`${f}.html ${(fs.statSync(path.join(here, `assets/pages/${f}.html`)).size / 1e6).toFixed(1)} MB`);
console.log(`${have.length} of ${lib.items.length} posters`);
