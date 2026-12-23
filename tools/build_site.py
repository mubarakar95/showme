"""Builds the website: ShowMe without a server, for any static host such as GitHub Pages.

  python tools/build_site.py site          then: python -m http.server -d site 8080

  index.html      the front page (web/site/index.html)
  ask.html        the chat, answering from the library
  homework.html   the maths checker: the same Python as the server's, running in the visitor's browser

Python for the browser (Pyodide) and ONNX Runtime Web come from a public CDN when the homework page first needs them;
--cdn points somewhere else, for tests.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme import tutor  # noqa: E402

WEB = ROOT / "web"
ENGINE = json.loads((ROOT / "tools" / "engine_files.json").read_text())      # the phone app packs the same (mobile/scripts/sync.mjs)
UNKNOWN = ("That one isn't in the library. This website only plays the tutorials below; run ShowMe yourself with a language "
           "model connected and it takes any request. These are ready to play now:")


def library() -> dict:
    """Everything site/api.js needs to answer as tutor.reply() does without a language model."""
    items = [{**t, "live": None} for t in tutor.library()]          # there is no live camera coach on the website
    for t in items:
        t["intro"] = t["intro"].replace(" Each one is played below; you can also follow it live on your camera.", "")
    return {"items": items, "hazards": tutor.HAZARDS, "stop": sorted(tutor.STOP),
            "replies": {"empty": tutor.reply("")["reply"], "refusal": tutor.REFUSAL, "unknown": UNKNOWN}}


def page(src: Path, changes: list[tuple[str, str]]) -> str:
    """A page of the app, for the website. Every change has to find its place, so that neither can drift from the other."""
    s = src.read_text()
    for old, new in [*changes, ('"/static/', '"static/')]:
        if old not in s:
            raise SystemExit(f"{src.name}: nothing to replace for {old!r}")
        s = s.replace(old, new)
    return s


def build(out: Path, cdn: str | None = None) -> Path:
    if out.exists() and not (out / "static" / "library.json").exists() and any(out.iterdir()):
        raise SystemExit(f"{out} exists and isn't an earlier build of the site")
    shutil.rmtree(out, ignore_errors=True)
    static = out / "static"
    shutil.copytree(WEB, static, ignore=shutil.ignore_patterns("site", "*.html", "cook.*"))
    for f in ("api.js", "local.js", "worker.js", "site.css"):
        shutil.copy(WEB / "site" / f, static / f)
    shutil.copytree(WEB / "site" / "media", static / "media")
    shutil.copy(ROOT / "models" / "ocr.onnx", static / "ocr.onnx")
    if cdn:
        s = (static / "worker.js").read_text()
        (static / "worker.js").write_text(s.replace('"https://cdn.jsdelivr.net/"', json.dumps(cdn)))
    (static / "library.json").write_text(json.dumps(library(), ensure_ascii=False, separators=(",", ":")))
    with zipfile.ZipFile(static / "engine.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for pat in ENGINE:
            for p in sorted((ROOT / "server" / "showme").glob(pat)):
                z.write(p, p.relative_to(ROOT / "server"))
    shutil.copy(WEB / "site" / "index.html", out / "index.html")
    (out / "ask.html").write_text(page(WEB / "chat.html", [
        ('<div class="brand">Show<span>Me</span>', '<div class="brand"><a href="./">Show<span>Me</span></a>'),
        ('<a class="toplink" href="/cook">Live camera →</a>', '<a class="toplink" href="homework.html">Maths checker →</a>'),
        ("\n        one step at a time. Recipes can then be followed live on your camera.", "\n        one step at a time.")]))
    (out / "homework.html").write_text(page(WEB / "index.html", [
        ("<h1>Show<span>Me</span></h1>", '<h1><a href="./">Show<span>Me</span></a></h1>'),
        ('<p class="small" id="start-err"></p>', '<p class="small" id="start-err"></p>\n      <p class="private">Runs in your browser. '
         "What you write, and what your camera sees, stays on your device.</p>"),
        ('  <script src="/static/pad.js"></script>', '  <script src="/static/local.js"></script>\n  <script src="/static/pad.js"></script>')]))
    (out / ".nojekyll").touch()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(ROOT / "site"))
    ap.add_argument("--library", metavar="FILE", help="only write library.json there: the phone app keeps it as mobile/src/shared/library.json")
    ap.add_argument("--cdn", help="where Pyodide and ONNX Runtime Web are, instead of cdn.jsdelivr.net")
    a = ap.parse_args()
    if a.library:
        Path(a.library).write_text(json.dumps(library(), ensure_ascii=False, separators=(",", ":")) + "\n")
        raise SystemExit
    d = build(Path(a.out), a.cdn)
    print(f"{d}: {sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) / 1e6:.1f} MB in {sum(f.is_file() for f in d.rglob('*'))} files")
