// Checks the 3D tutorials in a real browser: node tools/check_tutorials.js [http://localhost:8000]
// 1. every part, place and state the library's tutorials name exists in the drawn models;
// 2. every shape survives every action on a spread of targets (a model-written tutorial can ask for any mix).
// Needs the server running and Playwright with Chromium. Takes about a minute.
const { chromium } = require("playwright");
const base = process.argv[2] || "http://localhost:8000";

async function names() {
  const { build } = await import("/static/tut/models.js"), bad = []; let n = 0;
  const check = (ok, ...what) => { n++; if (!ok) bad.push(what.join(" ")); };
  for (const t of await (await fetch("/api/tutorials?full=1")).json()) {
    const m = Object.fromEntries(t.objects.map((o) => [o.id, build(o)]));
    for (const o of t.objects) for (const [k, v] of Object.entries(o.parts || {})) check(m[o.id].parts[k]?.states[v], t.title, o.id, k, v);
    for (const s of t.steps) {
      if (s.at) check(m[s.target].anchors[s.at], t.title, s.id, s.at);
      for (const [k, v] of Object.entries(s.after || {})) {
        const [id, part] = k.split("."), [host, anchor] = v.split(".");
        check(part ? m[id].parts[part]?.states[v] : v === "rest" || v === "hidden" || m[host]?.anchors[anchor], t.title, s.id, k, v);
      }
    }
  }
  return { n, bad };
}

async function mixes([k, of]) {
  const { Stage } = await import("/static/tut/stage.js"), { SHAPES } = await import("/static/tut/models.js");
  const actions = ["place", "carry", "pour", "cut", "stir", "sprinkle", "rinse", "wipe", "twist", "press", "open", "remove", "insert", "heat", "wait", "check", "pump", "hit", "crack", "scoop", "flip", "stitch"];
  const targets = ["pan", "plate", "board", "bowl", "cup", "sink", "tap", "wheel", "wall", "lamp", "planter", "stove", "box", "outlet", "bottle", "tube", "toilet", "door", "car", "fabric", "remote", "colander"];
  const n0 = targets.length, bad = {}; let n = 0; const fail = (e, what) => (bad[e.message] ??= []).push(what);
  for (let i = k; i < SHAPES.length; i += of) for (const t of [targets[i % n0], targets[(i * 7 + 3) % n0], targets[(i * 5 + 9) % n0]]) {
    const steps = [...actions.map((a) => ({ say: a, action: a, uses: ["x"], target: "y" })), ...actions.map((a) => ({ say: a, action: a, uses: [], target: "y" })), { say: "x", action: "check", uses: ["x"], target: null }];
    for (let b = 0; b < steps.length; b += 13) {
      const tut = { kind: "repair", objects: [{ id: "x", name: "thing", shape: SHAPES[i], color: "#aa3322" }, { id: "y", name: "target", shape: t, color: "" }], steps: steps.slice(b, b + 13) };
      let st; try { st = await Stage.create(tut); } catch (e) { fail(e, `${SHAPES[i]} on ${t}`); continue; }
      tut.steps.forEach((s, j) => { for (const p of [0.05, 0.3, 0.6, 0.95]) { n++; try { st.draw(j, p); st.scene.traverse((o) => { if (isNaN(o.position.x + o.quaternion.x)) throw new Error("not a number"); }); } catch (e) { fail(e, `${SHAPES[i]} ${s.action} ${t} ${p}`); } } });
      st.dispose();
    }
  }
  return { n, bad: Object.entries(bad).map(([k, v]) => `${k}: ${v.length} times, e.g. ${v.slice(0, 3).join("; ")}`) };
}

(async () => {
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const run = async (f, arg) => { const p = await b.newPage(); await p.goto(`${base}/chat`); return p.evaluate(f, arg); };
  const [a, ...m] = await Promise.all([run(names), run(mixes, [0, 3]), run(mixes, [1, 3]), run(mixes, [2, 3])]);
  await b.close(); const bad = [...a.bad, ...m.flatMap((x) => x.bad)];
  console.log(`${a.n} named parts and states, ${m.reduce((s, x) => s + x.n, 0)} drawn moments: ${bad.length ? bad.length + " problems" : "all fine"}`);
  bad.forEach((x) => console.log(" -", x)); process.exit(bad.length ? 1 : 0);
})();
