"""Builds the website: ShowMe without a server, for any static host such as GitHub Pages.

  python tools/build_site.py site          then: python -m http.server -d site 8080

  index.html      the front page (web/site/index.html)
  ask.html        the chat, answering from the library
  homework.html   the maths checker: the same Python as the server's, running in the visitor's browser
  app/            with --app mobile/dist: the phone app (cd mobile && npm run site makes it)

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
from showme import planner, tutor  # noqa: E402

WEB = ROOT / "web"
WRITER = "https://showme-writer.mubarakar95.workers.dev"          # writer/ on Cloudflare; with "" the website only answers from its library
REPO = "https://github.com/mubarakar95/showme"
CODE_IS_PUBLIC = False                                             # when it is, the website links to it
ENGINE = json.loads((ROOT / "tools" / "engine_files.json").read_text())      # the phone app packs the same (mobile/scripts/sync.mjs)
PLANNER = json.loads((ROOT / "tools" / "planner_files.json").read_text())    # what writes a tutorial in the browser (web/site/planner.js), and in the app
UNKNOWN = ("That one isn't in the library. This website only plays the tutorials below; run ShowMe yourself with a language "
           "model connected and it takes any request. These are ready to play now:")
LATER = {"day": "I've written all the new tutorials I can for today: the language model's free allowance is used up. It starts again at "
                "midnight UTC. These are ready to play now:",
         "minute": "That's a lot of questions in one minute. Give me a moment, then ask again. These are ready to play now:",
         "busy": "The language model is busy, so I couldn't write that one. Try again in a moment, or pick one of these:",
         "failed": "I couldn't write that one just now. Try again, or pick one of these:"}


def library(writer: str = WRITER) -> dict:
    """Everything site/api.js needs to answer as tutor.reply() does; ``writer`` is asked for what the library doesn't have."""
    items = [{**t, "live": None} for t in tutor.library()]          # there is no live camera coach on the website
    for t in items:
        t["intro"] = t["intro"].replace(" Each one is played below; you can also follow it live on your camera.", "")
    return {"items": items, "hazards": tutor.HAZARDS, "stop": sorted(tutor.STOP), "plain": sorted(tutor.PLAIN),
            "replies": {"empty": tutor.reply("")["reply"], "refusal": tutor.REFUSAL, "unknown": UNKNOWN, **LATER}, "writer": writer}


def prompts() -> dict:
    """writer/src/prompts.json: all that the writer can be asked."""
    return {"asks": planner.asks(), "hazards": tutor.HAZARDS}


def pack(to: Path, patterns: list[str]) -> None:
    with zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED) as z:
        for pat in patterns:
            for p in sorted((ROOT / "server" / "showme").glob(pat)):
                z.write(p, p.relative_to(ROOT / "server"))


def page(src: Path, changes: list[tuple[str, str]], app: bool = True) -> str:
    """A page of the app, for the website. Every change has to find its place, so that neither can drift from the other."""
    s = src.read_text()
    for old, new in [*changes, *([('"/static/', '"static/')] if app else [])]:
        if old not in s:
            raise SystemExit(f"{src.name}: nothing to replace for {old!r}")
        s = s.replace(old, new)
    return s


def build(out: Path, cdn: str | None = None, writer: str = WRITER, app: Path | None = None) -> Path:
    if out.exists() and not (out / "static" / "library.json").exists() and any(out.iterdir()):
        raise SystemExit(f"{out} exists and isn't an earlier build of the site")
    shutil.rmtree(out, ignore_errors=True)
    static = out / "static"
    shutil.copytree(WEB, static, ignore=shutil.ignore_patterns("site", "*.html", "cook.*"))
    for f in ("api.js", "planner.js", "local.js", "worker.js", "site.css"):
        shutil.copy(WEB / "site" / f, static / f)
    shutil.copytree(WEB / "site" / "media", static / "media")
    shutil.copy(ROOT / "models" / "ocr.onnx", static / "ocr.onnx")
    for f in ("worker.js", "planner.js") if cdn else ():
        (static / f).write_text((static / f).read_text().replace('"https://cdn.jsdelivr.net/"', json.dumps(cdn)))
    (static / "library.json").write_text(json.dumps(library(writer), ensure_ascii=False, separators=(",", ":")))
    pack(static / "engine.zip", ENGINE)
    pack(static / "planner.zip", PLANNER)
    # what is said about questions has to be true with a language model as well as without
    front = [("Both run in your browser: no account, no app, and nothing you write leaves your device.",
              "Both run in your browser: no account, no app. Your maths never leaves your device. A question that isn't in the library goes to a "
              "language model on Cloudflare, which doesn't keep it."),
             ("Fix a dripping tap, flip a pancake, tie a bow tie. Pick one of 27 jobs and watch hands do it in 3D, one step at a time.",
              "Fix a dripping tap, flip a pancake, tie a bow tie: 27 jobs are ready to watch in 3D, one step at a time. Ask for anything else, and "
              "a language model writes the steps and sketches them for you.")] if writer else []
    if not CODE_IS_PUBLIC:
        front += [(f'\n    <a class="code" href="{REPO}">Code on GitHub</a>', ""),
                  (f"""\n      <p>The methods and data, and what didn't work, are in the <a href="{REPO}/blob/main/docs/CASE_STUDY.md">case study</a>.</p>""", "")]
    if app:
        shutil.copytree(app, out / "app", ignore=shutil.ignore_patterns("404.html", "metadata.json"))
        shutil.copy(app / "404.html", out / "404.html")                 # so an address inside the app can be opened or reloaded
    else:
        s = (WEB / "site" / "index.html").read_text()
        front.append((s[s.index('    <a class="phone"'):s.index('    <section class="how">')], ""))
        for f in ("app.mp4", "app.jpg"):
            (static / "media" / f).unlink()
    asking = [("""\n      <div id="starters"></div>""", """\n      <p class="small">These are ready to play. Ask for anything else and a language model writes it, in about a minute; """
               """your question is sent to it.</p>\n      <div id="starters"></div>""")] if writer else []
    (out / "index.html").write_text(page(WEB / "site" / "index.html", front, app=False))
    (out / "ask.html").write_text(page(WEB / "chat.html", [*asking,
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
    ap.add_argument("--prompts", metavar="FILE", help="only write prompts.json there: the writer keeps it as writer/src/prompts.json")
    ap.add_argument("--writer", default=WRITER, help="the address of writer/, for tests")
    ap.add_argument("--app", type=Path, metavar="DIR", help="put the phone app on the site: mobile/dist, which npm run site makes")
    ap.add_argument("--cdn", help="where Pyodide and ONNX Runtime Web are, instead of cdn.jsdelivr.net")
    a = ap.parse_args()
    if a.library:
        Path(a.library).write_text(json.dumps(library(), ensure_ascii=False, separators=(",", ":")) + "\n")
    if a.prompts:
        Path(a.prompts).write_text(json.dumps(prompts(), ensure_ascii=False, indent=1) + "\n")
    if a.library or a.prompts:
        raise SystemExit
    d = build(Path(a.out), a.cdn, a.writer, a.app)
    print(f"{d}: {sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) / 1e6:.1f} MB in {sum(f.is_file() for f in d.rglob('*'))} files")
