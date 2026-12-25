// The logo (web/logo.svg) as the pictures that browsers and phones ask for: node tools/logo.cjs   (needs Playwright with Chromium)
const fs = require("node:fs"), path = require("node:path"), { chromium } = require("playwright");
const at = (f) => path.join(__dirname, "..", f), mark = fs.readFileSync(at("web/logo.svg"), "utf8"), SAGE = "#b7dec3";
// file, size, background, how much of it the mark takes, corners
const ALL = [["web/site/media/icon.png", 256, SAGE, 0.58, 0.22], ["mobile/assets/site/icon-192.png", 192, SAGE, 0.54, 0], ["mobile/assets/site/icon-512.png", 512, SAGE, 0.54, 0], ["mobile/assets/icon.png", 1024, SAGE, 0.54, 0], ["mobile/assets/favicon.png", 96, SAGE, 0.62, 0.22],
  ["mobile/assets/android-icon-foreground.png", 1024, "transparent", 0.36, 0], ["mobile/assets/android-icon-monochrome.png", 1024, "transparent", 0.36, 0, true], ["mobile/assets/splash-icon.png", 1024, "transparent", 0.56, 0]];
// in one colour the finger stands free in its opening
const ONE = mark.replace(/#\w{6}/g, "#fff").replace(/(<path fill="currentColor".*?>).*?<\/g>/, '$1<path fill="#fff" d="M60 14.6H18a3.4 3.4 0 0 0 0 6.8H60z"/></g>');
(async () => {
  const b = await chromium.launch(), g = await b.newPage({ viewport: { width: 1024, height: 1024 } });
  for (const [f, n, bg, k, r, plain] of ALL) {
    await g.setContent(`<body style="margin:0"><div style="width:${n}px;height:${n}px;display:grid;place-items:center;background:${bg};border-radius:${n * r}px">${(plain ? ONE : mark).replace("<svg ", `<svg style="width:${n * k}px;height:${n * k}px" `)}</div>`);
    await g.screenshot({ path: at(f), clip: { x: 0, y: 0, width: n, height: n }, omitBackground: true });
  }
  await b.close();
})();
