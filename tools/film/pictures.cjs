// The front page's and the chat's pictures, drawn by the player on the colours of web/tut/papers.js: every tutorial (web/site/jobs), the first
// scene of the front page, the two of "how it works" and the one shown when the page is shared.
//   node tools/film/pictures.cjs [http://localhost:8000] [part of a title]      (needs the server running, and Playwright with Chromium)
const fs = require("node:fs"), path = require("node:path"), { chromium } = require("playwright");
const root = path.join(__dirname, "../.."), base = process.argv[2] || "http://localhost:8000", only = process.argv[3], at = (f) => path.join(root, "web/site", f);
const lib = JSON.parse(fs.readFileSync(path.join(root, "mobile/src/shared/library.json"), "utf8")).items, moments = JSON.parse(fs.readFileSync(path.join(root, "tools/film/moments.json"), "utf8"));
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""), one = (t) => lib.find((x) => x.title === t);
const AC = "Clean the filters of an AC that isn't cooling", TAP = "Fix a dripping tap";
const jobs = Object.entries(moments).map(([t, [s, p]]) => ({ t: one(t), s, p, w: 720, h: 450, fill: true, look: { y: -0.05 }, out: `jobs/${slug(t)}.webp`, q: 0.82 }));
let shared; jobs.push({ t: one(TAP), s: 6, p: 0.55, w: 1000, h: 1000, look: { zoom: 1.14, y: 0.04 }, share: true, q: 0.9 }, { t: one(TAP), s: 6, p: 0.1, w: 1000, h: 1000, look: { zoom: 1.14, y: 0.04 }, out: "media/hero.webp", q: 0.82 },
  { t: one(AC), s: 1, p: 0.55, w: 900, h: 900, look: { zoom: 1.25 }, paper: "peach", out: "media/how-act.webp", q: 0.82 }, { thing: "air conditioner", w: 900, h: 900, paper: "blush", out: "media/how-thing.webp", q: 0.82 });
(async () => {
  for (const d of ["jobs"]) fs.mkdirSync(at(d), { recursive: true });
  const things = JSON.parse(require("node:child_process").execFileSync("python3", ["-c", "import sys, json; sys.path.insert(0, 'tools'); import build_site; print(json.dumps(build_site.ready_things()))"], { cwd: root, maxBuffer: 1 << 28 }));
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }), todo = jobs.filter((j) => !only || (j.t?.title ?? j.thing).includes(only));
  await Promise.all([1, 2, 3, 4].map(async () => {
    const g = await b.newPage(); await g.goto(base + "/chat");
    while (todo.length) {
      const j = todo.shift(); if (j.thing) j.build = things.find((x) => x.name === j.thing).build;
      const url = await g.evaluate(async (j) => {
        const { Stage } = await import("/static/tut/stage.js"), { Show } = await import("/static/tut/show.js"), P = await import("/static/tut/papers.js"), c = j.paper ? P.PAPERS[j.paper] : P.paper(j.t.title), k = 2;      // drawn at twice the size: smooth edges
        let pic; if (j.build) { const s = await Show.create(c); s.set(j.thing, j.build); pic = s.draw(j.w, j.h, k, { yaw: -28, tilt: 14, apart: 0.42, zoom: 1.12 }); } else { const s = await Stage.create(j.t, c); Object.assign(s.look, j.look); s.draw(j.s, j.p); pic = s.render(j.w, j.h, k); s.dispose(); }
        const o = document.createElement("canvas"); o.width = j.w; o.height = j.h; const x = o.getContext("2d"); x.imageSmoothingQuality = "high"; if (j.fill) { x.fillStyle = c.bg; x.fillRect(0, 0, j.w, j.h); } x.drawImage(pic, 0, 0, j.w, j.h); if (j.fill) { const f = x.createLinearGradient(0, 0, 0, j.h * 0.17); f.addColorStop(0, c.bg); f.addColorStop(1, c.bg + "00"); x.fillStyle = f; x.fillRect(0, 0, j.w, j.h * 0.17); } return o.toDataURL("image/webp", j.q);
      }, j);
      if (j.share) shared = url; else fs.writeFileSync(at(j.out), Buffer.from(url.split(",")[1], "base64"));
    }
  }));
  if (!only) {                                                                  // what is shown when the page is shared
    const g = await b.newPage({ viewport: { width: 1200, height: 630 } }), src = shared, logo = fs.readFileSync(path.join(root, "docs/img/logo.svg"), "utf8");
    await g.setContent(`<link href="https://fonts.googleapis.com/css2?family=Mona+Sans:wdth,wght@75..125,200..900&display=block" rel="stylesheet"><style>svg{position:absolute;left:56px;top:48px;height:58px}</style><body style="margin:0;background:#f7c8a6;color:#13302c;overflow:hidden;font-family:Mona Sans">${logo}
      <img src="${src}" style="position:absolute;right:-40px;top:-10px;width:690px;-webkit-mask:linear-gradient(90deg,transparent,#000 24%)"><p style="position:absolute;margin:0;left:52px;bottom:52px;font-size:150px;line-height:.86;font-weight:800;font-stretch:75%;letter-spacing:-.035em">Ask how.<br>Watch it<br>done.</p>`);
    await g.evaluate(() => document.fonts.ready); await g.waitForTimeout(500); await g.screenshot({ path: at("media/share.jpg"), quality: 86 });
  }
  await b.close();
})();
