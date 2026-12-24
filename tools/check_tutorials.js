// Checks the 3D tutorials in a real browser: node tools/check_tutorials.js [http://localhost:8000]
// 1. every part, place and state the library's tutorials name exists in the drawn models;
// 2. every shape survives every action on a spread of targets (a model-written tutorial can ask for any mix).
// 3. things built from parts, for open requests, go from look to look under every action;
// 4. every ready-made thing (server/showme/things.py) is taken apart and put back, with tools and by hand.
// Needs the server running and Playwright with Chromium. Takes about a minute.
const { chromium } = require("playwright");
const things = JSON.parse(require("child_process").execFileSync("python3", [require("path").join(__dirname, "ready_things.py")], { maxBuffer: 1 << 28 }));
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
  const actions = ["place", "carry", "pour", "cut", "stir", "sprinkle", "rinse", "wipe", "twist", "press", "open", "remove", "insert", "heat", "wait", "check", "pump", "hit", "crack", "scoop", "flip", "stitch", "change", "shake", "tie"];
  const targets = ["pan", "plate", "board", "bowl", "cup", "sink", "tap", "wheel", "wall", "lamp", "planter", "stove", "box", "outlet", "bottle", "tube", "toilet", "door", "car", "fabric", "remote", "colander"];
  const n0 = targets.length, bad = {}; let n = 0; const fail = (e, what) => (bad[e.message] ??= []).push(what);
  for (let i = k; i < SHAPES.length; i += of) for (const [t, source] of [[targets[i % n0]], [targets[(i * 7 + 3) % n0]], [targets[(i * 5 + 9) % n0]], [targets[(i * 3 + 1) % n0], "model"], [["bread", "round"][i % 2], "model"]]) {
    const steps = [...actions.map((a) => ({ say: a, action: a, uses: ["x"], target: "y" })), ...actions.map((a) => ({ say: a, action: a, uses: [], target: "y" })), ...actions.flatMap((a) => [{ say: a, action: a, uses: ["x"], target: null }, { say: a, action: a, uses: [], target: null, words: "no" }, { say: a, action: a, uses: [], target: null }])];
    for (let b = 0; b < steps.length; b += 13) {
      const tut = { kind: "repair", source, objects: [{ id: "x", name: "thing", shape: SHAPES[i], color: "#aa3322" }, { id: "y", name: "target", shape: t, color: "" }], steps: steps.slice(b, b + 13) };
      let st; try { st = await Stage.create(tut); } catch (e) { fail(e, `${SHAPES[i]} on ${t} ${source || ""}`); continue; }
      tut.steps.forEach((s, j) => { for (const p of [0.05, 0.3, 0.6, 0.95]) { n++; try { st.draw(j, p); st.scene.traverse((o) => { if (isNaN(o.position.x + o.quaternion.x)) throw new Error("not a number"); }); } catch (e) { fail(e, `${SHAPES[i]} ${s.action} ${t} ${source || ""} ${p}`); } } });
      st.dispose();
    }
  }
  return { n, bad: Object.entries(bad).map(([k, v]) => `${k}: ${v.length} times, e.g. ${v.slice(0, 3).join("; ")}`) };
}

