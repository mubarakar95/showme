"""The website (tools/build_site.py): a build that lacks nothing, a chat that answers as the server does, and a maths checker
that is the server's own code, called in two halves."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import cv2
import numpy as np
import pytest

from showme import planner, ready, things, tutor
from showme.browser import BrowserSession
from showme.homework import SHOW, HomeworkSession
from showme.recognize.local import LocalRecognizer
from showme.synth import make_scene
from showme.vision.lines import _long_runs

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_site", ROOT / "tools/build_site.py")
build_site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_site)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return build_site.build(tmp_path_factory.mktemp("web") / "site")


def test_every_file_the_pages_ask_for_is_there(site):
    seen = 0
    for p in [*site.glob("*.html"), *site.glob("static/**/*.js"), *site.glob("static/*.css")]:
        text = p.read_text()
        assert '"/static/' not in text and "'/static/" not in text and '"/api/' not in text, p      # the site may live under a folder
        refs = re.findall(r'(?:src|href|poster)="([^"#:]+)"', text) if p.suffix == ".html" else []
        refs += [r for r in re.findall(r'(?:from |import\(|new URL\()"(\.[^"]+)"', text)] if p.suffix == ".js" and "vendor" not in p.parts else []
        for r in refs:
            assert (p.parent / r.split("?")[0]).exists(), (p.name, r)
            seen += 1
    assert seen > 30


def test_engine_runs_from_the_packed_files_alone(site, tmp_path):
    """The packed Python imports nothing that isn't packed or loaded in the browser."""
    code = ("import sys; sys.path.insert(0, sys.argv[1])\n"
            "for m in ('torch', 'onnxruntime', 'fastapi', 'httpx', 'uvicorn'): sys.modules[m] = None\n"
            "from showme.browser import BrowserSession; import showme; print(showme.__file__); BrowserSession()")
    r = subprocess.run([sys.executable, "-c", code, str(site / "static/engine.zip")], capture_output=True, text=True, cwd=tmp_path, check=False)
    assert r.returncode == 0, r.stderr
    assert "engine.zip" in r.stdout


ASKS = ["my tap is dripping", "how to tie a tie", "tie a bow", "how to tie a bow?", "tie a bow tie", "tie my tie for a wedding", "tie a windsor knot",
        "how do I tie a bowline", "tie a rope to a post", "tie a half windsor", "change a bike chain", "scramble an egg", "make chai for two", "", "   ",
        "Fix a gas leak", "replace the light switch", "work on the mains", "my brake caliper", "GAS boiler!", "hello", "a", "the", "1234", "(a+b)*c?",
        "change a flat tyre on my car", "hang a picture", "hang a door", "make pancakes", "grilled cheese sandwich", "sew on a button", "fix my toilet",
        "tie shoes", "how to untie a knot", "my door squeaks", "patch a hole in my jeans", "my old kitchen tap won't stop dripping", "CHANGE BATTERIES IN THE REMOTE", "repot a plant  please", "cook pasta", "café français"]


