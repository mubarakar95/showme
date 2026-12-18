"""Homework track: watch a page of maths working and draw the next step on it.

Two speeds:
  fast loop  every frame   find the page, update page -> camera mapping
  slow loop  on new ink    flatten page, read lines, check, plan guidance
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

import numpy as np

from . import instructions as ins
from .reasoning.steps import Review, review
from .recognize.base import ReadLine, Recognizer
from .vision.lines import find_lines, ink_changed, ink_fingerprint
from .vision.page import PAGE_H, PAGE_W, PageTracker, detect_page, rectify

# Hint levels: how much the coach gives away.
MARKS, NUDGE, SHOW = 0, 1, 2

# Lines read with less confidence than this are treated as unclear: ShowMe
# asks for them to be rewritten instead of judging them. Chosen on held-out
# pages: it flags 0.1% of correct reads and catches garbage from
# out-of-domain images (docs/MODEL_CARD.md).
UNCLEAR = 0.5
UNCLEAR_TEXT = "?"  # never parses, so the checker marks the line unreadable


def checkable_texts(lines: list[ReadLine]) -> list[str]:
    return [UNCLEAR_TEXT if (l.confidence is not None and l.confidence < UNCLEAR) else l.text for l in lines]


def _attach_boxes(lines: list[ReadLine], page_bgr: np.ndarray) -> list[list[int]]:
    """Use the recogniser's boxes; fill gaps from our own line finder."""
    found = [b.as_list() for b in find_lines(page_bgr)]
    out = []
    for i, line in enumerate(lines):
        if line.box:
            out.append(line.box)
        elif i < len(found):
            out.append(found[i])
        else:  # guess below the previous line
            prev = out[-1] if out else [150, 150, 600, 200]
            gap = max(60, int(1.6 * (prev[3] - prev[1])))
            out.append([prev[0], prev[1] + gap, prev[2], prev[3] + gap])
    return out


