// The front page's film (web/site/media/hero*.mp4): one step each of four tutorials, wide with room for the words on the left, and
// nearly square for phones. The questions and captions that go with it are in web/site/home.js.
//   python tools/build_site.py site && python -m http.server -d site 8080 &
//   node tools/film/hero.cjs http://127.0.0.1:8080 OUT          then: sh tools/film/hero.sh OUT
const { chromium } = require("playwright"), fs = require("fs");
const [url, out] = process.argv.slice(2), N = 112;
// title, step, how close (bigger: closer), and how far right and down of the middle, as parts of the picture
const CLIPS = [["isn't cooling", 1, 1.12, 0, 0.02], ["record player", 3, 0.86, 0.07, 0.03], ["Add memory", 3, 0.66, 0.03, 0.08], ["Repot a cactus", 5, 0.72, 0.04, 0.08]];
const SIZES = [["wide", 1600, 760, 0.2, 0.06], ["small", 800, 700, 0, 0]];
(async () => {
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }), jobs = [];
  for (const size of SIZES) { fs.mkdirSync(`${out}/${size[0]}`, { recursive: true }); CLIPS.forEach((clip, c) => { for (let k = 0; k < 3; k++) jobs.push([size, clip, c, k]); }); }
  await Promise.all([1, 2, 3].map(async () => {
    const p = await b.newPage(); await p.goto(`${url}/ask.html`, { waitUntil: "domcontentloaded" });
    for (let j; (j = jobs.shift());) {
      const [[name, W, H, x, y], [title, step, close, dx, dy], c, k] = j, z = 0.95 * close, sx = x ? x + dx : title === "record player" ? 0.13 : 0;
      await p.evaluate(async (title) => { const t = (await (await fetch("static/library.json")).json()).items.find((t) => t.title.includes(title)); window.s = await (await import("./static/tut/stage.js")).Stage.create(t); }, title);
      for (let i = k; i < N; i += 3) {
        const u = await p.evaluate(({ step, q, W, H, z, sx, sy }) => {
          s.draw(step, q); s.camera.setViewOffset(W * z, H * z, (W * z - W) / 2 - sx * W, (H * z - H) / 2 - sy * H, W, H);
          return s.render(W, H).toDataURL("image/jpeg", 0.93);
        }, { step, q: i / (N - 1), W, H, z, sx, sy: y + dy });
        fs.writeFileSync(`${out}/${name}/${c}_${String(i).padStart(3, "0")}.jpg`, Buffer.from(u.split(",")[1], "base64"));
      }
      await p.evaluate(() => s.dispose());
    }
  }));
  await b.close();
})();
