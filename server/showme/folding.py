"""Folding a sheet of paper or cloth, exactly: "this corner goes to that point" gives the crease and the layers.

A language model can say which corner goes where, but not work out what the paper looks like afterwards. So it only says
that, in words ("top left corner" to "vertical middle line"), and this keeps the sheet as flat pieces. A fold cuts the pieces along its crease, turns the ones on the corner's
side over and lays them on top; unfolding takes the last fold back. Seen from above: x right, z towards the viewer, cm.
"""
from __future__ import annotations

import math

CORNERS = ["top left corner", "top right corner", "bottom left corner", "bottom right corner"]
EDGES = ["left edge", "right edge", "top edge", "bottom edge"]
PLACES = [*CORNERS, *EDGES, "middle", "vertical middle line", "horizontal middle line", "a third of the way in", "two thirds of the way in", "a little way in"]
LAYER = 0.045                                                   # cm between layers: thicker than paper, so that they show


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def _put(m, p):
    return (m[0][0] * p[0] + m[0][1] * p[1] + m[0][2], m[1][0] * p[0] + m[1][1] * p[1] + m[1][2])


def _area(q):
    return abs(sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))) / 2


def _clip(poly, side):
    """The part of a polygon where side(p) >= 0, and the matching points of the same edges."""
    out = []
    for i, b in enumerate(poly):
        a = poly[i - 1]
        sa, sb = side(a), side(b)
        if (sa > 1e-6 and sb < -1e-6) or (sa < -1e-6 and sb > 1e-6):
            t = sa / (sa - sb)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        if sb >= -1e-6:
            out.append(b)
    return out


def _box(q):
    return min(x for x, _ in q), min(z for _, z in q), max(x for x, _ in q), max(z for _, z in q)


def _meet(p, q):
    a, b = _box(p), _box(q)
    return a[0] < b[2] - 0.05 and b[0] < a[2] - 0.05 and a[1] < b[3] - 0.05 and b[1] < a[3] - 0.05


