"""The website (tools/build_site.py): a build that lacks nothing, a chat that answers as the server does, and a maths checker
that is the server's own code, called in two halves."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from showme import tutor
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
            assert (p.parent / r).exists(), (p.name, r)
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
        "tie shoes", "how to untie a knot", "my door squeaks", "CHANGE BATTERIES IN THE REMOTE", "repot a plant  please", "cook pasta", "café français"]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_chat_answers_as_the_server_does(site, monkeypatch):
    for k in ("GEMINI_API_KEY", "SHOWME_LLM_URL"):
        monkeypatch.delenv(k, raising=False)
    lib = tutor.library()
    asks = ASKS + [t["title"] for t in lib] + ["how do I " + t["title"].lower() for t in lib] + [" ".join(t.get("tags", [])[:2]) for t in lib] + [n for t in lib for n in t.get("not_for", [])]
    r = subprocess.run(["node", "--input-type=module", "-e",
                        f"import fs from 'node:fs'; import {{ answer }} from '{(site / 'static/api.js').as_uri()}'; const lib = JSON.parse(fs.readFileSync(process.argv[1]));"
                        "console.log(JSON.stringify(JSON.parse(process.argv[2]).map((a) => { const r = answer(a, lib); return [r.tutorial?.title ?? null, !!r.refused, r.reply]; })))",
                        str(site / "static/library.json"), json.dumps(asks)], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    found = 0
    for ask, (title, refused, reply) in zip(asks, json.loads(r.stdout), strict=True):
        want = tutor.reply(ask)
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
