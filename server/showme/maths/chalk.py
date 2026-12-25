"""Drawings for the board: a line of short commands -> marks, in the order a hand would make them.

  axes -3 3 -1 9; plot x^2; yellow; dot 1 1 (1, 1); dash 1 0 1 1

Coordinates are the picture's own, y upwards. With axes the picture is stretched to fill its place; with map, or
with neither, it keeps its shape, so that circles are round.
  axes | map x0 x1 y0 y1 [name name]    plot f(x) [from to]        curve x(t) , y(t) from to      area f(x) from to
  line x y x y …                  poly x y x y …             fill x y x y …                 dash x y x y …
  arrow x y x y                   circle x y r               arc x y r from to (degrees)    dot x y [label]
  text x y words                  bars height height …       white | yellow | pink | blue   (the chalk from here on)
"""
from __future__ import annotations

import math
import re

WIDTH, HEIGHT, EDGE = 640, 340, 34
CHALKS = ("white", "yellow", "pink", "blue")
_KNOWN = {n: getattr(math, n) for n in ("sin", "cos", "tan", "exp", "sqrt", "log", "pi", "e", "atan", "sinh", "cosh", "floor", "gamma")} | {"abs": abs, "min": min, "max": max}


class ChalkError(ValueError):
    pass


def _function(src: str, var: str):
    code = compile(src.strip().replace("^", "**"), "chalk", "eval")          # our own drawings, never what people type
    if unknown := set(code.co_names) - set(_KNOWN) - {var}:
        raise ChalkError(f"{unknown} in {src}")

    def f(v: float) -> float:
        try:
            r = eval(code, {"__builtins__": {}}, {**_KNOWN, var: v})
            return r if isinstance(r, (int, float)) and math.isfinite(r) else math.nan
        except (ValueError, ZeroDivisionError, OverflowError):
            return math.nan
    return f


def _split(rest: str) -> tuple[str, list[float]]:
    """An expression, and the numbers after it."""
    m = re.fullmatch(r"(.*?)((?:\s+-?\d+(?:\.\d+)?){2})?\s*", rest)
    return m[1], [float(v) for v in (m[2] or "").split()]


def _numbers(rest: str, n: int | None = None) -> tuple[list[float], str]:
    words = rest.split()
    if n is None:
        return [float(w) for w in words], ""
    if len(words) < n:
        raise ChalkError(f"{n} numbers wanted: {rest}")
    return [float(w) for w in words[:n]], " ".join(words[n:])


