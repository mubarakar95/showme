// The films at the top of the front page: whole jobs, from the first step to the last without a cut, drawn by the player of the tutorials at a
// size and smoothness that no visitor's computer has to manage. web/site/media/hero/<name>.mp4 (-small.mp4 for phones, .webm for browsers without H.264), and <name>.webp, its first picture.
//   node tools/film/hero.cjs [http://localhost:8000] [name]      about 25 minutes for all; KEEP=folder keeps the pictures, and then AGAIN=1 only packs them again
//       (needs the server running, Playwright with Chromium, and ffmpeg)
const fs = require("node:fs"), path = require("node:path"), { chromium } = require("playwright"), { spawn, execFileSync } = require("node:child_process");
const root = path.join(__dirname, "../.."), base = process.argv[2] || "http://localhost:8000", only = process.argv[3], out = process.env.OUT || path.join(root, "web/site/media/hero");
const lib = JSON.parse(fs.readFileSync(path.join(root, "mobile/src/shared/library.json"), "utf8")).items;
const FILMS = JSON.parse(fs.readFileSync(path.join(__dirname, "hero.json"), "utf8")), { size: SIZE, fps: FPS, seconds: STEP, waits: WAIT } = FILMS, from = +(process.env.FROM || 0), to = +(process.env.TO || 1e9), PARTS = +(process.env.PARTS || 4);

// when each step is over, in seconds: nothing moves while something is waited for, so that is shorter
const ends = (film) => { let s = 0; return lib.find((t) => t.title === film.title).steps.map((x) => (s = +(s + (["wait", "check"].includes(x.action) ? WAIT : STEP)).toFixed(2))); };

