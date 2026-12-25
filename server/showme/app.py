"""ShowMe server: a WebSocket that takes camera frames and returns page
tracking (every frame) plus visual instructions (when the slow loop has
something new).

Run:  uvicorn showme.app:app --port 8000
"""
from __future__ import annotations

import asyncio
import json
import os
import struct
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .homework import KINDS, HomeworkSession
from .recognize.base import OracleRecognizer, Recognizer

WEB = Path(__file__).resolve().parents[2] / "web"
MAX_FRAME_BYTES = 2_000_000


def make_recognizer() -> Recognizer:
    """local (default when the model file exists): our model, with Gemini as a
    fallback for unsure reads if GEMINI_API_KEY is set. gemini: Gemini only.
    oracle: fixed script, for tests."""
    from .recognize.local import DEFAULT_MODEL
    default = "local" if DEFAULT_MODEL.exists() else ("gemini" if os.environ.get("GEMINI_API_KEY") else "oracle")
    kind = os.environ.get("SHOWME_RECOGNIZER", default)
    if kind == "local":
        from .recognize.local import LocalRecognizer, RoutedRecognizer
        teacher = None
        if os.environ.get("GEMINI_API_KEY"):
            from .recognize.gemini import GeminiRecognizer
            teacher = GeminiRecognizer()
        return RoutedRecognizer(LocalRecognizer(), teacher)
    if kind == "gemini":
        from .recognize.gemini import GeminiRecognizer
        return GeminiRecognizer()
    if kind == "oracle":
        script = os.environ.get("SHOWME_ORACLE", "2x + 3 = 11|2x = 14|x = 7").split("|")
        return OracleRecognizer([s.strip() for s in script])
    raise RuntimeError(f"unknown SHOWME_RECOGNIZER={kind!r}")


app = FastAPI(title="ShowMe")


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse({"ok": True, "recognizer": make_recognizer().name})


