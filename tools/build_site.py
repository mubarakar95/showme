"""Builds the website: ShowMe without a server, for any static host such as GitHub Pages.

  python tools/build_site.py site          then: python -m http.server -d site 8080

  index.html      the front page (web/site/index.html)
  ask.html        the chat, answering from the library
  checker.html    the maths checker: the same Python as the server's, running in the visitor's browser
  app/            with --app mobile/dist: the phone app (cd mobile && npm run site makes it)

Python for the browser (Pyodide) and ONNX Runtime Web come from a public CDN when a page first needs them; --cdn points somewhere else, for tests.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import zipfile
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme import planner, ready, things, tutor  # noqa: E402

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
    items = [{**t, "live": None} for t in [*tutor.library(), *ready.ready()]]          # there is no live camera coach on the website
    for t in items:
        t["intro"] = t["intro"].replace(" Each one is played below; you can also follow it live on your camera.", "")
    return {"items": items, "hazards": tutor.HAZARDS, "stop": sorted(tutor.STOP), "plain": sorted(tutor.PLAIN),
            "replies": {"empty": tutor.reply("")["reply"], "refusal": tutor.REFUSAL, "unknown": UNKNOWN, **LATER}, "writer": writer}


def prompts() -> dict:
    """writer/src/prompts.json: all that the writer can be asked."""
    return {"asks": planner.asks(), "hazards": tutor.HAZARDS}


# for Cloudflare: files named after what is in them can be kept for a year, the rest is asked for again
HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Content-Security-Policy: frame-ancestors 'self'
  Permissions-Policy: geolocation=(), microphone=()
/app/_expo/*
  Cache-Control: public, max-age=31536000, immutable
/app/assets/*
  Cache-Control: public, max-age=31536000, immutable
/app/sw.js
  Cache-Control: no-cache
"""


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


# on the front page, in this order: no two neighbours of one colour, in rows of four, three or two. The rest are in the chat
SHOWN = ["Fix a dripping tap", "Grow basil from seed", "Tie a bow tie", "Clean the filters of an AC that isn't cooling", "Oil a sewing machine", "Braid long hair", "Hang a picture on the wall", "Repot a house plant",
         "Tie your shoelaces", "Make coffee in a French press", "Cheese and tomato sandwich", "Change a flat car tyre", "Add memory to a desktop computer", "Cook pasta", "Change the batteries in a remote", "Replace a record player needle",
         "Clean a camera lens", "Hang a hammock between two trees", "Fix a toilet that keeps running", "Plant a tomato seedling", "Tie a Windsor knot", "Paint a wooden door", "Make pancakes"]
MOMENTS = json.loads((ROOT / "tools" / "film" / "moments.json").read_text())      # which step of a tutorial its picture shows


def papers() -> dict[str, dict]:
    """The colours of every tutorial, from web/tut/papers.js, which the player uses."""
    s = (WEB / "tut" / "papers.js").read_text()
    colours = {n: dict(re.findall(r'(\w+): "(#\w+)"', v)) for n, v in re.findall(r"^  (\w+): \{ (bg.*?) \}", s, re.M)}
    picked = {n: re.findall(r'"([^"]+)"', v) for n, v in re.findall(r"^  (\w+): \[(.*?)\],$", s, re.M)}
    return {t: next(colours[n] for n, starts in picked.items() if t.startswith(tuple(starts))) for t in MOMENTS}


def ready_things() -> list[dict]:
    """things.json: the ready-made things for the front page, each as its name, what else it is called and its pieces."""
    def slim(v):
        if isinstance(v, float):
            return round(v, 1 if abs(v) >= 2 else 2)
        return [slim(x) for x in v] if isinstance(v, list) else {k: slim(x) for k, x in v.items() if x not in (None, [], "")} if isinstance(v, dict) else v
    return [{"name": SAID.get(k, k.replace("_", " ")), "called": re.sub(r"^\\b\((.*)\)\(s\|es\)\?\\b$", r"\1", t["names"].pattern), "build": slim(things.make(k, "", "")[0])} for k, t in things.THINGS.items()]


SAID = {"window_ac": "window AC", "coffee_machine": "espresso machine", "desktop_pc": "desktop PC", "tv": "TV", "bbq": "barbecue", "sim_card": "SIM card", "printer_3d": "3D printer", "cpap_mask": "breathing mask", "lego": "toy bricks", "yo_yo": "yo-yo",
        "file_": "file", "zip_": "zip", "wall_": "wall"}


def home(s: str, **has: bool) -> str:
    """The front page. What stands between "with app" and "end" is only there when the site has the app, and so on:
    what is said about questions, for one, has to be true with a language model as well as without."""
    def keep(m: re.Match) -> str:
        return m[3] if has[m[2]] == (m[1] == "with") else ""
    s = re.sub(r"<!-- (with|without) (\w+) -->(.*?)<!-- end -->", keep, s, flags=re.S)
    items, colours = {t["title"]: t for t in [*tutor.library(), *ready.ready()]}, papers()
    jobs = []
    for t in SHOWN:
        f = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") + ".webp"
        c = colours[t]
        jobs.append(f'<li><a href="ask.html?q={quote(t)}" data-job="{escape(t)}" data-step="{MOMENTS[t][0]}" style="--c: {c["bg"]}"><img src="static/jobs/{f}" width="720" height="450" loading="lazy" alt="" /><span>{escape(t)}</span>'
                    f'<small>{len(items[t]["steps"])} steps</small></a></li>')
    jobs.append(f'<li><a class="all" href="ask.html"><b>See all {len(items)}</b></a></li>')
    for k, v in {"address": WRITER, "repo": REPO, "count": str(len(items)), "things": str(len(things.THINGS)), "jobs": "\n        ".join(jobs)}.items():
        s = s.replace(f"<!-- {k} -->", v)
    if "<!--" in s:
        raise SystemExit("index.html: " + s[s.index("<!--"):][:60])
    return s


