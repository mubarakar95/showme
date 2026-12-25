// docs/demo.mp4, and the moving picture at the top of the README (docs/img/demo.webp): two of the front page's films, with their words beside them.
//   node tools/film/demo.cjs      (after tools/film/hero.cjs; needs Playwright with Chromium, and ffmpeg)
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), { chromium } = require("playwright"), { execFile, execFileSync } = require("node:child_process"), run = require("node:util").promisify(execFile);
const root = path.join(__dirname, "../.."), hero = path.join(root, "web/site/media/hero"), docs = path.join(root, "docs"), ff = (...a) => execFileSync("ffmpeg", ["-v", "error", "-y", ...a], { stdio: "inherit" });
const films = JSON.parse(fs.readFileSync(path.join(hero, "films.json"), "utf8")), logo = fs.readFileSync(path.join(docs, "img/logo.svg"), "utf8");
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "demo-")), b = await chromium.launch(), g = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const sheet = async (file, bg, html, open) => {               // open: with a window on the right for the film, soft at its edge
    await g.setContent(`<link href="https://fonts.googleapis.com/css2?family=Mona+Sans:wdth,wght@75..125,200..900&display=block" rel="stylesheet"><style>body{margin:0;height:1080px;background:${open ? `linear-gradient(90deg,${bg} 840px,transparent 990px)` : bg};color:#13302c;font-family:"Mona Sans"}svg{position:absolute;left:80px;top:72px;height:56px}
      main{position:absolute;left:80px;top:0;height:1080px;width:760px;display:flex;flex-direction:column;justify-content:center}h1{margin:0;font-size:92px;line-height:.92;font-weight:800;font-stretch:75%;letter-spacing:-.03em;text-wrap:balance}p{margin:0 0 26px;font-size:30px;font-weight:650}</style>${logo}<main>${html}</main>`);
    await g.evaluate(() => document.fonts.ready); await g.waitForTimeout(250); await g.screenshot({ path: `${tmp}/${file}.png`, omitBackground: true });
  };
  const parts = [], jobs = [], still = (file, s) => { ff("-loop", "1", "-framerate", "30", "-t", String(s), "-i", `${tmp}/${file}.png`, "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "18", `${tmp}/${file}.mp4`); parts.push(file); };
  for (const [n, name] of ["tap", "pancakes"].entries()) {
    const f = films.find((x) => x.name === name); await sheet(`${n}`, f.bg, `<p>Someone asks</p><h1>“${f.ask}”</h1>`); still(`${n}`, 2.4);
    let from = 0;
    for (const [i, [to, say]] of f.steps.entries()) {
      const k = `${n}-${i}`; await sheet(k, f.bg, `<p>Step ${i + 1} of ${f.steps.length}</p><h1 style="font-size:${say.length > 90 ? 58 : say.length > 50 ? 68 : 84}px">${say}</h1>`, true);
      jobs.push(["-v", "error", "-y", "-ss", String(from), "-t", String(+(to - from).toFixed(2)), "-i", `${hero}/${name}.mp4`, "-loop", "1", "-framerate", "30", "-i", `${tmp}/${k}.png`, "-filter_complex", "[0]scale=1080:1080:flags=lanczos,pad=1920:1080:840:0[v];[v][1]overlay=0:0:shortest=1,format=yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "17", `${tmp}/${k}.mp4`]);
      parts.push(k); from = to;
    }
  }
  await sheet("end", "#b7dec3", `<h1>Ask how. Watch it done.</h1><p style="margin:36px 0 0">showme-writer.mubarakar95.workers.dev</p>`); still("end", 3); await b.close();
  await Promise.all([1, 2, 3].map(async () => { while (jobs.length) await run("ffmpeg", jobs.shift()); }));
  fs.writeFileSync(`${tmp}/list.txt`, parts.map((p) => `file '${p}.mp4'`).join("\n"));
  ff("-f", "concat", "-safe", "0", "-i", `${tmp}/list.txt`, "-c:v", "libx264", "-crf", "24", "-movflags", "+faststart", `${docs}/demo.mp4`);
  ff("-i", `${tmp}/0-6.mp4`, "-i", `${tmp}/1-8.mp4`, "-filter_complex", "[0][1]concat=n=2:v=1,fps=12,scale=960:-2:flags=lanczos", "-c:v", "libwebp", "-q:v", "66", "-loop", "0", "-compression_level", "6", `${docs}/img/demo.webp`);
  fs.rmSync(tmp, { recursive: true });
})().catch((e) => { console.error(e); process.exit(1); });
