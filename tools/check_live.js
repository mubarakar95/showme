// Opens the published website the way a visitor does: node tools/check_live.js [address]. It uses only what is in the library, so none of the language
// model's daily allowance. Needs Playwright with Chromium.
const { chromium } = require("playwright");
const base = (process.argv[2] || "https://showme-writer.mubarakar95.workers.dev").replace(/\/$/, "");
const fine = (ok, what) => { if (!ok) throw new Error(what); };

const checks = {
  "the front page, a question in its box, and the tutorial it leads to": async (page) => {
    await page.goto(base + "/"); fine(await page.locator("h1").isVisible(), "no heading");
    await page.locator("form input").first().fill("my ac is not cooling"); await page.keyboard.press("Enter");
    await page.locator(".tut-stage canvas").waitFor({ timeout: 60000 });
    await page.locator(".tut-head", { hasText: "AC" }).first().waitFor({ timeout: 60000 });
  },
  "the film on the front page, playing": async (page) => {
    await page.goto(base + "/"); await page.waitForFunction(() => document.querySelector(".scene video.on")?.currentTime > 0.5, null, { timeout: 60000 });
    await page.locator("[data-play]").click(); fine(await page.evaluate(() => document.querySelector(".scene video.on").paused), "it can't be paused");
  },
  "the maths page, with the example checked by the reader in the browser": async (page) => {
    await page.goto(base + "/checker"); await page.locator("#write-btn:enabled").click({ timeout: 120000 }); await page.locator('[data-pad="example"]').click();
    await page.locator("#items > *").first().waitFor({ state: "attached", timeout: 60000 }); fine((await page.locator("#say").textContent()).trim(), "it says nothing");
  },
  "the films, in parts as Safari wants them": async () => {
    const r = await fetch(base + "/static/media/hero/tap.mp4", { headers: { range: "bytes=0-99" } }); fine(r.status === 206 && (await r.arrayBuffer()).byteLength === 100, "sent whole: " + r.status);
  },
  "the phone app": async (page) => { await page.goto(base + "/app/"); await page.getByText("ShowMe").first().waitFor({ timeout: 60000 }); fine((await page.request.get(base + "/app/sw.js")).ok(), "no service worker"); },
  "the writer's status": async (page) => { const r = await (await page.request.get(base + "/api/status")).json(); fine(r.up === true && Array.isArray(r.days), JSON.stringify(r)); await page.goto(base + "/status.html"); await page.locator("h1", { hasText: /working|allowance/ }).waitFor(); },
};

(async () => {
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }); let bad = 0;
  await Promise.all(Object.entries(checks).map(async ([name, f]) => {
    const page = await b.newPage(), errors = []; page.on("pageerror", (e) => errors.push(e.message)); const t = Date.now();
    try { await f(page); fine(!errors.length, errors.join("; ")); console.log(`fine    ${name}, ${((Date.now() - t) / 1000).toFixed(1)} s`); } catch (e) { bad++; console.log(`PROBLEM ${name}: ${e.message}`); }
  }));
  await b.close(); process.exit(bad ? 1 : 0);
})();