def build(out: Path, cdn: str | None = None, writer: str = WRITER, app: Path | None = None) -> Path:
    if out.exists() and not (out / "static" / "library.json").exists() and any(out.iterdir()):
        raise SystemExit(f"{out} exists and isn't an earlier build of the site")
    shutil.rmtree(out, ignore_errors=True)
    static = out / "static"
    shutil.copytree(WEB, static, ignore=shutil.ignore_patterns("site", "*.html", "cook.*"))
    for f in ("api.js", "planner.js", "local.js", "worker.js", "home.js", "site.css"):
        shutil.copy(WEB / "site" / f, static / f)
    shutil.copytree(WEB / "site" / "media", static / "media")
    shutil.copy(ROOT / "models" / "ocr.onnx", static / "ocr.onnx")
    for f in ("worker.js", "planner.js") if cdn else ():
        (static / f).write_text((static / f).read_text().replace('"https://cdn.jsdelivr.net/"', json.dumps(cdn)))
    (static / "library.json").write_text(json.dumps(library(writer), ensure_ascii=False, separators=(",", ":")))
    (static / "things.json").write_text(json.dumps(ready_things(), ensure_ascii=False, separators=(",", ":")))
    pack(static / "planner.zip", PLANNER)
    pack(static / "engine.zip", ENGINE)
    if app:
        shutil.copytree(app, out / "app", ignore=shutil.ignore_patterns("404.html", "metadata.json"))
        shutil.copy(app / "404.html", out / "404.html")                 # so an address inside the app can be opened or reloaded
    else:
        for f in ("app.mp4", "app.jpg"):
            (static / "media" / f).unlink()
    front = home((WEB / "site" / "index.html").read_text(), writer=bool(writer), app=bool(app), code=CODE_IS_PUBLIC)
    shutil.copytree(WEB / "site" / "jobs", static / "jobs")
    (out / "index.html").write_text(front)
    asking = [("These are ready to watch.", "These are ready to watch. Ask for anything else and a language model writes it, in about a minute. Your question is sent to it.")] if writer else []
    (out / "ask.html").write_text(page(WEB / "chat.html", [*asking,
        ('<a class="brand" href="/chat"', '<a class="brand" href="./"'), ('"/static/site/media/', '"/static/media/'),
        ('<a href="/cook">Live camera</a>', '<a href="checker.html">Maths checker</a>')]))
    (out / "checker.html").write_text(page(WEB / "index.html", [
        ('<a class="home" href="/chat"', '<a class="home" href="./"'), ('"/static/site/media/', '"/static/media/'),
        ('<p class="small" id="start-err"></p>', '<p class="small" id="start-err"></p>\n      <p class="private">Runs in your browser. '
         "What you write, and what your camera sees, stays on your device.</p>"),
        ('  <script src="/static/pad.js"></script>', '  <script src="/static/local.js"></script>\n  <script src="/static/pad.js"></script>')]))
    if writer:
        shutil.copy(WEB / "site" / "status.html", out / "status.html")
    (out / ".nojekyll").touch()
    (out / "_headers").write_text(HEADERS)
    (out / "_redirects").write_text("/homework /checker 301\n/homework.html /checker 301\n")      # what the page was called; browsers may keep a redirect away from the old name
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=str(ROOT / "site"))
    ap.add_argument("--library", metavar="FILE", help="only write library.json there: the phone app keeps it as mobile/src/shared/library.json")
    ap.add_argument("--things", metavar="FILE", help="only write things.json there: the phone app keeps it as mobile/src/shared/things.json")
    ap.add_argument("--prompts", metavar="FILE", help="only write prompts.json there: the writer keeps it as writer/src/prompts.json")
    ap.add_argument("--writer", default=WRITER, help="the address of writer/, for tests")
    ap.add_argument("--app", type=Path, metavar="DIR", help="put the phone app on the site: mobile/dist, which npm run site makes")
    ap.add_argument("--cdn", help="where Pyodide and ONNX Runtime Web are, instead of cdn.jsdelivr.net")
    a = ap.parse_args()
    if a.library:
        Path(a.library).write_text(json.dumps(library(), ensure_ascii=False, separators=(",", ":")) + "\n")
    if a.things:
        Path(a.things).write_text(json.dumps(ready_things(), ensure_ascii=False, separators=(",", ":")) + "\n")
    if a.prompts:
        Path(a.prompts).write_text(json.dumps(prompts(), ensure_ascii=False, indent=1) + "\n")
    if a.library or a.things or a.prompts:
        raise SystemExit
    d = build(Path(a.out), a.cdn, a.writer, a.app)
    print(f"{d}: {sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) / 1e6:.1f} MB in {sum(f.is_file() for f in d.rglob('*'))} files")
