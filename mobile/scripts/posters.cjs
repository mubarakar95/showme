// Redraws assets/posters: one moment of each tutorial, without labels. node scripts/posters.cjs [parts of titles] (needs Playwright), then npm run sync
const fs = require("node:fs"), path = require("node:path"), { chromium } = require("playwright");
const at = (f) => path.join(__dirname, "..", f);
const MOMENTS = Object.entries(require("./moments.json")).map(([title, at]) => [title, ...at]);
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
(async () => {
  const lib = JSON.parse(fs.readFileSync(at("src/shared/library.json"), "utf8")).items, b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const one = async ([name, step, p]) => {
    const t = lib.find((x) => x.title.includes(name)), g = await b.newPage({ viewport: { width: 480, height: 270 }, deviceScaleFactor: 1.5 });
    const html = fs.readFileSync(at("assets/pages/stage.html"), "utf8").replace("<body>", "<body><script>window.said=[];window.ReactNativeWebView={postMessage:(s)=>said.push(JSON.parse(s))}</script>");
    await g.setContent(html); await g.addStyleTag({ content: ".tut-stage svg,.tut-words{display:none!important}" });
    await g.evaluate(({ t, step }) => receive({ type: "load", tutorial: t, step }), { t, step });
    await g.waitForFunction(() => said.some((m) => m.type === "ready"), null, { timeout: 60000 });
    if (!(await g.evaluate(() => said.find((m) => m.type === "ready").drawn))) throw new Error(t.title + ": not drawn");
    await g.evaluate((p) => receive({ type: "moment", p }), p); await g.waitForTimeout(200);
    await g.screenshot({ path: at(`assets/posters/${slug(t.title)}.jpg`), type: "jpeg", quality: 80 }); await g.close();
  };
  const only = process.argv.slice(2), todo = MOMENTS.filter(([n]) => !only.length || only.some((o) => n.includes(o))); await Promise.all([1, 2, 3].map(async () => { while (todo.length) await one(todo.shift()); }));
  await b.close();
})();
