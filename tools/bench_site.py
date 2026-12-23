"""Does the website's homework checker, which runs in the browser, give the server's answers?

  python tools/build_site.py site && python -m http.server -d site 8080 &
  python tools/bench_site.py data/ocr_cache.pkl http://localhost:8080/ --pages 200       (needs Node.js and Playwright)

The benchmark's homework pages (showme/bench.py) go through both as photos, each one compressed once. Compared: the lines
read, the verdict against the truth, and the time in the browser. Writes docs/SITE_BENCHMARK.json.
"""
from __future__ import annotations

import argparse
import base64
import json
import pickle
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.bench import make_page  # noqa: E402
from showme.homework import HomeworkSession  # noqa: E402
from showme.ocr.metrics import norm  # noqa: E402
from showme.recognize.local import LocalRecognizer  # noqa: E402

RUN = """
const fs = require("fs"), { chromium } = require("playwright");
(async () => {
  const [url, dir] = process.argv.slice(1), pages = JSON.parse(fs.readFileSync(dir + "/pages.json")), b = await chromium.launch(), g = await b.newPage();
  await g.goto(url + "homework.html");
  await g.evaluate(() => new Promise((ok, no) => {
    const w = window.w = new Worker(new URL("static/worker.js", document.baseURI), { type: "module" });
    w.onmessage = ({ data }) => (data.ready ? ok() : data.failed && no(new Error(data.failed)));
  }));
  const out = [];
  for (const p of pages) out.push(await g.evaluate((p) => new Promise((ok) => {
    const s = atob(p), m = new Uint8Array(s.length + 1); m[0] = 3; for (let i = 0; i < s.length; i++) m[i + 1] = s.charCodeAt(i);
    const t = performance.now(); w.onmessage = ({ data }) => { const r = JSON.parse(data.reply); ok({ ms: performance.now() - t, lines: r.overlay?.lines, error: r.error }); }; w.postMessage(m, [m.buffer]);
  }), p));
  fs.writeFileSync(dir + "/out.json", JSON.stringify(out)); await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
"""


def verdict(lines: list[dict]) -> int | None:
    return next((i for i, x in enumerate(lines) if x["status"] == "error"), None)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cache")
    ap.add_argument("url")
    ap.add_argument("--pages", type=int, default=200)
    ap.add_argument("--seed", type=int, default=900_000)
    a = ap.parse_args()
    glyphs, cases, seed = pickle.loads(Path(a.cache).read_bytes())["glyphs"], [], a.seed
    while len(cases) < a.pages:
        c = make_page(glyphs, seed)
        seed += 1
        if c is not None:
            cases.append((c, cv2.imencode(".jpg", c.frame, [cv2.IMWRITE_JPEG_QUALITY, 92])[1]))
    native, reader = [], LocalRecognizer()
    for _, jpg in cases:
        s, t0 = HomeworkSession(reader), time.perf_counter()
        s.on_still(cv2.imdecode(jpg, cv2.IMREAD_COLOR), "photo")
        native.append({"lines": s.overlay["lines"], "ms": (time.perf_counter() - t0) * 1000})
    with tempfile.TemporaryDirectory() as d:
        Path(d, "pages.json").write_text(json.dumps([base64.b64encode(j.tobytes()).decode() for _, j in cases]))
        subprocess.run(["node", "-e", RUN, a.url, d], check=True)
        browser = json.loads(Path(d, "out.json").read_text())
    if bad := [r["error"] for r in browser if r.get("error")]:
        raise SystemExit(f"{len(bad)} pages failed in the browser: {bad[0]}")

    def score(rows: list[dict]) -> dict:
        total = sum(len(c.lines) for c, _ in cases)
        exact = sum(sum(norm(x["text"]) == norm(t) for x, t in zip(r["lines"], c.lines)) for r, (c, _) in zip(rows, cases))
        return {"verdict_correct": round(sum(verdict(r["lines"]) == c.first_error for r, (c, _) in zip(rows, cases)) / len(cases), 4),
                "line_exact": round(exact / total, 4), "ms_median": round(float(np.median([r["ms"] for r in rows])), 1)}

    same = sum([x["text"] for x in r["lines"]] == [x["text"] for x in n["lines"]] for r, n in zip(browser, native))
    out = {"pages": len(cases), "browser": score(browser), "server": score(native), "pages_read_the_same": same}
    (ROOT / "docs" / "SITE_BENCHMARK.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