// one part of one film, as pictures on ffmpeg's doorstep
async function part(b, film, a, z, file) {
  const g = await b.newPage(); await g.goto(base + "/chat");
  await g.evaluate(async ([t, SIZE, FPS, ends, look, back]) => {
    const { Stage } = await import("/static/tut/stage.js"), { paper } = await import("/static/tut/papers.js"), c = paper(t.title), st = await Stage.create(t, c), n = t.steps.length;
    st.sun.shadow.mapSize.set(4096, 4096); Object.assign(st.look, look);
    const o = document.createElement("canvas"); o.width = o.height = SIZE; const x = o.getContext("2d"); x.imageSmoothingQuality = "high";
    // the camera's way through the whole job, with its jumps between two steps rounded off, so that it never cuts.
    // "back" in hero.json: how much further away it stands in a step, where a sleeve would come right in front of it
    const at = (sec) => { let i = 0; while (i < n - 1 && sec >= ends[i] - 1e-6) i++; const from = i ? ends[i - 1] : 0; st.draw(i, Math.min(0.9999, (sec - from) / (ends[i] - from))); };
    const way = []; for (let f = 0; f < ends[n - 1] * FPS; f++) { at(f / FPS); st.camera.translateZ(back[ends.findIndex((e) => f / FPS < e - 1e-6) + 1] ?? 0); const p = st.camera.position, q = st.camera.quaternion; way.push([p.x, p.y, p.z, q.x, q.y, q.z, q.w]); }
    const soft = (f) => { const o = [0, 0, 0, 0, 0, 0, 0], R = Math.round(FPS * 1.5); let all = 0; for (let d = -R; d <= R; d++) { const v = way[Math.max(0, Math.min(way.length - 1, f + d))], k = Math.exp(-((d / FPS / 0.5) ** 2) / 2), s = v[3] * way[f][3] + v[4] * way[f][4] + v[5] * way[f][5] + v[6] * way[f][6] < 0 ? -1 : 1; all += k; v.forEach((x, j) => { o[j] += x * k * (j > 2 ? s : 1); }); } return o.map((x) => x / all); };
    window.shot = (f) => {
      at(f / FPS); const v = soft(f); st.camera.position.set(v[0], v[1], v[2]); st.camera.quaternion.set(v[3], v[4], v[5], v[6]).normalize();
      x.fillStyle = c.bg; x.fillRect(0, 0, SIZE, SIZE); x.fillStyle = "rgba(255,255,255,.34)"; x.beginPath(); x.arc(SIZE / 2, SIZE * 0.47, SIZE * 0.42, 0, 7); x.fill();
      x.drawImage(st.render(SIZE, SIZE, 1.25), 0, 0, SIZE, SIZE); return o.toDataURL("image/jpeg", 0.97);
    };
  }, [lib.find((t) => t.title === film.title), SIZE, FPS, ends(film), film.look ?? { zoom: 1.08, y: 0.04 }, film.back ?? {}]);
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", FPS, "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "8", "-pix_fmt", "yuv444p", file], { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = a; f < z; f++) { const url = await g.evaluate((s) => window.shot(s), f); if (!ff.stdin.write(Buffer.from(url.slice(23), "base64"))) await new Promise((r) => ff.stdin.once("drain", r)); }
  ff.stdin.end(); await new Promise((r) => ff.on("close", r)); await g.close();
}
const colour = (title) => JSON.parse(execFileSync("python3", ["-c", "import sys, json; sys.path.insert(0, 'tools'); import build_site; print(json.dumps(build_site.papers()[sys.argv[1]]['bg']))", title], { cwd: root }));
(async () => {
  fs.mkdirSync(out, { recursive: true }); const all = process.env.KEEP || fs.mkdtempSync(path.join(process.env.TMPDIR || "/tmp", "hero-"));
  for (const film of FILMS.films.filter((x) => !only || x.name === only)) {
    const tmp = `${all}/${film.name}`; fs.mkdirSync(tmp, { recursive: true });
    const t0 = Date.now(), N = Math.min(to, Math.round(ends(film).at(-1) * FPS)), a = Math.min(from, N), cut = [...Array(PARTS + 1)].map((_, i) => a + Math.round(((N - a) * i) / PARTS));
    if (!process.env.AGAIN) await Promise.all(cut.slice(1).map(async (z, i) => { const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }); await part(b, film, cut[i], z, `${tmp}/${i}.mkv`); await b.close(); }));
    fs.writeFileSync(`${tmp}/list.txt`, cut.slice(1).map((_, i) => `file '${tmp}/${i}.mkv'`).join("\n"));
    // sRGB in, BT.709 out, and said so in the file: the paper in the film has the colour of the page around it
    const code = (w, crf, to) => execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", `${tmp}/list.txt`, "-vf", `scale=${w}:${w}:flags=lanczos:in_color_matrix=bt601:in_range=tv:out_color_matrix=bt709:out_range=tv,format=yuv420p`, "-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-crf", crf, "-g", FPS * 4, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart", to]);
    code(SIZE, 25, `${out}/${film.name}.mp4`); code(720, 25, `${out}/${film.name}-small.mp4`);
    // for browsers without H.264
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", `${out}/${film.name}.mp4`, "-vf", "scale=900:900:flags=lanczos", "-c:v", "libvpx-vp9", "-crf", "34", "-b:v", "0", "-row-mt", "1", "-cpu-used", "3", "-g", "120", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-an", `${out}/${film.name}.webm`]);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", `${tmp}/0.mkv`, "-frames:v", "1", "-c:v", "libwebp", "-q:v", "90", `${out}/${film.name}.webp`]);
    console.log(film.name, N - a, "pictures", Math.round((Date.now() - t0) / 1000), "s", (fs.statSync(`${out}/${film.name}.mp4`).size / 1e6).toFixed(1), "MB");
  }
  // what the page has to know: the colour, and what is said when
  if (!only) fs.writeFileSync(`${out}/films.json`, JSON.stringify(FILMS.films.map((f) => { const t = lib.find((x) => x.title === f.title), e = ends(f); return { name: f.name, title: f.title, said: f.said, ask: f.ask, bg: colour(f.title), steps: t.steps.map((s, i) => [e[i], s.say]) }; })) + "\n");
  if (!process.env.KEEP) fs.rmSync(all, { recursive: true });
})().catch((e) => { console.error(e); process.exit(1); });
