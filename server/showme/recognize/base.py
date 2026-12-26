"""Recogniser interface: flat page image in, lines of maths out."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np


@dataclass
class ReadLine:
    text: str
    box: list[int] | None = None  # [x0, y0, x1, y1] in page coordinates, if known
    confidence: float | None = None  # 0-1, if the recogniser gives one
    logp: np.ndarray | None = field(default=None, repr=False, compare=False)  # what our reader's network said, time x characters


class Recognizer(Protocol):
    name: str

    def read(self, page_bgr: np.ndarray) -> list[ReadLine]: ...


class OracleRecognizer:
    """Test stand-in that 'reads' a known script.

    It returns the first N lines of the script, where N is the number of ink
    lines found on the page, so a demo video in which the student writes line
    by line behaves like the real thing. It never looks at the pixels of the
    writing, so it must not be used to judge recognition quality.
    """

    name = "oracle"

    def __init__(self, script: list[str]):
        self.script = script

    def read(self, page_bgr: np.ndarray) -> list[ReadLine]:
        from ..vision.lines import find_lines

        boxes = find_lines(page_bgr)
        return [ReadLine(t, b.as_list()) for t, b in zip(self.script, boxes)]
