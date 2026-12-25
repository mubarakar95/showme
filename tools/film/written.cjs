// docs/img/open-requests.jpg: six steps from answers the language model wrote (evals/answers/), as today's code draws them.
//   node tools/film/written.cjs [http://localhost:8000] [out.jpg]      (needs the server running, and Playwright with Chromium)
const path = require("node:path"), { chromium } = require("playwright"), { execFileSync } = require("node:child_process");
const root = path.join(__dirname, "../.."), base = process.argv[2] || "http://localhost:8000", out = process.argv[3] || path.join(root, "docs/img/open-requests.jpg");
const SIX = [["change-a-duvet-cover", 3, 0.6], ["cut-an-onion", 5, 0.55], ["wrap-a-gift-box", 5, 0.62], ["unclog-the-bathroom-sink", 3, 0.6], ["iron-a-shirt", 5, 0.5], ["clean-the-microwave-with-lemon", 4, 0.62]];
const code = "import sys, json; sys.path.insert(0, 'server'); from showme import ready; a = ready.answers(); print(json.dumps([ready.replay(a[n])['tutorial'] for n in sys.argv[1:]]))";
(async () => {
  const all = JSON.parse(execFileSync("python3", ["-c", code, ...SIX.map((x) => x[0])], { cwd: root, maxBuffer: 1 << 28 }));
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const pics = await Promise.all(SIX.map(async ([, s, p], i) => {
    const g = await b.newPage(); await g.goto(base + "/chat");
    return g.evaluate(async ([t, s, p]) => {
      const { Stage } = await import("/static/tut/stage.js"), { paper } = await import("/static/tut/papers.js"), c = paper(t.title), S = await Stage.create(t, c), o = document.createElement("canvas"), x = o.getContext("2d");
      o.width = 1280; o.height = 800; x.fillStyle = c.bg; x.fillRect(0, 0, 1280, 800); S.draw(s, p); x.drawImage(S.render(1280, 800, 1), 0, 0, 1280, 800); return { src: o.toDataURL("image/jpeg", 0.95), title: t.title, say: t.steps[s].say, bg: c.bg };
    }, [all[i], s, p]);
  }));
  const g = await b.newPage({ viewport: { width: 1920, height: 1100 } });
  await g.setContent(`<style>body{margin:0;display:grid;grid-template-columns:repeat(3,640px);font:500 20px/1.35 "Mona Sans",sans-serif;color:#13302c}div{height:550px}img{width:640px;height:400px;display:block}p{margin:0;padding:18px 24px}b{display:block;font-size:24px}</style>
<link href="https://fonts.googleapis.com/css2?family=Mona+Sans:wght@500;800&display=block" rel="stylesheet">${pics.map((x) => `<div style="background:${x.bg}"><img src="${x.src}"><p><b>${x.title}</b>${x.say}</p></div>`).join("")}`);
  await g.waitForTimeout(1200); await g.screenshot({ path: out, type: "jpeg", quality: 86 }); await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
