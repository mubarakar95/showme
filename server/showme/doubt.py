"""Before a line is called wrong: could it be ShowMe that misread it?

A reader that is a little unsure makes mistakes that look like maths (x = 36 for x = 3), and exact algebra then reports them
as the student's. So when a line doesn't follow, the reader's other readings of it are tried. If one that is nearly as likely
does follow, or the reading was unsure to begin with, the student is asked what they wrote instead of being told it is wrong.
"""
from __future__ import annotations

from dataclasses import dataclass

from .ocr.data import other_readings
from .reasoning.mathparse import ParseError, parse_line
from .reasoning.steps import Review, review
from .recognize.base import ReadLine
from .recognize.local import to_maths

# Both chosen on generated pages (tools/bench_doubt.py --tune): the fewest questions with hardly a false alarm. Reported on other pages
# and on real photos (docs/REAL_HANDWRITING.md).
NEAR = 7.0       # a reading that makes the line right counts if it is at most this much less likely (nats)
SURE = 0.70      # below this, a line that doesn't follow is asked about even when no other reading of it does


@dataclass
class Doubt:
    line: int
    options: list[str]      # what it may say: as read first, then the reading that would follow


def _parses(text: str) -> bool:
    try:
        parse_line(text)
        return True
    except ParseError:
        return False


def doubt(lines: list[ReadLine], texts: list[str], rv: Review, sure: set[int] = frozenset(), near: float | None = None, low: float | None = None) -> Doubt | None:
    """What to ask about the first wrong line, if anything. ``sure``: lines the student has already told us about."""
    near, low = NEAR if near is None else near, SURE if low is None else low
    i = rv.first_error
    if i is None:
        return None
    before = [r.index for r in rv.lines[:i] if r.status in ("ok", "start")]
    # The line it is compared with may be the misread one, unless that one agreed with the line above it.
    suspects = [k for k in (i, *(before if len(before) == 1 else ())) if k not in sure and lines[k].logp is not None]
    found = []
    for k in suspects:
        tried = 0
        for raw, gap in other_readings(lines[k].logp, keep=near):
            text = to_maths(raw)
            if text == texts[k] or not _parses(text):
                continue
            tried += 1
            if tried > 6:
                break
            again = review([*texts[:k], text, *texts[k + 1:i + 1]])
            if again.first_error is None:
                found.append((gap, k, text))
                break
    if found:
        _, k, text = min(found)
        return Doubt(k, [texts[k], text])
    unsure = [k for k in suspects if (lines[k].confidence or 0) < low]
    if unsure:
        k = min(unsure, key=lambda j: lines[j].confidence or 0)
        return Doubt(k, [texts[k]])
    return None