def node(code: str, given, *args: str):
    """What a piece of JavaScript says about ``given``."""
    r = subprocess.run(["node", "--input-type=module", "-e", "import fs from 'node:fs'; const given = JSON.parse(fs.readFileSync(0)), say = (x) => console.log(JSON.stringify(x));" + code, *args],
                       input=json.dumps(given), capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


needs_node = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")


@needs_node
def test_chat_answers_as_the_server_does(site, monkeypatch):
    for k in ("GEMINI_API_KEY", "SHOWME_LLM_URL"):
        monkeypatch.delenv(k, raising=False)
    lib = [*tutor.library(), *ready.ready()]
    asks = ASKS + [t["title"] for t in lib] + ["how do I " + t["title"].lower() for t in lib] + [" ".join(t.get("tags", [])[:2]) for t in lib] + [n for t in lib for n in t.get("not_for", [])]
    got = node(f"import {{ answer }} from '{(site / 'static/api.js').as_uri()}'; const lib = JSON.parse(fs.readFileSync(process.argv[1]));"
               "say(given.map((a) => { const r = answer(a, lib), s = answer(a, lib, true); return [r.tutorial?.title ?? null, !!r.refused, r.reply, s.tutorial?.title ?? null]; }))",
               asks, str(site / "static/library.json"))
    found = 0
    for ask, (title, refused, reply, strict) in zip(asks, got, strict=True):
        want = tutor.reply(ask)
        assert strict == (tutor.reply(ask, ask=lambda m: None)["tutorial"] or {}).get("title"), ask      # with a language model for the rest
        assert title == (want["tutorial"] or {}).get("title"), ask
        assert refused == want.get("refused", False), ask
        if refused or not ask.strip():
            assert reply == want["reply"], ask
        found += bool(title)
    assert found > 60


def in_browser(session: BrowserSession, message: bytes) -> dict:
    """What site/worker.js does, with the server's ONNX Runtime in place of the browser's."""
    reply, lines = session.begin(message)
    if lines is not None:
        logp = LocalRecognizer().session.run(None, {"image": lines})[0]
        reply = session.finish(logp.ravel(), logp.shape)
    return json.loads(reply)


def test_browser_session_gives_the_servers_answers():
    scene = make_scene(["2x + 3 = 11", "2x = 14"], seed=9)
    jpg = cv2.imencode(".jpg", scene.frame)[1].tobytes()
    server, here = HomeworkSession(LocalRecognizer()), BrowserSession()
    server.set_hint(SHOW)
    assert here.hint(SHOW) is None                       # nothing read yet, so nothing to say
    reply = server.on_still(cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR), "photo")
    got = in_browser(here, b"\x03" + jpg)
    assert got["page"] == reply["page"] and got["busy"] is False
    assert got["overlay"] == json.loads(json.dumps(server.overlay))
    assert json.loads(here.hint(0))["overlay"]["say"] == "Check this line: it doesn't follow from the one above." or got["overlay"]["state"] != "error"
    assert json.loads(here.begin(b"\x03not a picture")[0])["error"]


def test_empty_and_unchanged_pages_need_no_reading():
    page = np.full((1414, 1000, 3), 250, np.uint8)
    blank = b"\x02" + cv2.imencode(".jpg", page)[1].tobytes()
    s = BrowserSession()
    assert in_browser(s, blank)["overlay"]["state"] == "waiting"
    cv2.putText(page, "x = 4", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 3, (80, 40, 30), 5, cv2.LINE_AA)
    written = b"\x02" + cv2.imencode(".jpg", page)[1].tobytes()
    assert "overlay" in in_browser(s, written)
    reply, lines = s.begin(written)
    assert lines is None and "overlay" not in json.loads(reply)
    s.begin(blank)
    s.fail("no network")                                  # what the worker calls when the reader breaks down
    assert not s.session.busy and "overlay" in in_browser(s, written)


@pytest.mark.parametrize("size", [(166, 1), (1, 235), (7, 1), (1, 4)])
def test_long_runs_is_opencvs_opening(size):
    rng = np.random.default_rng(1)
    for _ in range(4):
        m = np.zeros((500, 400), np.uint8)
        for _ in range(25):
            x, y, a, b = rng.integers(0, 400), rng.integers(0, 500), rng.integers(1, 300), rng.integers(1, 6)
            w, h = (a, b) if rng.random() < 0.5 else (b, a)
            m[y:y + h, x:x + w] = 255
        assert (_long_runs(m, *size) == cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, size))).all()


def test_the_phone_app_has_todays_library():
    """mobile/src/shared/library.json is made by: python tools/build_site.py --library mobile/src/shared/library.json"""
    assert json.loads((ROOT / "mobile/src/shared/library.json").read_text()) == json.loads(json.dumps(build_site.library()))


# ---------------------------------------------------------------- anything the library doesn't have: writer/ and web/site/planner.js

QUESTIONS = [{"ask": "plan", "blanks": {"message": 'my "zip" is <<title>> stuck \\1 $& 100% {x}'}}, {"ask": "plan", "blanks": {"message": "é" * 600}, "again": True},
             {"ask": "build", "blanks": {"name": "zip", "title": "Free a zip", "color": "", "looks": planner.LOOKS.format(named="", list="- pull (open)")}},
             {"ask": "change", "blanks": {"name": "zip", "title": "Free a zip", "parts": '{"id": "a"}', "say": "Pull.", "shows": "open"}, "again": True},
             {"ask": "fold", "blanks": {"name": "paper", "shape": "a triangle", "w": "21", "d": "30", "before": "", "say": "Fold it.", "shows": "half"}}]


