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
from .doubt import Doubt, doubt
from .reasoning.steps import Review, review
from .recognize.base import ReadLine, Recognizer
from .vision.lines import find_lines, ink_changed, ink_fingerprint, ink_mask
from .vision.page import PAGE_H, PAGE_W, PageTracker, detect_page, fit_page, is_whole_frame, rectify

# Hint levels: how much the coach gives away.
MARKS, NUDGE, SHOW = 0, 1, 2

KINDS = ["frame", "keyframe", "page", "photo"]      # what a picture from the page is; its place is the first byte of the message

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
    found = [] if all(line.box for line in lines) else [b.as_list() for b in find_lines(page_bgr)]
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


def _clear_of_writing(text: str, at: list[int], boxes: list[list[int]], *below: list[int]) -> list[int]:
    """Where a note covers no writing: where it was meant to go, else further right, else the first free place in ``below``."""
    w, h = 19 * len(text) + 30, 60                 # as the page draws it (web/app.js)
    def free(x, y):
        return x + w < PAGE_W and not any(x < b[2] + 10 and x + w > b[0] - 10 and y - h // 2 < b[3] and y + h // 2 > b[1] for b in boxes)
    right = max((b[2] for b in boxes if b[1] < at[1] + h // 2 and b[3] > at[1] - h // 2), default=0) + 40
    return next((p for p in (at, [right, at[1]], *below) if free(*p)), below[-1])


def plan_overlay(texts: list[str], boxes: list[list[int]], hint: int = NUDGE, ask: Doubt | None = None) -> tuple[dict, Review]:
    """Turn checked working into visual instructions in page coordinates. ``ask``: what to ask the student before calling a line wrong."""
    rv = review(texts)
    items: list[dict] = []
    say = ""
    if not texts:
        return ins.overlay([], "page", "Write the problem on the page and I'll follow along.",
                           state="waiting"), rv

    if ask is not None:
        n, a, b = ask.line + 1, ask.options[0], ask.options[-1]
        say = f"I'm not sure I read line {n} right. Did you write {a}{f' or {b}' if b != a else ''}?"
        lines = [vars(l) | ({} if l.index < (rv.first_error or 0) and l.index != ask.line else {"status": "unsure" if l.index == ask.line else "unchecked", "note": ""}) for l in rv.lines]
        return ins.overlay([ins.highlight(boxes[ask.line], "hint")], "page", say, state="unsure", lines=lines,
                           ask={"line": ask.line, "options": ask.options}), rv

    heights = [b[3] - b[1] for b in boxes] or [50]
    line_h = int(np.median(heights))
    gaps = [boxes[i + 1][1] - boxes[i][1] for i in range(len(boxes) - 1)]
    pitch = int(np.median(gaps)) if gaps else int(2.4 * line_h)
    # Boxes are tight ink bounds (about cap height); a font size is ~1.6x that.
    ink_size = max(40, int(line_h * 1.6))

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
        # No room beside it: right under the circle, or under everything when there are more lines below.
        under = bad[3] + pad + 20
        if any(b[1] < under + int(1.3 * line_h) and b[3] > under for b in boxes):
            under = max(b[3] for b in boxes) + pad + 20
        side_x = bad[2] + pad + 40
        fits_right = side_x + 0.45 * ink_size * len(fix.write if fix else "") < PAGE_W - 30
        if hint >= NUDGE and fix:
            say = f"Something's off here. Hint: {fix.say.lower()}."
            last_place = [bad[0], under + 30 + (0 if fits_right or hint < SHOW else int(1.5 * line_h))]      # below the line written there
            note_at = _clear_of_writing(fix.say, [side_x, bad[1] - pad - int(0.6 * line_h)], boxes, [side_x, bad[3] + int(0.9 * line_h)], last_place)
            middle = (bad[1] + bad[3]) // 2           # from below, the line to the circle runs up the margin; right under it, none is needed
            target = [bad[2] + pad, middle] if note_at != last_place else None if under == bad[3] + pad + 20 else [bad[0] - pad - 14, middle]
            items.append(ins.note(fix.say, note_at, target=target, tone="error"))
        if hint >= SHOW and fix:
            # The corrected line in ghost ink beside the wrong one (never on top
            # of the student's later lines).
            at = [side_x, bad[3]] if fits_right else [bad[0], under + int(1.1 * line_h)]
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
            text, beside = f"Next: {nxt.say}", [last[2] + 70, (last[1] + last[3]) // 2]
            under = [max(20, min(last[0], PAGE_W - 19 * len(text) - 40)), at[1] + line_h]      # below where that line goes
            note_at = _clear_of_writing(text, beside, boxes, under)
            items.append(ins.note(text, note_at, target=[last[2] + 10, beside[1]] if note_at != under else None))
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
    lines: list[ReadLine] = field(default_factory=list)      # as they were read
    sure: set[int] = field(default_factory=set)              # lines the student has told us about


@dataclass
class Told:
    """An answer of the student: what a line that was read as ``read``, at ``box``, really says."""
    box: list[int]
    read: str
    said: str


@dataclass
class HomeworkSession:
    """Per-connection state. ``on_frame`` is the fast loop; it starts the slow
    loop in a background thread when the page is steady and the ink changed."""

    recognizer: Recognizer
    hint: int = NUDGE
    tracker: PageTracker = field(default_factory=PageTracker)
    reading: Reading | None = None
    overlay: dict | None = None
    told: list[Told] = field(default_factory=list)
    version: int = 0
    busy: bool = False
    error: str = ""
    ink: np.ndarray | None = None      # of the page looked at last
    _fingerprint: np.ndarray | None = None      # of the ink that was read last
    _glimpse: np.ndarray | None = None          # of the ink in the last keyframe
    _lock: threading.Lock = field(default_factory=threading.Lock)
    timings: dict = field(default_factory=dict)

    def set_hint(self, level: int) -> None:
        with self._lock:
            self.hint = max(MARKS, min(SHOW, int(level)))
            if self.reading:
                self._plan()

    def _plan(self) -> None:
        r = self.reading
        self.overlay, _ = plan_overlay(r.texts, r.boxes, self.hint, doubt(r.lines, r.texts, review(r.texts), r.sure))
        self.version += 1

    def answer(self, line: int, text: str | None) -> None:
        """The student says what a line they were asked about says; None: neither of those, so it has to be written again."""
        with self._lock:
            r, ask = self.reading, (self.overlay or {}).get("ask")
            if not r or not ask or ask["line"] != line or text is not None and text not in ask["options"]:
                return                                # an answer to a question that is no longer there
            self.told.append(Told(r.boxes[line], r.texts[line], text or UNCLEAR_TEXT))
            r.texts[line] = text or UNCLEAR_TEXT
            r.sure.add(line)
            self._plan()

    def on_frame(self, frame_bgr: np.ndarray, keyframe: bool = False) -> dict:
        """One camera frame. New ink is read in a background thread, so the page stays tracked meanwhile."""
        reply, flat = self.look(frame_bgr, "keyframe" if keyframe else "frame")
        if flat is not None:
            threading.Thread(target=self._read, args=(flat,), daemon=True).start()
        return reply

    def on_still(self, image_bgr: np.ndarray, kind: str) -> dict:
        """A page written on the screen, or a photo: read before answering, as nothing moves."""
        reply, flat = self.look(image_bgr, kind)
        if flat is not None:
            self._read(flat)
            reply.update(busy=False, version=self.version)
        return reply

    def look(self, image_bgr: np.ndarray, kind: str) -> tuple[dict, np.ndarray | None]:
        """The fast loop. Returns the reply, and the flattened page when there is something new to read.

        frame     a small camera frame: keeps the page tracked
        keyframe  a full-resolution frame, sent about once a second while the page is steady. Only these are read,
                  because handwriting in a small frame is too few pixels tall to recognise
        page      a page that is flat already: written on the screen
        photo     one still picture of a page"""
        t0 = time.perf_counter()
        h, w = image_bgr.shape[:2]
        if kind == "frame":
            st = self.tracker.update(image_bgr)
            self.timings["track_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            reply = {"page": None, "stable": st.stable, "busy": self.busy, "version": self.version,
                     "want_keyframe": bool(st.stable and not self.busy)}
            if st.corners is not None:
                reply["page"] = {"corners": (st.corners / [w, h]).round(5).tolist(), "size": [PAGE_W, PAGE_H]}
            return reply, None
        flat, corners = None, None
        reply = {"page": None, "stable": True, "busy": self.busy, "version": self.version}
        if kind == "page":
            flat = image_bgr
        else:
            corners = detect_page(image_bgr)
            if kind == "photo":
                if corners is None or is_whole_frame(corners, image_bgr.shape):      # a close-up: the photo is the page
                    s = min(PAGE_W / w, PAGE_H / h)
                    corners, flat = np.array([[0, 0], [PAGE_W, 0], [PAGE_W, PAGE_H], [0, PAGE_H]]) / s, fit_page(image_bgr)
                reply["page"] = {"corners": (corners / [w, h]).round(5).tolist(), "size": [PAGE_W, PAGE_H]}
                self.told.clear()
                self._fingerprint = self.reading = None        # a photo starts a new drawing, the same one again too
            if flat is None and corners is not None:
                flat = rectify(image_bgr, corners)
        new = False
        if flat is not None and not self.busy:
            self.ink = ink_mask(flat)
            fp = ink_fingerprint(flat, self.ink)
            new = ink_changed(self._fingerprint, fp)
            if kind == "keyframe":                    # still being written: read it once two looks agree
                writing, self._glimpse = new and ink_changed(self._glimpse, fp), fp
                reply["writing"] = writing
                new = new and not writing
            if new:
                self._fingerprint = fp
                self.busy = reply["busy"] = True
        self.timings["keyframe_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        return reply, flat if new else None

    def take(self, lines: list[ReadLine], flat: np.ndarray) -> None:
        """What was read becomes the guidance."""
        t0 = time.perf_counter()
        boxes = _attach_boxes(lines, flat)
        texts, sure = checkable_texts(lines), set()
        with self._lock:
            for i, (text, box) in enumerate(zip(texts, boxes)):      # what was asked once isn't asked again, until that line changes
                said = next((t.said for t in reversed(self.told) if t.read == text and np.abs(np.array(t.box) - np.array(box)).max() < 20), None)
                if said is not None:
                    texts[i] = said
                    sure.add(i)
            old, self.error = self.reading, ""
            if old and self.overlay and old.texts == texts and np.abs(np.array(old.boxes) - np.array(boxes)).max(initial=0) < 20:
                return                                # read again and nothing new: the drawing stays as it is
            self.reading = Reading(texts, boxes, time.time(), lines, sure)
            self._plan()
        self.timings["plan_ms"] = round((time.perf_counter() - t0) * 1000, 1)

    def _read(self, flat: np.ndarray) -> None:
        t0 = time.perf_counter()
        try:
            lines = self.recognizer.read(flat)
            self.timings.update(read_ms=round((time.perf_counter() - t0) * 1000),
                                reader=getattr(self.recognizer, "last_route", self.recognizer.name))
            self.take(lines, flat)
        except Exception as exc:  # network, quota, bad response
            self.error = f"{type(exc).__name__}: {exc}"[:300]
            self._fingerprint = None  # try again on the next steady frame
        finally:
            self.busy = False