// a thing built from parts, in every form, going from look to look with every action, bare-handed and with a tool
async function built() {
  const { Stage } = await import("/static/tut/stage.js"), bad = {}; let n = 0;
  const forms = [["box", [8, 3, 6]], ["cylinder", [5, 12, 5]], ["cone", [6, 8, 6]], ["ball", [7, 7, 7]], ["ring", [9, 2, 9]], ["cup", [8, 9, 8]], ["sheet", [20, 0.1, 15]], ["cord", null], ["ribbon", null]];
  const actions = ["place", "pour", "cut", "stir", "sprinkle", "rinse", "wipe", "twist", "press", "open", "remove", "insert", "heat", "wait", "check", "scoop", "flip", "change", "shake", "tie"];
  for (const [f, size] of forms) for (const finish of ["wood", "glass", "cloth"]) {
    const line = { path: [[-10, 1, 0], [0, 6, 4], [10, 1, 0]], thick: 1, width: 4 }, p = { id: "p", form: f, color: "#aa5533", finish, ...(size ? { size, at: [0, size[1] / 2, 0], turn: [0, 0, 0] } : line) };
    const looks = { moved: { change: [size ? { id: "p", at: [6, size[1] / 2 + 3, 2], turn: [0, 30, 180] } : { id: "p", path: [[-4, 1, 0], [0, 2, 9], [3, 9, 0]] }, { id: "new", form: "ball", size: [3, 3, 3], at: [0, 9, 0], color: "#ffffff" }] }, less: { gone: ["new"], change: [] } };
    const mk = (id) => ({ id, name: id, shape: "custom", build: [p], looks }), S = [];
    for (const a of actions) { S.push({ say: a, action: a, uses: ["y"], target: "x" }, { say: a, action: a, uses: ["knife"], target: "x", after: { "x.look": "moved" } }, { say: a, action: a, uses: [], target: "x", after: { "x.look": "less" } }, { say: a, action: a, uses: ["x"], target: "plate" }); }
    S.push({ say: "w", action: "change", uses: [], target: "x", words: "no" });
    for (let b = 0; b < S.length; b += 14) {
      const tut = { kind: "craft", scene: ["table", "kitchen", "floor", "outdoors"][n % 4], source: "model", objects: [mk("x"), mk("y"), { id: "knife", name: "knife", shape: "knife" }, { id: "plate", name: "plate", shape: "plate" }], steps: S.slice(b, b + 14) };
      try { const st = await Stage.create(tut); tut.steps.forEach((s, j) => { for (const q of [0.3, 0.6, 0.95]) { n++; try { st.draw(j, q); st.scene.traverse((o) => { if (isNaN(o.position.x + o.quaternion.x)) throw new Error("not a number"); }); } catch (e) { (bad[e.message] ??= []).push(`${f} ${s.action} ${q}`); } } }); st.dispose(); } catch (e) { (bad[e.message] ??= []).push(f); }
    }
  }
  return { n, bad: Object.entries(bad).map(([k, v]) => `built things: ${k}: ${v.length} times, e.g. ${v.slice(0, 3).join("; ")}`) };
}

// the ready-made things: hands and tools have to come out near the part, and nothing may break
async function ready(list) {
  const { Stage } = await import("/static/tut/stage.js"), bad = {}; let n = 0; const fail = (m, what) => (bad[m] ??= []).push(what);
  for (const t of list) {
    let st; try { st = await Stage.create(t); } catch (e) { fail(e.message, t.title); continue; }
    t.steps.forEach((s, j) => { for (const p of [0.2, 0.6, 0.95]) { n++; try { st.draw(j, p); st.scene.traverse((o) => { if (isNaN(o.position.x + o.quaternion.x)) throw new Error("not a number"); }); if (s.at && !st.m.x.anchors[s.at]?.name) throw new Error("no such part"); } catch (e) { fail(e.message, `${t.title}: ${s.say} at ${p}`); } } });
    st.dispose();
  }
  return { n, bad: Object.entries(bad).map(([k, v]) => `ready-made things: ${k}: ${v.length} times, e.g. ${v.slice(0, 3).join("; ")}`) };
}

(async () => {
  // a browser each: its one thread for graphics is what takes the time. Never more of them at once than there are processors.
  const run = async (f, arg) => {
    const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }), p = await b.newPage();
    try { await p.goto(`${base}/chat`); return await p.evaluate(f, arg); } finally { await b.close(); }
  };
  const jobs = [[mixes, [0, 4]], [mixes, [1, 4]], [mixes, [2, 4]], [mixes, [3, 4]], [built], ...[0, 1, 2, 3].map((k) => [ready, things.filter((_, i) => i % 4 === k)]), [names]], out = jobs.map(() => null);
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(4, require("os").availableParallelism()) }, async () => { while (next < jobs.length) { const i = next++; out[i] = await run(...jobs[i]); } }));
  const a = out.pop(), m = out, bad = [...a.bad, ...m.flatMap((x) => x.bad)];
  console.log(`${a.n} named parts and states, ${m.reduce((s, x) => s + x.n, 0)} drawn moments: ${bad.length ? bad.length + " problems" : "all fine"}`);
  bad.forEach((x) => console.log(" -", x)); process.exit(bad.length ? 1 : 0);
})();