def plan_overlay(texts: list[str], boxes: list[list[int]], hint: int = NUDGE) -> tuple[dict, Review]:
    """Turn checked working into visual instructions in page coordinates."""
    rv = review(texts)
    items: list[dict] = []
    say = ""
    if not texts:
        return ins.overlay([], "page", "Write the problem on the page and I'll follow along.",
                           state="waiting"), rv

    heights = [b[3] - b[1] for b in boxes] or [50]
    line_h = int(np.median(heights))
    gaps = [boxes[i + 1][1] - boxes[i][1] for i in range(len(boxes) - 1)]
    pitch = int(np.median(gaps)) if gaps else int(2.4 * line_h)
    # Boxes are tight ink bounds (about cap height); a font size is ~1.6x that.
    ink_size = max(40, int(line_h * 1.6))
    margin_x = PAGE_W - 40

    unclear = [r.index for r in rv.lines if r.status == "unreadable" and r.index < len(boxes)]
    for i in unclear:
        items.append(ins.highlight(boxes[i], "hint"))

    if rv.first_error is not None:
        i = rv.first_error
        bad = boxes[i]
        pad = int(0.35 * line_h)
        items.append(ins.circle([bad[0] - pad, bad[1] - pad, bad[2] + pad, bad[3] + pad], "error"))
        fix = rv.fix
        say = "Check this line: it doesn't follow from the one above."
        side_x = bad[2] + pad + 40
        fits_right = side_x + 0.45 * ink_size * len(fix.write if fix else "") < PAGE_W - 30
        if hint >= NUDGE and fix:
            say = f"Something's off here. Hint: {fix.say.lower()}."
            note_at = [side_x, bad[1] - pad - int(0.6 * line_h)] if fits_right else [bad[0], bad[1] - pad - 8]
            items.append(ins.note(fix.say, note_at, target=[bad[2] + pad, (bad[1] + bad[3]) // 2], tone="error"))
        if hint >= SHOW and fix:
            # The corrected line in ghost ink beside the wrong one (never on top
            # of the student's later lines).
            at = [side_x, bad[3]] if fits_right else [bad[0], bad[3] + int(0.9 * line_h)]
            items.append(ins.ghost_ink(fix.write, at, ink_size, "hint"))
            say = f"{fix.say}. It should be {fix.write}."
        state = "error"
    elif rv.solved:
        last = boxes[len(texts) - 1]
        items.append(ins.check([last[2] + 40, (last[1] + last[3]) // 2]))
        say = "That's right! Substitute your answer back in to check it."
        state = "solved"
    elif rv.next is not None:
        last = boxes[len(texts) - 1]
        nxt = rv.next
        at = [last[0], last[1] + pitch + (last[3] - last[1])]  # baseline of the next line
        if hint >= NUDGE:
            items.append(ins.note(f"Next: {nxt.say}", [min(last[2] + 70, margin_x - 300), (last[1] + last[3]) // 2],
                                  target=[last[2] + 10, (last[1] + last[3]) // 2]))
            # Point at where the next line goes.
            items.append(ins.arrow([last[0] - 60, at[1] - 50], [last[0] - 12, at[1] - int(0.35 * line_h)]))
        if hint >= SHOW:
            items.append(ins.ghost_ink(nxt.write, at, ink_size))
            say = f"Next, {nxt.say.lower()}: {nxt.write}."
        else:
            say = f"Good so far. Next, {nxt.say.lower()}."
        state = "next"
    else:
        say = "I can read your working but I don't know this kind of problem yet."
        state = "unsupported"

    if unclear and state != "error":
        # Don't build guidance on top of a line we couldn't read.
        items = [i for i in items if i["type"] == "highlight"]
        n = unclear[0] + 1
        say = f"I can't read line {n} clearly. Could you rewrite it a bit bigger?"
        state = "unclear"

    return ins.overlay(items, "page", say, state=state, lines=[vars(l) for l in rv.lines]), rv


@dataclass
class Reading:
    texts: list[str]
    boxes: list[list[int]]
    at: float


@dataclass
class HomeworkSession:
    """Per-connection state. ``on_frame`` is the fast loop; it starts the slow
    loop in a background thread when the page is steady and the ink changed."""

    recognizer: Recognizer
    hint: int = NUDGE
    tracker: PageTracker = field(default_factory=PageTracker)
    reading: Reading | None = None
    overlay: dict | None = None
    version: int = 0
    busy: bool = False
    error: str = ""
    _fingerprint: np.ndarray | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock)
    timings: dict = field(default_factory=dict)

    def set_hint(self, level: int) -> None:
        with self._lock:
            self.hint = max(MARKS, min(SHOW, int(level)))
            if self.reading:
                self.overlay, _ = plan_overlay(self.reading.texts, self.reading.boxes, self.hint)
                self.version += 1

    def on_frame(self, frame_bgr: np.ndarray, keyframe: bool = False) -> dict:
        """Fast loop. Small frames keep the page tracked; full-resolution
        keyframes (sent by the client about once a second while the page is
        steady) are the only ones read, because handwriting in a small frame
        is too few pixels tall to recognise."""
        t0 = time.perf_counter()
        h, w = frame_bgr.shape[:2]
        if keyframe:
            corners = detect_page(frame_bgr)
            reply: dict = {"page": None, "stable": True, "busy": self.busy, "version": self.version}
            if corners is not None and not self.busy:
                flat = rectify(frame_bgr, corners)
                fp = ink_fingerprint(flat)
                if ink_changed(self._fingerprint, fp):
                    self._fingerprint = fp
                    self.busy = True
                    reply["busy"] = True
                    threading.Thread(target=self._read, args=(flat,), daemon=True).start()
            self.timings["keyframe_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            return reply
        st = self.tracker.update(frame_bgr)
        self.timings["track_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        reply = {"page": None, "stable": st.stable, "busy": self.busy, "version": self.version,
                 "want_keyframe": bool(st.stable and not self.busy)}
        if st.corners is not None:
            reply["page"] = {"corners": (st.corners / [w, h]).round(5).tolist(), "size": [PAGE_W, PAGE_H]}
        return reply

    def _read(self, flat: np.ndarray) -> None:
        t0 = time.perf_counter()
        try:
            lines = self.recognizer.read(flat)
            t1 = time.perf_counter()
            boxes = _attach_boxes(lines, flat)
            texts = checkable_texts(lines)
            with self._lock:
                self.reading = Reading(texts, boxes, time.time())
                self.overlay, _ = plan_overlay(texts, boxes, self.hint)
                self.version += 1
                self.error = ""
            self.timings.update(read_ms=round((t1 - t0) * 1000), plan_ms=round((time.perf_counter() - t1) * 1000, 1),
                                reader=getattr(self.recognizer, "last_route", self.recognizer.name))
        except Exception as exc:  # network, quota, bad response
            self.error = f"{type(exc).__name__}: {exc}"[:300]
            self._fingerprint = None  # try again on the next steady frame
        finally:
            self.busy = False