class Sheet:
    def __init__(self, outline, color="#f4f1e8", finish="paper", name="p"):
        self.color, self.finish = color, finish
        flat = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
        # a piece: its outline on the unfolded sheet, and where each fold so far has put it (a 2D move, and its height)
        self.pieces = [{"id": name, "poly": [tuple(map(float, p)) for p in outline], "at": [(flat, 0)]}]
        self.bent = {}
        self.flap: set[str] = set()                                  # what the last fold laid on top: "the top layer"

    def now(self, p):
        return [_put(p["at"][-1][0], q) for q in p["poly"]]

    def size(self):
        q = _box([x for p in self.pieces for x in p["poly"]])
        return round(q[2] - q[0], 1), round(q[3] - q[1], 1)

    def outline(self):
        """The corners of the folded sheet, going round (its convex hull)."""
        pts = sorted({(round(x, 2), round(z, 2)) for p in self.pieces for x, z in self.now(p)})

        def half(points):
            h = []
            for p in points:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0.02:
                    h.pop()
                h.append(p)
            return h[:-1]
        return half(pts) + half(pts[::-1])

    def _snap(self, p, near):
        """A point a model means as a corner, an edge's middle or the middle, moved exactly there."""
        o = self.outline()
        x0, z0, x1, z1 = _box(o)
        spots = [*o, *(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(o, o[1:] + o[:1], strict=True)), ((x0 + x1) / 2, (z0 + z1) / 2)]
        best = min(spots, key=lambda q: math.dist(p, q))
        return best if math.dist(p, best) < near * max(x1 - x0, z1 - z0) else tuple(p)

    def where(self, start: str, end: str):
        """The two points of a fold given in words, or None if they make no fold. "top" is the far edge."""
        o = self.outline()
        x0, z0, x1, z1 = _box(o)
        cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
        sx, sz = {"left": -1, "right": 1}.get(start.split()[-2] if "corner" in start else start.split()[0], 0), {"top": -1, "bottom": 1}.get(start.split()[0], 0)

        def corner(sx, sz):                                      # the outline's corner furthest that way; a tip on the middle line is no left or right corner
            side = [q for q in o if (q[0] - cx) * sx > 0.04 * w] or o
            return max(side, key=lambda q: (q[0] - cx) * sx / w + (q[1] - cz) * sz / d)
        if start in CORNERS:
            a = corner(sx, sz)
            if end in CORNERS:
                b = corner(-1 if "left" in end else 1, -1 if "top" in end else 1)
            elif end == "middle":
                b = (cx, cz)
            elif end in ("vertical middle line", "horizontal middle line"):
                # the edge beside the corner comes to lie along the line: the corner turns about the place where they meet
                on = 0 if end[0] == "v" else 1
                line, s = (cx, sz) if on == 0 else (cz, sx)
                hits = []
                for p, q in zip(o, o[1:] + o[:1], strict=True):
                    if min(p[on], q[on]) - 1e-6 <= line <= max(p[on], q[on]) + 1e-6 and abs(p[on] - q[on]) > 1e-6:
                        t = (line - p[on]) / (q[on] - p[on])
                        hits.append(p[1 - on] + t * (q[1 - on] - p[1 - on]))
                if not hits:
                    return None
                pivot = min(hits) if s < 0 else max(hits)
                far = pivot - s * math.dist(a, (line, pivot) if on == 0 else (pivot, line))
                b = (line, far) if on == 0 else (far, line)
            else:
                f = {"a third of the way in": 1 / 3, "two thirds of the way in": 2 / 3, "a little way in": 0.15}.get(end)
                if f is None:
                    return None
                b = (a[0] + 2 * f * (cx - a[0]), a[1] + 2 * f * (cz - a[1]))
            return a, b
        if start not in EDGES:
            return None
        a = (x0 if sx < 0 else x1, cz) if sx else (cx, z0 if sz < 0 else z1)
        full = {"left edge": x1 - x0, "right edge": x1 - x0, "top edge": z1 - z0, "bottom edge": z1 - z0}[start]
        opposite = {"left edge": "right edge", "right edge": "left edge", "top edge": "bottom edge", "bottom edge": "top edge"}[start]
        middle = "vertical middle line" if sx else "horizontal middle line"
        go = {opposite: full, middle: full / 2, "middle": full / 2, "a third of the way in": full / 3, "two thirds of the way in": full * 2 / 3,
              "a little way in": min(3.0, full * 0.15)}.get(end)
        return None if go is None else (a, (a[0] - sx * go, a[1] - sz * go))

    def _settle(self, order):
        """Heights: each piece lies on the highest one below it that it overlaps."""
        done = []
        for p, m in order:
            q = [_put(m, x) for x in p["poly"]]
            h = max((h + 1 for r, h in done if _meet(q, r)), default=0)
            done.append((q, h))
            p["at"].append((m, h))

    def fold(self, folds, top: bool = False) -> bool:
        """Each (from, to, angle): the sheet at `from` is laid on `to`; both are points or words. All of them count as one
        step. ``top``: only the flap that the last fold laid on top. False if nothing moved."""
        pose = {p["id"]: [*p["at"][-1]] for p in self.pieces}
        before = [dict(p, at=list(p["at"])) for p in self.pieces]
        self.bent, moved = {}, False
        for a, b, angle in folds:
            if isinstance(a, str):
                spot = self.where(a, b)
                if not spot:
                    continue
                a, b = spot
            else:
                a, b = self._snap(a, 0.16), self._snap(b, 0.05)
            d = math.dist(a, b)
            if d < 0.4:
                continue
            nx, nz = (a[0] - b[0]) / d, (a[1] - b[1]) / d
            c = (a[0] + b[0]) / 2 * nx + (a[1] + b[1]) / 2 * nz                       # the crease is halfway, square to the move

            def beyond(p, sign=1, nx=nx, nz=nz, c=c):
                return sign * (p[0] * nx + p[1] * nz - c)
            pieces, going = [], []
            for p in self.pieces:
                m, h = pose[p["id"]]
                if top and self.flap and p["id"] not in self.flap:
                    pieces.append(p)
                    continue
                over = _clip(p["poly"], lambda q, m=m: beyond(_put(m, q)))
                stay = _clip(p["poly"], lambda q, m=m: beyond(_put(m, q), -1))
                over, stay = over if len(over) > 2 and _area(over) > 0.08 else None, stay if len(stay) > 2 and _area(stay) > 0.08 else None
                if over and stay:
                    q = {"id": p["id"] + "b", "poly": over, "at": list(p["at"])}
                    p = {"id": p["id"] + "a", "poly": stay, "at": list(p["at"])}
                    pieces.append(p)
                    pose[p["id"]] = pose[q["id"]] = [m, h]
                    self.flap |= {p["id"], q["id"]} if p["id"][:-1] in self.flap else set()
                    going.append(q)
                elif over:
                    going.append(p)
                elif stay:
                    pieces.append(p)
            if not going or len(pieces) + len(going) > 48:
                continue
            moved = True
            if angle < 170:
                for p in going:
                    self.bent[p["id"]] = ((nx, nz, c), angle)
            else:
                turn = [[1 - 2 * nx * nx, -2 * nx * nz, 2 * nx * c], [-2 * nx * nz, 1 - 2 * nz * nz, 2 * nz * c]]
                over_all = max(h for _, h in pose.values()) + 1
                for p in going:
                    m, h = pose[p["id"]]
                    pose[p["id"]] = [_mul(turn, [*m, [0, 0, 1]]), 2 * over_all - h]
            self.pieces = pieces + going
            if not top:
                self.flap = {p["id"] for p in going}
        if not moved:
            self.pieces = before
            return False
        self._settle([(p, pose[p["id"]][0]) for p in sorted(self.pieces, key=lambda p: pose[p["id"]][1])])
        return True

    def unfold(self) -> bool:
        if self.bent:
            self.bent = {}
            return True
        self.flap = set()
        if len(self.pieces[0]["at"]) < 2:
            return False
        for p in self.pieces:
            p["at"].pop()
        return True

    def turn_over(self) -> bool:
        x0, _, x1, _ = _box(self.outline())
        flip = [[-1, 0, x0 + x1], [0, 1, 0]]
        self.bent = {}
        self.flap = {p["id"] for p in self.pieces} - self.flap
        self._settle([(p, _mul(flip, [*p["at"][-1][0], [0, 0, 1]])) for p in sorted(self.pieces, key=lambda p: -p["at"][-1][1])])
        return True

    def parts(self) -> list[dict]:
        """The pieces as parts for web/tut/custom.js."""
        out = []
        for p in self.pieces:
            (m, h), poly = p["at"][-1], p["poly"]
            cx, cz = (sum(q[i] for q in poly) / len(poly) for i in (0, 1))
            up = 1 if m[0][0] * m[1][1] - m[0][1] * m[1][0] > 0 else -1
            r = [[m[0][0], 0, m[0][1]], [0, up, 0], [m[1][0], 0, m[1][1]]]
            x, z = _put(m, (cx, cz))
            at = [x, 0.05 + h * LAYER, z]
            if p["id"] in self.bent:                              # stands up along its crease instead of lying flat
                (nx, nz, c), angle = self.bent[p["id"]]
                s, k = math.sin(math.radians(angle)), math.cos(math.radians(angle))
                turn = [[k * nx * nx + nz * nz, -s * nx, (k - 1) * nx * nz], [s * nx, k, s * nz], [(k - 1) * nx * nz, -s * nz, k * nz * nz + nx * nx]]
                o = [at[0] - c * nx, 0, at[2] - c * nz]
                v = [sum(turn[i][j] * o[j] for j in range(3)) for i in range(3)]
                at, r = [v[0] + c * nx, v[1] + at[1], v[2] + c * nz], _mul(turn, r)
            ry = math.asin(max(-1.0, min(1.0, r[0][2])))           # as three.js takes angles: about x, then y, then z
            rx, rz = (math.atan2(-r[1][2], r[2][2]), math.atan2(-r[0][1], r[0][0])) if abs(r[0][2]) < 0.99999 else (math.atan2(r[2][1], r[1][1]), 0.0)
            out.append({"id": p["id"], "form": "sheet", "points": [[round(q[0] - cx, 3), round(q[1] - cz, 3)] for q in poly], "size": [1, 0.04, 1],
                        "at": [round(v, 3) for v in at], "turn": [round(math.degrees(v), 2) + 0.0 for v in (rx, ry, rz)], "color": self.color, "finish": self.finish})
        return out

    def step(self, do) -> dict | None:
        """Runs one change of the sheet (a function on it) and says what to draw: pieces cut first, then where they go."""
        was = {p["id"]: p for p in self.parts()}
        if not do(self):
            return None
        kept = {p["id"]: p for p in self.parts()}
        # a new piece first lies where the piece it was cut from lay
        cut = list(self._before(was))
        change = [p for i, p in kept.items() if i not in was or was[i] != p]
        return {"gone": [i for i in was if i not in kept], "cut": cut, "change": change}

    def _before(self, was):
        bent, self.bent = self.bent, {}
        for p in self.pieces:
            if p["id"] not in was:
                at = p["at"]
                p["at"] = at[:-1] or at
                yield next(q for q in self.parts() if q["id"] == p["id"])
                p["at"] = at
        self.bent = bent