def test_the_site_says_where_a_question_goes(tmp_path):
    alone, asks = (build_site.build(tmp_path / n, writer=w) for n, w in (("alone", ""), ("asks", "https://w.example")))
    assert "goes to a language model" not in (alone / "index.html").read_text() and "sent to it" not in (alone / "ask.html").read_text()
    front, chat = (asks / "index.html").read_text(), (asks / "ask.html").read_text()
    assert "goes to a language model" in front and "question is sent to it" in chat
    assert json.loads((asks / "static/library.json").read_text())["writer"] == "https://w.example"


def test_the_phone_app_is_on_the_site_only_when_it_was_built(site, tmp_path):
    app = tmp_path / "dist"
    app.mkdir()
    for f in ("index.html", "404.html", "metadata.json"):
        (app / f).write_text(f)
    has = build_site.build(tmp_path / "has", app=app)
    assert 'href="app/"' in (has / "index.html").read_text() and (has / "static" / "media" / "app.mp4").exists()
    assert (has / "app" / "index.html").exists() and (has / "404.html").read_text() == "404.html"      # any address in the app can be reloaded
    assert not (has / "app" / "metadata.json").exists()
    assert 'href="app/"' not in (site / "index.html").read_text() and not (site / "static" / "media" / "app.mp4").exists()


def test_the_site_links_to_the_code_only_when_people_can_read_it(site, tmp_path, monkeypatch):
    assert build_site.REPO not in "".join(p.read_text() for p in site.glob("*.html"))
    monkeypatch.setattr(build_site, "CODE_IS_PUBLIC", True)
    assert (build_site.build(tmp_path / "public") / "index.html").read_text().count(build_site.REPO) == 2


