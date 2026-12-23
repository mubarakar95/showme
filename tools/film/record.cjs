// Makes the demo film (docs/demo.mp4). With the server running on port 8000 and the phone app's pictures in a folder
// (library.png, tutorial.png, photo.png):
//   node tools/film/record.cjs homework frames/ shots/ [from] [to]      one scene, a numbered picture for every 1/30 s
//   ffmpeg -framerate 30 -i frames/%05d.jpg ...
// Every timer, animation frame and CSS animation in the page runs on a clock that this script moves by 1/30 s at a time,
// so the film plays at the app's own speed however slow the computer that records it.
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const FPS = 30;

function clock() {                                             // runs in every page and frame, before anything else
  const real = (window.real = { setTimeout: window.setTimeout.bind(window) });
  let now = 0, id = 1; const timers = new Map(); let frames = new Map(); const seen = new WeakMap(), T0 = Date.now();
  performance.now = () => now; Date.now = () => T0 + now;
  window.setTimeout = (f, ms = 0, ...a) => { timers.set(id, { f, a, at: now + (+ms || 0) }); return id++; };
  window.setInterval = (f, ms = 0, ...a) => { timers.set(id, { f, a, at: now + ms, every: ms }); return id++; };
  window.clearTimeout = window.clearInterval = (i) => timers.delete(i);
  window.requestAnimationFrame = (f) => { frames.set(id, f); return id++; }; window.cancelAnimationFrame = (i) => frames.delete(i);
  const into = Element.prototype.scrollIntoView; Element.prototype.scrollIntoView = function (o) { into.call(this, { ...o, behavior: "instant" }); };
  window.pose = () => { for (const a of document.getAnimations()) { if (!seen.has(a)) seen.set(a, now); a.pause(); a.currentTime = now - seen.get(a); } };
  window.tickTo = (t) => {
    now = t;
    for (const [i, x] of [...timers]) if (x.at <= now && timers.has(i)) { if (x.every) x.at = now + x.every; else timers.delete(i); x.f(...x.a); }
    const due = frames; frames = new Map(); for (const f of due.values()) f(now);
    window.pose();
  };
  void real;
}

(async () => {
  const [name, out, shots, from = 0, to = 1e9] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"] });
  const page = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on("pageerror", (e) => console.log("page:", e.message)); page.on("console", (m) => m.type() === "error" && console.log("console:", m.text()));
  await page.addInitScript(clock);
  const TYPE = { ".html": "text/html", ".js": "text/javascript", ".png": "image/png" };
  await page.route("**/film/**", (r) => {
    const p = new URL(r.request().url()).pathname.replace(/^\/film\//, ""), f = p.startsWith("shots/") ? path.join(shots, path.basename(p)) : path.join(__dirname, path.basename(p));
    return r.fulfill({ body: fs.readFileSync(f), contentType: TYPE[path.extname(f)] });
  });
  await page.goto("http://localhost:8000/film/film.html");
  await page.waitForFunction(() => window.film); await page.evaluate(() => document.fonts.ready);
  const every = (fn, a) => Promise.all(page.frames().map((f) => f.evaluate(fn, a).catch(() => {})));
  let ms = 0, setting = true; const pump = (async () => { while (setting) { await every((t) => window.tickTo?.(t), (ms += 33)); await new Promise((r) => setTimeout(r, 40)); } })();
  const length = await page.evaluate(async (n) => { await window.film[n].setup(); return window.film[n].length; }, name);
  await new Promise((r) => setTimeout(r, 800)); setting = false; await pump;
  const t0 = Date.now(), N = Math.min(to, Math.round(length * FPS));
  for (let i = 0; i < N; i++) {
    if (i < from && name !== "homework" && i > 0) continue;
    ms += 1000 / FPS;
    await page.evaluate(([n, t]) => window.film[n].at(t), [name, i / FPS]);
    await every((t) => window.tickTo?.(t), ms);
    await page.evaluate((n) => window.film[n].settled?.(), name); await every(() => window.pose?.());
    if (i >= from) await page.screenshot({ path: `${out}/${String(i).padStart(5, "0")}.jpg`, type: "jpeg", quality: 95 });
  }
  console.log(name, N, "pictures", Math.round((Date.now() - t0) / 1000), "s"); await b.close();
})();