@app.websocket("/ws")
async def ws(sock: WebSocket) -> None:
    await sock.accept()
    session = HomeworkSession(recognizer=make_recognizer())
    await sock.send_text(json.dumps({"hello": True, "recognizer": session.recognizer.name, "hint": session.hint}))
    sent_version = -1
    try:
        while True:
            msg = await sock.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            if msg.get("text"):
                ctl = json.loads(msg["text"])
                if "hint" in ctl:
                    session.set_hint(ctl["hint"])
                    if session.version != sent_version and session.overlay is not None:      # no frame may follow to carry it
                        await sock.send_text(json.dumps({"hint": session.hint, "version": session.version, "overlay": session.overlay}))
                        sent_version = session.version
                continue
            data = msg.get("bytes")
            if not data or len(data) > MAX_FRAME_BYTES:
                continue
            frame = cv2.imdecode(np.frombuffer(data[1:], np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                continue
            # First byte: 0 = small tracking frame, 1 = full-resolution keyframe, 2 = a page written on the screen, 3 = a photo.
            kind = data[0] if data[0] < len(KINDS) else 0
            reply = await asyncio.to_thread(session.on_frame, frame, kind == 1) if kind < 2 else \
                await asyncio.to_thread(session.on_still, frame, KINDS[kind])
            if session.version != sent_version and session.overlay is not None:
                reply["overlay"] = session.overlay
                sent_version = session.version
            reply["timings"] = session.timings
            if session.error:
                reply["error"] = session.error
            await sock.send_text(json.dumps(reply))
    except WebSocketDisconnect:
        pass


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB / "index.html")


# ---------------------------------------------------------------- cooking

@app.get("/cook")
def cook_page() -> FileResponse:
    return FileResponse(WEB / "cook.html")


# ---------------------------------------------------------------- chat tutorials

@app.get("/chat")
def chat_page() -> FileResponse:
    return FileResponse(WEB / "chat.html")


@app.get("/api/tutorials")
def tutorials(full: bool = False) -> JSONResponse:
    from .ready import ready
    from .tutor import library
    items = [*library(), *ready()]
    if full:
        return JSONResponse(items)
    return JSONResponse([{"title": t["title"], "kind": t["kind"], "steps": len(t["steps"]), "live": t["live"]}
                         for t in items])


@app.post("/api/chat")
async def chat(body: dict) -> JSONResponse:
    from .tutor import reply
    return JSONResponse(await asyncio.to_thread(reply, str(body.get("message", ""))))


# ---------------------------------------------------------------- maths, topic by topic

@app.get("/maths")
def maths_page() -> FileResponse:
    return FileResponse(WEB / "maths.html")


@app.get("/api/maths/topics")
def maths_topics() -> FileResponse:
    return FileResponse(Path(__file__).with_name("maths") / "library.json", media_type="application/json")


@app.get("/lectures")
def lectures_page() -> FileResponse:
    return FileResponse(WEB / "lectures.html")


@app.get("/api/maths/lectures")
def maths_lectures() -> JSONResponse:
    from .maths.lectures import index
    return JSONResponse(index())


@app.get("/api/maths/lectures/{id}")
def maths_lecture(id: str) -> JSONResponse:
    from .maths.lectures import lecture, topics
    return JSONResponse(lecture(id)) if id in topics() else JSONResponse({"error": "no such lecture"}, 404)


@app.post("/api/maths")
async def maths(body: dict) -> JSONResponse:
    from .maths.serve import ask
    return JSONResponse(await asyncio.to_thread(ask, str(body.get("question", ""))))


@app.get("/api/recipes")
def recipes() -> JSONResponse:
    from .cooking.engine import RECIPES, load_recipe
    out = []
    for p in sorted(RECIPES.glob("*.json")):
        r = load_recipe(p)
        out.append({"id": r.id, "name": r.name, "steps": len(r.steps), "objects": list(r.objects)})
    return JSONResponse(out)


def make_cooking(recipe_id: str, view: str = "phone", clock=None):
    """live (default): YOLOE + MediaPipe on the frames. sim: a simulated cook
    (frames from tools/make_cooking_video.py), for tests and demos.

    view "phone": the phone propped in front of the worktop (the app's detector). view "head": a head-mounted
    camera, as in the real-video tests (docs/EGO_DETECTOR.md): the egocentric class head on YOLOE-11m, with
    hand-object contact (hand-state classifier and a zoomed crop round each hand). With ``clock`` (a function
    returning the video's own time), detection runs in step on that clock, as tools/run_video.py does, so a
    video played in the browser gives the step tracker the timings it would see offline.
    Returns (session, before_frame hook)."""
    from .cooking.engine import load_recipe
    from .cooking.session import CookingSession
    recipe = load_recipe(recipe_id)
    kind = os.environ.get("SHOWME_COOK", "live")
    if kind == "sim":
        from .cooking.sim import Plan, perform
        from .cooking.simview import SimHands, SimPerception
        kind_, _, arg = os.environ.get("SHOWME_SIM_PLAN", "none").partition(":")
        plan = Plan(kind_, arg or None, arg or None)
        sim = SimPerception(perform(recipe, plan, seed=int(os.environ.get("SHOWME_SIM_SEED", "3"))))
        return CookingSession(recipe, sim, SimHands(sim), clock=sim.clock, background=False), sim.see
    from .scene.hands import HandTracker
    from .scene.objects import ObjectDetector
    timing = {"clock": clock, "background": False} if clock else {}
    if view == "head":
        from .scene.contact import Contact
        from .scene.objects import EGO_CLASS_CONF, EGO_DETECTOR
        det = ObjectDetector(recipe, weights=str(EGO_DETECTOR.parent / "yoloe-11m-seg.pt"), conf=0.15,
                             kitchen=str(EGO_DETECTOR), decoys=True, by_id=True, class_conf=EGO_CLASS_CONF)
        contact = Contact(str(EGO_DETECTOR.parent / "hand-state.pt"), 320)
        return CookingSession(recipe, det, HandTracker(), contact=contact, **timing), None
    return CookingSession(recipe, ObjectDetector(recipe), HandTracker(), **timing), None


@app.websocket("/ws/cook")
async def ws_cook(sock: WebSocket) -> None:
    await sock.accept()
    recipe_id = sock.query_params.get("recipe", "chai")
    view = sock.query_params.get("view", "phone")
    # clock=video: each frame carries its time in the video (a played file), and that time is the session's clock
    video_t = {"t": 0.0} if sock.query_params.get("clock") == "video" else None
    try:
        session, before = await asyncio.to_thread(make_cooking, recipe_id, view,
                                                  (lambda: video_t["t"]) if video_t else None)
    except Exception as e:
        await sock.send_text(json.dumps({"error": f"cannot start: {e}"}))
        await sock.close()
        return
    await sock.send_text(json.dumps({"hello": True, "recipe": session.recipe.name, "mode": "cook", "view": view,
                                     "steps": [{"id": s.id, "say": s.say} for s in session.recipe.steps]}))
    sent_version = -1

    def step(frame):
        if before:
            before(frame)
        return session.on_frame(frame)

    try:
        while True:
            msg = await sock.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            data = msg.get("bytes")
            if not data or len(data) > MAX_FRAME_BYTES:
                continue
            # byte 0: 0 = a JPEG follows; 1 = the frame's time in the video (float64, little-endian), then a JPEG
            body = data[1:]
            if data[0] == 1 and len(data) > 9:
                t = struct.unpack("<d", data[1:9])[0]
                if video_t is not None:
                    if t + 0.5 < video_t["t"]:     # the video went back (a seek or a loop): start again
                        session, before = await asyncio.to_thread(make_cooking, recipe_id, view, lambda: video_t["t"])
                        sent_version = -1
                    video_t["t"] = t
                body = data[9:]
            frame = cv2.imdecode(np.frombuffer(body, np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                continue
            reply = await asyncio.to_thread(step, frame)
            if session.version != sent_version and session.overlay is not None:
                reply["overlay"] = session.overlay
                sent_version = session.version
            reply["timings"] = session.timings
            reply["done"] = {k: round(v, 1) for k, v in session.tracker.done.items()}
            if video_t is not None:
                reply["t"] = round(video_t["t"], 3)
            if session.error:
                reply["error"] = session.error
            await sock.send_text(json.dumps(reply))
    except WebSocketDisconnect:
        pass


app.mount("/static", StaticFiles(directory=WEB), name="static")
if os.environ.get("SHOWME_MEDIA"):     # a local folder of videos to try (?video=/media/<file>); not part of the app
    app.mount("/media", StaticFiles(directory=os.environ["SHOWME_MEDIA"]), name="media")