def test_the_front_page_shows_jobs_that_are_there(site):
    front, titles = (site / "index.html").read_text(), {t["title"] for t in [*tutor.library(), *ready.ready()]}
    asked = [unquote(q) for q in re.findall(r'ask\.html\?q=([^"]+)"', front)]
    assert len(asked) == len(build_site.SHOWN) + 1 and set(asked) <= titles and f"{len(titles)} jobs" in front and "<!--" not in front
    assert set(build_site.MOMENTS) == titles == set(build_site.papers())              # each has a picture, on a colour
    assert {f.stem for f in (site / "static/jobs").glob("*.webp")} == {re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") for t in titles}


def test_what_the_front_page_acts_out_is_what_the_chat_answers(site):
    """static/media/hero is made by: node tools/film/hero.cjs"""
    at, items = site / "static/media/hero", {t["title"]: t for t in [*tutor.library(), *ready.ready()]}
    films, colours = json.loads((at / "films.json").read_text()), build_site.papers()
    assert len(films) == 3
    for f in films:
        t = items[f["title"]]
        assert [say for _, say in f["steps"]] == [s["say"] for s in t["steps"]], f["title"]                    # a changed job needs a new film
        assert tutor.reply(f["ask"])["tutorial"]["title"] == f["title"] and f["bg"] == colours[f["title"]]["bg"]
        assert [e for e, _ in f["steps"]] == sorted({e for e, _ in f["steps"]}) and all((at / (f["name"] + end)).exists() for end in (".mp4", "-small.mp4", ".webm", ".webp"))
    front = (site / "index.html").read_text()
    assert f"Step 1 of {len(films[0]['steps'])}</b> <span>{films[0]['steps'][0][1]}<" in front and f"hero/{films[0]['name']}.webp" in front
    assert "Fold a paper aeroplane" in items and "all ten steps" in front and len(items["Fold a paper aeroplane"]["steps"]) == 10


def test_the_front_page_has_every_ready_thing(site):
    here = json.loads((site / "static/things.json").read_text())
    assert len(here) == len(things.THINGS) == len({t["name"] for t in here}) and f"{len(here)} things" in (site / "index.html").read_text()
    for t in here:
        assert t["build"] and re.compile(rf"\b({t['called']})(s|es)?\b"), t["name"]
    reel = re.search(r"const REEL = \[(.*?)\]", (site / "static/home.js").read_text())[1]
    for n in re.findall(r'"(.+?)"', reel) + ["kettle", "drone", "piano"]:              # those it goes through, and those it suggests
        assert any(t["name"].lower() == n.lower() or re.search(rf"\b({t['called']})(s|es)?\b", n) for t in here), n


def test_the_phone_app_has_todays_things():
    """mobile/src/shared/things.json is made by: python tools/build_site.py --things mobile/src/shared/things.json"""
    assert json.loads((ROOT / "mobile/src/shared/things.json").read_text()) == json.loads(json.dumps(build_site.ready_things()))


def test_the_writer_has_todays_prompts():
    """writer/src/prompts.json is made by: python tools/build_site.py --prompts writer/src/prompts.json"""
    assert json.loads((ROOT / "writer/src/prompts.json").read_text()) == json.loads(json.dumps(build_site.prompts()))
    for a in planner.asks().values():
        assert set(planner.BLANK.findall(a["prompt"])) == set(a["longest"])


@needs_node
def test_the_writer_asks_what_the_server_asks():
    got = node(f"import {{ filled }} from '{(ROOT / 'writer/src/index.js').as_uri()}'; say(given.map(filled));", QUESTIONS)
    assert got == [planner.filled(q) for q in QUESTIONS]
    assert "<<title>>" in got[0] and "é" * 500 in got[1] and "é" * 501 not in got[1] and "too early" in got[1]


@needs_node
def test_the_writer_answers_only_what_it_is_for():
    plan = {"ask": "plan", "blanks": {"message": "my zip is stuck"}}
    home = {"origin": "https://mubarakar95.github.io"}
    cases = [["fine", plan, home, "ok"], ["not a browser", plan, {}, "ok"], ["the phone app", plan, {"origin": "https://localhost"}, "ok"], ["its own pages", plan, {"origin": "https://w.example"}, "ok"], ["no schema", plan, home, "plain"], ["used up", plan, home, "3036: You have used up your daily free allocation"],
             ["full", plan, home, "3040: Capacity temporarily exceeded, please try again."], ["broken", plan, home, "5007: No such model"], ["another site", plan, {"origin": "https://a.example"}, "ok"],
             ["gas", {"ask": "plan", "blanks": {"message": "fix a GAS leak"}}, home, "ok"], ["nothing", {"ask": "plan", "blanks": {"message": " "}}, home, "ok"],
             ["a chat", {"ask": "chat", "blanks": {"message": "hi"}}, home, "ok"], ["a trick", {"ask": "constructor", "blanks": {}}, home, "ok"], ["no blanks", {"ask": "plan", "blanks": None}, home, "ok"],
             ["long", {"ask": "build", "blanks": {"name": "x" * 40000}}, home, "ok"], ["eager", plan, home, "limit"]]
    got = node(f"import w from '{(ROOT / 'writer/src/index.js').as_uri()}'; console.warn = () => {{}}; const out = {{}};"
               """for (const [name, q, headers, how] of given) {
                 const run = async (model, b) => {
                   if (how === "plain" && b.response_format?.type === "json_schema") throw new Error("this model takes no schema");
                   if (!["ok", "plain", "limit"].includes(how)) throw new Error(how);
                   return { choices: [{ message: { content: `{"way": "${b.response_format?.type}"}` } }] };
                 };
                 const env = { MODEL: "m", SITES: "https://mubarakar95.github.io", AI: { run }, QUESTIONS: { limit: async () => ({ success: how !== "limit" }) } };
                 const r = await w.fetch(new Request("https://w.example", { method: "POST", headers, body: JSON.stringify(q) }), env);
                 out[name] = [r.status, await r.json(), r.headers.get("access-control-allow-origin")];
               }
               const page = await w.fetch(new Request("https://w.example/"), { SITES: "", ASSETS: { fetch: async (r) => new Response("page " + new URL(r.url).pathname) } });
               out.page = await page.text();
               say(out);""", cases)
    assert got["page"] == "page /" and got["its own pages"][0] == 200                  # the website is at the same address
    assert got["fine"] == [200, {"text": '{"way": "json_schema"}'}, home["origin"]] and got["not a browser"][0] == 200
    assert got["the phone app"][0] == 200 and got["the phone app"][2] == "https://localhost"
    assert got["no schema"][1] == {"text": '{"way": "json_object"}'}
    assert got["used up"][:2] == [429, {"error": "day"}] and got["eager"][:2] == [429, {"error": "minute"}]
    assert got["full"][:2] == got["broken"][:2] == [503, {"error": "busy"}]
    assert got["another site"] == [403, {"error": "site"}, "null"]
    assert all(got[k][:2] == [400, {"error": "ask"}] for k in ("gas", "nothing", "a chat", "a trick", "no blanks", "long"))


@needs_node
def test_the_writer_keeps_answers_but_not_questions():
    """The same question again is answered from what is kept, whatever its capitals and commas; what broke off or failed isn't kept; the counts say so."""
    asked = [["My zip is stuck!", "ok"], ["my zip is  stuck", "ok"], ["my zip is not stuck", "ok"], ["broken off", "half"], ["broken off", "ok"], ["used up", "3036: You have used up your daily free allocation"], ["used up", "ok"]]
    code = f"""const [writer, ledger] = {json.dumps([(ROOT / 'writer/src' / n).as_uri() for n in ('index.js', 'ledger.js')])};""" """
        import { readFileSync } from "node:fs"; import { DatabaseSync } from "node:sqlite";
        const source = readFileSync(new URL(ledger), "utf8").replace(/^import .*$/m, "class DurableObject {}").replace("constructor(ctx, env) {\\n    super(ctx, env);", "constructor(ctx) {\\n    super();");
        const { Ledger } = await import("data:text/javascript," + encodeURIComponent(source)), w = (await import(writer)).default; console.warn = () => {};
        const db = new DatabaseSync(":memory:"), sql = { exec: (q, ...v) => { const rows = db.prepare(q).all(...v); return { toArray: () => rows, [Symbol.iterator]: () => rows[Symbol.iterator]() }; } };
        const real = new Ledger({ storage: { sql } }), far = Object.fromEntries(["find", "keep", "note", "days"].map((k) => [k, async (...v) => real[k](...v)]));      // calls to it go over a network
        let n = 0, how; const run = async () => { n++; if (how === "half") return { response: '{"title": "a' }; if (how !== "ok") throw new Error(how); return { response: `{"n": ${n}}` }; };
        const env = { MODEL: "m", SITES: "", AI: { run }, LEDGER: { idFromName: (x) => x, get: () => far } }, texts = [];
        for (const [message, h] of given) {
          how = h; const later = [], r = await w.fetch(new Request("https://w.example", { method: "POST", body: JSON.stringify({ ask: "plan", blanks: { message } }) }), env, { waitUntil: (p) => later.push(p) });
          texts.push(await r.json()); await Promise.all(later);
        }
        const status = await (await w.fetch(new Request("https://w.example/api/status"), env)).json();
        const without = await (await w.fetch(new Request("https://w.example/api/status"), { MODEL: "m", SITES: "" })).json();
        const all = JSON.stringify([db.prepare("SELECT * FROM answers").all(), db.prepare("SELECT * FROM counts").all()]);
        real.keep("old", "{}"); db.exec("UPDATE answers SET at = 0 WHERE key = 'old'"); const old = real.find("old"); real.keep("new", "{}");
        say({ texts, status, without, zip: /zip|stuck/i.test(all), old, left: db.prepare("SELECT count(*) AS n FROM answers WHERE key = 'old'").get().n });"""
    got = node(code, asked)
    assert got["texts"] == [{"text": '{"n": 1}'}, {"text": '{"n": 1}'}, {"text": '{"n": 2}'}, {"text": '{"title": "a'}, {"text": '{"n": 4}'}, {"error": "day"}, {"text": '{"n": 6}'}]
    day = got["status"]["days"][0]
    assert len(got["status"]["days"]) == 1 and (day["questions"], day["kept"], day["used_up"], day["busy"], day["calls"]) == (7, 1, 1, 0, 5)
    assert got["without"] == {"up": True, "model": "m", "days": []}
    assert not got["zip"] and got["old"] is None and got["left"] == 0


def test_a_browser_writes_what_the_server_writes(site, tmp_path):
    """The packed planner runs without a server's libraries, and its one-thread way of asking gives the same tutorial."""
    code = """if 1:
        import asyncio, json, sys
        sys.path.insert(0, sys.argv[1])
        for m in ('torch', 'onnxruntime', 'fastapi', 'httpx', 'uvicorn', 'numpy', 'cv2', 'sympy'): sys.modules[m] = None
        from showme import planner, tutor
        card = {"parts": [{"id": "lid", "form": "box", "size": [9, 1, 9], "at": [0, 5, 0], "color": "#aa3322", "finish": "wood"}, {"id": "box", "form": "box", "size": [9, 4, 9], "at": [0, 2, 0], "color": "#aa3322", "finish": "wood"}]}
        plan = {"title": "Open it", "kind": "other", "intro": "", "scene": "table", "safety": [], "objects": [{"name": n, "shape": "custom", "color": "#aa3322"} for n in ("chest", "puzzle", "ghost")],
                "steps": [{"say": "Lift the lid.", "action": "open", "uses": [], "target": "chest", "becomes": "lid up"}, {"say": "Look at the puzzle.", "action": "check", "uses": [], "target": "puzzle"},
                          {"say": "Look at the ghost.", "action": "check", "uses": [], "target": "ghost"}]}
        def model(prompt):
            if "user asked" in prompt: return plan
            if "ghost" in prompt.split("(")[0]: raise OSError("no network")
            return card if "You build" in prompt else {"change": [{"id": "lid", "at": [0, 14, 0]}]}
        heard = []
        async def ask(a): return "```json" + json.dumps(model(planner.filled(a))) + "```"
        there = planner.write("open a chest", call=lambda prompt, schema: json.loads(json.dumps(model(prompt))))
        here = asyncio.run(planner.awrite("open a chest", ask, heard.append))
        assert here == there and here["steps"][0]["after"] and here["steps"][2]["words"], here
        assert heard[0]["steps"][0] == "Lift the lid." and heard[0]["of"] == 3 and heard[-1] == {"built": 3, "of": 3}, heard
        r = tutor.written(here, [])
        assert r["tutorial"]["source"] == "model" and "step 3 is in words only" in r["reply"], r
        print(planner.__file__)"""
    r = subprocess.run([sys.executable, "-c", code, str(site / "static/planner.zip")], capture_output=True, text=True, cwd=tmp_path, check=False)
    assert r.returncode == 0, r.stderr
    assert "planner.zip" in r.stdout


def test_the_chat_keeps_the_answer_above_the_ready_jobs_and_every_page_has_the_logo():
    web = Path(__file__).parents[1] / "web"
    chat = (web / "chat.html").read_text()
    assert chat.index('id="answer"') < chat.index('id="starters"')
    for page in ("chat.html", "index.html", "cook.html", "site/index.html", "site/status.html"):
        assert "logo.svg#word" in (web / page).read_text(), page
    assert 'id="word"' in (web / "logo.svg").read_text()


@needs_node
def test_a_film_is_sent_in_parts():
    """Safari asks for the first two bytes, and plays nothing when it is sent the whole file."""
    ask = """import w from "./writer/src/index.js";
      const env = { SITES: "", ASSETS: { fetch: async () => new Response("0123456789", { headers: { "content-type": "video/mp4", etag: "x" } }) } }, out = [];
      for (const [name, range] of [["a.mp4", "bytes=0-1"], ["a.mp4", "bytes=7-"], ["a.mp4", "bytes=-3"], ["a.mp4", "bytes=4-99"], ["a.mp4", "bytes=10-"], ["a.mp4", ""], ["a.webp", "bytes=0-1"]]) {
        const r = await w.fetch(new Request("https://w.example/static/media/" + name, range ? { headers: { range } } : {}), env); out.push([r.status, await r.text(), r.headers.get("content-range")]); }
      console.log(JSON.stringify(out));"""
    got = json.loads(subprocess.run(["node", "--input-type=module", "-e", ask], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert got == [[206, "01", "bytes 0-1/10"], [206, "789", "bytes 7-9/10"], [206, "789", "bytes 7-9/10"], [206, "456789", "bytes 4-9/10"],
                   [416, "", "bytes */10"], [200, "0123456789", None], [200, "0123456789", None]]


def test_the_maths_checker_can_be_found(site):
    """On the site and on the server; its old address leads to it."""
    front, chat, page = ((site / f).read_text() for f in ("index.html", "ask.html", "checker.html"))
    assert front.count('href="checker.html"') == 2 and 'href="checker.html"' in chat and "stays on your device" in page
    assert "/homework /checker 301" in (site / "_redirects").read_text()
    from showme.app import app
    assert {"/", "/chat", "/checker", "/ws"} <= {getattr(r, "path", "") for r in app.routes}


def test_the_front_page_film_can_always_be_started_and_the_fold_has_one_camera(site):
    front, js = (site / "index.html").read_text(), (site / "static/home.js").read_text()
    assert "data-play" in front and "key.onclick" in js                       # films that don't start by themselves: less motion asked for, or autoplay blocked
    fold = js[js.index("scrolling folds the paper"):js.index("a thing, taken apart")]
    assert "st.look.one = " in fold and "look.one" in (site / "static/tut/stage.js").read_text()      # not one that jumps back at every step
