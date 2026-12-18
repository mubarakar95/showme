"""ShowMe server: a WebSocket that takes camera frames and returns page
tracking (every frame) plus visual instructions (when the slow loop has
something new).

Run:  uvicorn showme.app:app --port 8000
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .homework import HomeworkSession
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
                continue
            data = msg.get("bytes")
            if not data or len(data) > MAX_FRAME_BYTES:
                continue
            # First byte: 0 = small tracking frame, 1 = full-resolution keyframe.
            keyframe = data[0] == 1
            frame = cv2.imdecode(np.frombuffer(data[1:], np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                continue
            reply = await asyncio.to_thread(session.on_frame, frame, keyframe)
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


app.mount("/static", StaticFiles(directory=WEB), name="static")