class Picture:
    """One drawing, which later lines of a lecture may add to: its frame is only known when all of them are in."""

    def __init__(self):
        self.steps: list[list[tuple]] = []
        self.window = None
        self.stretched = False
        self.chalk = "white"

    def _curve(self, points: list[tuple[float, float]]) -> list[list[tuple[float, float]]]:
        """In pieces, where it leaves the window or has no value."""
        x0, x1, y0, y1 = self.window or (-math.inf, math.inf, -math.inf, math.inf)
        pieces, now = [], []
        for a, b in zip(points, points[1:] + [None]):
            if math.isnan(a[0] + a[1]) or not (x0 - 1e-9 <= a[0] <= x1 + 1e-9 and y0 - 1e-9 <= a[1] <= y1 + 1e-9):
                pieces, now = pieces + [now], []
                continue
            now.append(a)
            if b is not None and self.window and abs(b[1] - a[1]) > (y1 - y0) / 2:
                pieces, now = pieces + [now], []
        return [p for p in pieces + [now] if len(p) > 1]

    def add(self, src: str) -> None:
        out: list[tuple] = []
        for command in filter(None, (c.strip() for c in src.split(";"))):
            name, _, rest = command.partition(" ")
            rest = rest.strip()
            ink = self.chalk
            if name in CHALKS:
                self.chalk = name
            elif name in ("axes", "map"):
                self.stretched = name == "axes"
                w, names = _numbers(rest, 4)
                self.window = tuple(w)
                x0, x1, y0, y1 = w
                at_y, at_x = min(max(0, y0), y1), min(max(0, x0), x1)
                out += [("line", [(x0, at_y), (x1, at_y)], ink, "axis"), ("line", [(at_x, y0), (at_x, y1)], ink, "axis")]
                a, b = (names.split() + [""])[:2] if names else ("x", "y")
                out += [m for m in (("text", (x1, at_y), a, ink, "end"), ("text", (at_x, y1), b, ink, "top")) if m[2]]
            elif name == "plot":
                f, span = _split(rest)
                a, b = span or (self.window or (-1, 1))[:2]
                g = _function(f, "x")
                out += [("line", p, ink, "") for p in self._curve([(v, g(v)) for v in (a + (b - a) * i / 240 for i in range(241))])]
            elif name == "area":
                f, (a, b) = _split(rest)
                g = _function(f, "x")
                out.append(("line", [(a, 0), *((v, g(v)) for v in (a + (b - a) * i / 80 for i in range(81))), (b, 0)], ink, "fill"))
            elif name == "curve":
                f, _, more = rest.partition(" , ")
                h, (a, b) = _split(more)
                g, h = _function(f, "t"), _function(h, "t")
                out += [("line", p, ink, "") for p in self._curve([(g(v), h(v)) for v in (a + (b - a) * i / 360 for i in range(361))])]
            elif name in ("line", "poly", "fill", "dash", "arrow"):
                v, _ = _numbers(rest)
                if len(v) < 4 or len(v) % 2:
                    raise ChalkError(command)
                p = list(zip(v[::2], v[1::2]))
                out.append(("line", p + ([p[0]] if name in ("poly", "fill") else []), ink, {"line": "", "poly": ""}.get(name, name)))
            elif name in ("circle", "arc"):
                (cx, cy, r, *ends), _ = _numbers(rest, 3 if name == "circle" else 5)
                a, b = ends or (0, 360)
                n = max(8, int(abs(b - a) / 5))
                out.append(("line", [(cx + r * math.cos(math.radians(a + (b - a) * i / n)), cy + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)], ink, ""))
            elif name == "dot":
                (a, b), label = _numbers(rest, 2)
                out.append(("dot", (a, b), label, ink, "dot"))
            elif name == "text":
                (a, b), label = _numbers(rest, 2)
                if not label:
                    raise ChalkError(command)
                out.append(("text", (a, b), label, ink, "mid"))
            elif name == "bars":
                v, _ = _numbers(rest)
                out += [("line", [(i, 0), (i, h), (i + 0.8, h), (i + 0.8, 0)], ink, "bar") for i, h in enumerate(v)]
            else:
                raise ChalkError(command)
        self.steps.append(out)

    def marks(self) -> tuple[int, int, list[list[dict]]]:
        """Width, height, and the marks of each step, in pixels."""
        flat = [m for s in self.steps for m in s]
        points = [p for m in flat for p in (m[1] if m[0] == "line" else [m[1]])]
        if self.window:
            x0, x1, y0, y1 = self.window
            points += [(x0, y0), (x1, y1)]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        sx, sy = (WIDTH - 2 * EDGE) / ((x1 - x0) or 1), (HEIGHT - 2 * EDGE) / ((y1 - y0) or 1)
        w, h = WIDTH, HEIGHT
        if not self.stretched:
            sx = sy = min(sx if x1 > x0 else sy, sy if y1 > y0 else sx)
            w, h = max(300, round((x1 - x0) * sx + 2 * EDGE)), max(70, round((y1 - y0) * sy + 2 * EDGE))
        left, top = (w - (x1 - x0) * sx) / 2, (h - (y1 - y0) * sy) / 2

        def at(p):
            return round(left + (p[0] - x0) * sx, 1), round(top + (y1 - p[1]) * sy, 1)

        def one(m) -> dict:
            if m[0] == "line":
                q = [at(p) for p in m[1]]
                d = "M" + "L".join(f"{a:g} {b:g}" for a, b in q)
                mark = {"d": d, "c": m[2]}
                if m[3] in ("arrow", "axis"):
                    (a, b), (c, e) = q[-2:]
                    t = math.atan2(e - b, c - a)
                    mark["d"] += "".join(f"M{c - 11 * math.cos(t + s):.1f} {e - 11 * math.sin(t + s):.1f}L{c:g} {e:g}" for s in (0.42, -0.42))
                if m[3]:
                    mark["k"] = m[3]
                return mark
            (a, b), label, ink, kind = at(m[1]), m[2], m[3], m[4]
            mark = {"x": a, "y": b, "c": ink}
            if kind == "dot":
                mark["k"] = "dot"
                if label:
                    right = a < w - 24 - 11 * len(label)
                    mark |= {"t": label, "dx": 10 if right else -10, "dy": -10 if b > 26 else 20, "a": "start" if right else "end"}
            else:
                mark |= {"t": label, "a": "end" if kind == "end" else "start" if kind == "top" else "middle",
                         "dx": {"end": 0, "top": 12}.get(kind, 0), "dy": {"end": 24, "top": 8}.get(kind, 6)}
            return mark
        return w, h, [[one(m) for m in s] for s in self.steps]
