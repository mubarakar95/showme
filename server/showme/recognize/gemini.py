"""Read handwritten maths with Google's Gemini vision API.

This is the 'teacher' recogniser: accurate but slow and paid. Later phases
distil it into a small local model trained on MathWriting plus our
synthetic pages.
"""
from __future__ import annotations

import base64
import json
import os

import cv2
import httpx
import numpy as np

from ..vision.page import PAGE_H, PAGE_W
from .base import ReadLine

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

PROMPT = """You are reading a student's handwritten maths working on a sheet of paper.
Transcribe every handwritten line of maths, top to bottom, exactly as written
(including mistakes; do NOT correct anything). Ignore printed ruling, doodles
and crossed-out text.

Write each line in plain ASCII maths: 2x + 3 = 11, x^2 - 5x + 6 = 0,
(x - 2)(x - 3) = 0, x = 2 or x = 3, x/2 + 1 = 4. Use ^ for powers, / for
fractions, * only if a multiplication sign is written.

For each line also give box_2d = [ymin, xmin, ymax, xmax], normalised to 0-1000
over the whole image."""

SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "text": {"type": "STRING"},
            "box_2d": {"type": "ARRAY", "items": {"type": "INTEGER"}},
        },
        "required": ["text"],
    },
}


class GeminiRecognizer:
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: float = 30.0):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("Set GEMINI_API_KEY to use the Gemini recogniser")
        # A '-latest' alias keeps working when Google retires a dated model.
        self.model = model or os.environ.get("SHOWME_GEMINI_MODEL", "gemini-flash-latest")
        self.client = httpx.Client(timeout=timeout)

    def read(self, page_bgr: np.ndarray) -> list[ReadLine]:
        small = cv2.resize(page_bgr, (PAGE_W * 3 // 4, PAGE_H * 3 // 4), interpolation=cv2.INTER_AREA)
        ok, jpg = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ok:
            return []
        body = {
            "contents": [{"parts": [
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpg.tobytes()).decode()}},
                {"text": PROMPT},
            ]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA, "temperature": 0},
        }
        r = self.client.post(API.format(model=self.model), json=body, headers={"x-goog-api-key": self.api_key})
        r.raise_for_status()
        return parse_response(r.json())


def parse_response(payload: dict) -> list[ReadLine]:
    try:
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
        items = json.loads(text)
    except (KeyError, IndexError, json.JSONDecodeError):
        return []
    out = []
    for it in items if isinstance(items, list) else []:
        t = str(it.get("text", "")).strip()
        if not t:
            continue
        box = None
        b = it.get("box_2d")
        if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b):
            ymin, xmin, ymax, xmax = b
            box = [int(xmin * PAGE_W / 1000), int(ymin * PAGE_H / 1000),
                   int(xmax * PAGE_W / 1000), int(ymax * PAGE_H / 1000)]
        out.append(ReadLine(t[:200], box))
    out.sort(key=lambda l: l.box[1] if l.box else 0)
    return out
