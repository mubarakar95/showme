// Makes the moving picture of the phone app on the front page (web/site/media/app.mp4 and app.jpg) and docs/img/mobile-app.jpg.
//   python3 tools/build_site.py www --app mobile/dist          serve www on some port, with app addresses answered by app/index.html, then
//   node tools/film/app.cjs http://127.0.0.1:8096 frames/      a numbered picture for every 1/20 s
//   node tools/film/app.cjs http://127.0.0.1:8096 --still      the five screens of the picture in the docs; the first and second ask the real writer
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const [, , ORIGIN, OUT] = process.argv, FPS = 20, SIZE = { width: 390, height: 800 };
// Every timer, animation frame and CSS animation in the page runs on a clock that is moved from here, so the film plays at the app's own speed
// however slow the computer that records it.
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
const open = () => chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });

async function film() {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await open(), page = await b.newPage({ viewport: SIZE, deviceScaleFactor: 544 / 390 });
  page.on("pageerror", (e) => console.log("page:", e.message)); await page.addInitScript(clock);
  await page.goto(`${ORIGIN}/app/`);
  let ms = 0, n = 0;
  const every = (fn, a) => Promise.all(page.frames().map((f) => f.evaluate(fn, a).catch(() => {})));
  const tick = async () => { ms += 1000 / FPS; await every((t) => window.tickTo?.(t), ms); };
  const settle = async (count) => { for (let i = 0; i < count; i++) { await tick(); await new Promise((r) => setTimeout(r, 40)); } };       // things that load, off the record
  const run = async (s, at) => { for (let i = 0; i < Math.round(s * FPS); i++) { await at?.(i); await tick(); await page.screenshot({ path: `${OUT}/${String(n++).padStart(5, "0")}.jpg`, type: "jpeg", quality: 95 }); } };
  const tap = async (button) => {                              // a dot where the finger comes down
    const r = await button.boundingBox(), x = r.x + r.width / 2, y = r.y + r.height / 2;
    await page.evaluate(([x, y]) => { const d = document.createElement("div"); d.id = "tap"; d.style.cssText = `position:fixed;left:${x - 24}px;top:${y - 24}px;width:48px;height:48px;border-radius:50%;background:#d9573f99;z-index:99;pointer-events:none`; document.body.append(d); }, [x, y]);
    await run(0.25); await button.click({ force: true, noWaitAfter: true }); await run(0.1); await page.evaluate(() => document.getElementById("tap").remove());
  };
  const button = (name) => page.getByRole("button", { name, exact: true }).last();
  await settle(60); await run(1.2);
  const box = page.getByLabel("What needs doing?").last(), words = "my tap is dripping"; await box.focus();
  await run(words.length / 10, async (i) => { if (i % 2 === 0) await box.fill(words.slice(0, i / 2 + 1)); }); await run(0.5);
  await tap(button("Show me")); await run(0.2); await settle(130); await run(1.8);
  await tap(button("Start")); await run(2.6);
  for (const s of [2.6, 2.6, 3]) { await tap(button("Next step")); await run(s); }
  console.log(n, "pictures"); await b.close();
}

async function still() {
  const b = await open(), shots = [], shot = async (g) => shots.push((await g.screenshot()).toString("base64"));
  const page = async () => { const g = await b.newPage({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 2 }); return g; };
  const g = await page(); await g.route("**/*workers.dev/**", async (r) => { await new Promise((f) => setTimeout(f, 9000)); r.continue(); });      // a kept answer comes at once, and the second picture is of the wait
  await g.goto(`${ORIGIN}/app/`); await g.waitForTimeout(3000); await shot(g);
  const q = g.getByLabel("What needs doing?").last(); await q.fill("how do I descale my kettle with lemon"); await q.press("Enter"); await g.waitForTimeout(5000); await shot(g);
  await g.waitForURL(/tutorial/, { timeout: 150_000 }); await g.waitForTimeout(5000); await g.getByRole("button", { name: "Start", exact: true }).click(); await g.waitForTimeout(500); await g.getByRole("button", { name: "Next step" }).click(); await g.waitForTimeout(2500); await shot(g);
  const w = await page(); await w.goto(`${ORIGIN}/app/tutorial/add-memory-to-a-desktop-computer`); await w.waitForTimeout(5000); await w.getByRole("button", { name: "Start", exact: true }).click(); for (let i = 0; i < 4; i++) await w.getByRole("button", { name: "Next step" }).click(); await w.waitForTimeout(3000); await shot(w);
  const d = await b.newPage({ viewport: { width: 390, height: 800 }, deviceScaleFactor: 2, colorScheme: "dark" }); await d.goto(`${ORIGIN}/app/tutorial/tie-a-bow-tie`); await d.waitForTimeout(5000); await d.getByRole("button", { name: "Start", exact: true }).click(); for (let i = 0; i < 6; i++) await d.getByRole("button", { name: "Next step" }).click(); await d.waitForTimeout(3000); await shot(d);
  const s = await b.newPage({ viewport: { width: 2764, height: 1160 } });
  await s.setContent(`<body style="margin:0;height:1160px;background:#b7dec3;display:flex;justify-content:center;align-items:center;gap:34px">${shots.map((x) => `<img src="data:image/png;base64,${x}" style="width:490px;border:11px solid #13302c;border-radius:56px;box-sizing:border-box">`).join("")}`); await s.waitForTimeout(500);
  await s.screenshot({ path: path.join(__dirname, "../../docs/img/mobile-app.jpg"), type: "jpeg", quality: 86 }); await b.close();
}

(OUT === "--still" ? still() : film()).catch((e) => { console.error(e); process.exit(1); });
