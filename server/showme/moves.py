"""What a step does to a thing or to one of its named parts, worked out exactly: it comes off, opens, slides out, is turned over.

A language model is good at saying *that* the lid opens and bad at saying where its corners end up. So it only names the part
and one of RESULTS, and this finds the movement: a door swings about its hinge side, a cover is lifted off and laid down in
front, a chair is turned over in one piece and stays that way until it is put upright again.

A thing is a list of parts (see web/tut/custom.js); ``of`` says which named part each belongs to. Every named part has a
pose (R, t) that takes it from where it was made to where it is now, so nothing drifts and "on" is always exactly home.
"""
from __future__ import annotations

import math
import re
from itertools import pairwise

RESULTS = {
    "off": "comes off and is laid down beside the thing", "on": "goes back on, or is fitted where it belongs", "open": "swings or lifts open", "closed": "shut again",
    "out": "slides or is pulled partly out", "in": "is pushed back in", "up": "moves up", "down": "moves down", "turned": "a knob, lever or screw is turned",
    "over": "the whole thing is turned upside down", "side": "the whole thing is laid on its side", "upright": "the whole thing stands the right way up again",
    "gone": "dirt, old glue, a stain or hair is taken away", "other": "anything else that changes how it looks: `becomes` says how",
}
SHUT = {"closed": "shut", "in": "shut", "down": "shut", "open": "on", "out": "on", "up": "on"}
UNDO = {"on": "off", "in": "out", "closed": "open", "upright": "over"}            # where a part must have started, if this is the first thing that happens to it
TABLE = 38                                                                        # how far forward something can lie, in cm, before it is off the table

Vec, Mat = list[float], list[list[float]]
ID: Mat = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def mul(a: Mat, b: Mat) -> Mat:
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def app(m: Mat, v) -> Vec:
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def inv(m: Mat) -> Mat:                                       # of a rotation
    return [[m[j][i] for j in range(3)] for i in range(3)]


def add(a, b) -> Vec:
    return [x + y for x, y in zip(a, b, strict=True)]


def sub(a, b) -> Vec:
    return [x - y for x, y in zip(a, b, strict=True)]


def dot(a, b) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def cross(a, b) -> Vec:
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a) -> Vec:
    n = math.hypot(*a) or 1
    return [x / n for x in a]


def rot(axis, deg: float) -> Mat:
    n = math.hypot(*axis) or 1
    x, y, z = (a / n for a in axis)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    k = 1 - c
    return [[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s], [z * x * k - y * s, z * y * k + x * s, c + z * z * k]]


def matrix(turn) -> Mat:                                      # degrees about x, y and z, in three.js's order
    x, y, z = turn or (0, 0, 0)
    return mul(mul(rot((1, 0, 0), x), rot((0, 1, 0), y)), rot((0, 0, 1), z))


def euler(m: Mat) -> Vec:
    y = math.asin(max(-1, min(1, m[0][2])))
    x, z = (math.atan2(-m[1][2], m[2][2]), math.atan2(-m[0][1], m[0][0])) if abs(m[0][2]) < 0.99999 else (math.atan2(m[2][1], m[1][1]), 0.0)
    return [round(math.degrees(a), 2) + 0.0 for a in (x, y, z)]


def axis_angle(m: Mat) -> tuple[Vec, float]:
    c = max(-1, min(1, (m[0][0] + m[1][1] + m[2][2] - 1) / 2))
    a = math.acos(c)
    if a < 1e-4:
        return [0.0, 1.0, 0.0], 0.0
    if math.pi - a < 1e-3:                                    # half a turn: the axis is in m + 1
        k = max(range(3), key=lambda i: m[i][i])
        v = [(m[i][k] + (i == k)) / 2 for i in range(3)]
    else:
        v = [m[2][1] - m[1][2], m[0][2] - m[2][0], m[1][0] - m[0][1]]
    n = math.hypot(*v)
    return [round(x / n, 5) + 0.0 for x in v], round(math.degrees(a), 2)


def extent(p: dict) -> tuple[Vec, Vec]:
    """Lowest and highest corner of a part, near enough (a turned part is taken as the box round it)."""
    if p.get("form") == "row" and "size" in p and len(p.get("path") or ()) > 1:        # bars side by side: long across the way they go, and flat
        path, (l, h, w) = p["path"], p["size"]
        up, lo, hi = p.get("up") or p.get("face") or [0, 1, 0], [1e9] * 3, [-1e9] * 3
        for a, b in pairwise(path):
            x = unit(sub(b, a))
            z = cross(x, unit(up))
            z = unit(z) if dot(z, z) > 1e-6 else unit(cross(x, [1, 0, 0] if abs(x[0]) < 0.9 else [0, 0, 1]))
            y = cross(z, x)
            half = [(abs(x[i]) * l + abs(y[i]) * h + abs(z[i]) * w) / 2 for i in range(3)]
            lo, hi = [min(lo[i], a[i] - half[i], b[i] - half[i]) for i in range(3)], [max(hi[i], a[i] + half[i], b[i] + half[i]) for i in range(3)]
        return lo, hi
    if p.get("path"):
        r = p.get("thick", 0.6) / 2 if p.get("form") == "cord" else 0.1
        return [min(q[i] for q in p["path"]) - r for i in range(3)], [max(q[i] for q in p["path"]) + r for i in range(3)]
    at, m = p.get("at", [0, 0, 0]), matrix(p.get("turn"))
    w, h, d = p.get("size", [5, 0.2, 5])
    if p.get("points"):                                       # an outline need not lie evenly about its middle
        h = h if p.get("form") == "slab" else min(h, 3)
        far = [add(at, app(m, [x, y, z])) for x, z in p["points"] for y in (-h / 2, h / 2)]
        return [min(q[i] for q in far) for i in range(3)], [max(q[i] for q in far) for i in range(3)]
    half = [sum(abs(m[i][j]) * v / 2 for j, v in enumerate((w, h, d))) for i in range(3)]
    return [at[i] - half[i] for i in range(3)], [at[i] + half[i] for i in range(3)]


def around(parts) -> tuple[Vec, Vec]:
    e = [extent(p) for p in parts]
    return [min(x[0][i] for x in e) for i in range(3)], [max(x[1][i] for x in e) for i in range(3)]


def middle(parts) -> Vec:
    lo, hi = around(parts)
    return [(a + b) / 2 for a, b in zip(lo, hi, strict=True)]


def put(p: dict, r: Mat, t: Vec) -> dict:
    """A part taken along by the pose (r, t)."""
    q = dict(p)

    def go(v):
        return [round(x, 3) + 0.0 for x in add(app(r, v), t)]
    if "path" in p:
        q["path"] = [go(v) for v in p["path"]]
    else:
        q["at"] = go(p.get("at", [0, 0, 0]))
        q["turn"] = euler(mul(r, matrix(p.get("turn"))))
    if "face" in p:
        q["face"] = [round(x, 4) + 0.0 for x in app(r, p["face"])]
    if p.get("form") == "row":                                # how its pieces lie, also when nothing is said of a side it faces
        q["up"] = [round(x, 4) + 0.0 for x in app(r, p.get("up") or p.get("face") or [0, 1, 0])]
    if "spot" in p:
        q["spot"] = go(p["spot"])
        if "face" not in p and app(r, [0, 1, 0])[1] < 0.9:    # one that is worked on from above still is, on what is its top now
            q.pop("spot")
    return q


class Body:
    """A thing and where its named parts are. ``joints`` says how a part moves if it isn't the obvious way:
    {part: {"open": (about, axis, degrees), "out": [x, y, z], "up": [x, y, z], "turned": degrees, "flat": False,
    "shut": like "open" or "out", for what is made open (a laptop's screen), "with": the part it is fixed to, and goes along with,
    "behind": the door or cover that has to be out of the way first}}."""

    def __init__(self, parts: list[dict], joints: dict | None = None):
        self.home, self.joints = {p["id"]: p for p in parts}, dict(joints or {})
        self.names = list(dict.fromkeys(p.get("of") or p["id"] for p in parts))
        self.pose = {n: (ID, [0.0, 0.0, 0.0]) for n in self.names}
        self.whole = (ID, [0.0, 0.0, 0.0])
        self.state = {n: "on" for n in self.names} | {"": "upright"}
        self.strewn: dict[str, dict[str, Vec]] = {}           # screws laid down together: how far each is from where its part has it
        self.angle: dict[str, float] = {}                     # how far a knob has been turned
        self.new: dict[str, dict] = {}                        # what a change described in words has made of a part

    def of(self, name: str) -> list[dict]:
        return [p for p in self.home.values() if (p.get("of") or p["id"]) == name]

    def now(self, *names) -> list[dict]:
        """The parts as they are, of these names, or of everything that is still there."""
        return [self.new.get(p["id"]) or self._put(n, p, *self.pose[n]) for n in names or self.names if self.state[n] != "gone" for p in self.of(n)]

    def _put(self, name: str, p: dict, r: Mat, t: Vec) -> dict:
        q = put(p, r, add(t, self.strewn.get(name, {}).get(p["id"], [0, 0, 0])))
        return {k: v for k, v in q.items() if k not in ("face", "spot")} if self.loose(name) else q       # what lies on the table is worked on from above

    def _gathered(self, name: str) -> dict[str, Vec]:
        """Several screws or nuts are laid down close together, not as far apart as their holes."""
        mine = self.of(name)
        if len(mine) < 2 or any(p.get("form") not in ("screw", "hex") for p in mine):
            return {}
        at = {p["id"]: middle([put(p, *self.pose[name])]) for p in mine}
        first, far = at[mine[0]["id"]], 1.8 * max(p["size"][0] for p in mine)
        return {p["id"]: sub([first[0] + far * (i % 3), at[p["id"]][1], first[2] + far * (i // 3)], at[p["id"]]) for i, p in enumerate(mine)}

    def fixed_to(self, name: str) -> str | None:
        """The part this one goes along with: a handle with its door. None if it has none, or has come off it."""
        on = self.joints.get(name, {}).get("with")
        return on if on in self.state and self.state[on] != "gone" else None

    def riders(self, name: str) -> list[str]:
        mine = [n for n in self.names if self.fixed_to(n) == name and self.state[n] not in ("off", "gone")]
        return mine + [r for n in mine for r in self.riders(n)]

    def loose(self, name: str) -> bool:
        on = self.fixed_to(name)
        return self.state[name] in ("off", "gone") or bool(on and self.loose(on))

    def attached(self) -> list[str]:
        return [n for n in self.names if not self.loose(n)]

    def spare(self, name: str) -> str:
        """A new one of this part, lying ready on the right. Gives its name."""
        new = f"new_{name}"
        if new not in self.state:
            for p in self.of(name):
                self.home[f"new_{p['id']}"] = {**p, "id": f"new_{p['id']}", "of": new}
            self.names.append(new)
            self.joints[new] = {k: v for k, v in self.joints.get(name, {}).items() if k != "behind"}
            self.pose[new], self.state[new] = (ID, [0.0, 0.0, 0.0]), "on"
            r, t = self._beside(new, {})
            here = around([put(p, r, t) for p in self.of(new)])
            all_of_it = around(self.now(*(n for n in self.names if n != new)))
            t = [t[0] + all_of_it[1][0] + 3 - here[0][0], t[1], t[2] + min(0, all_of_it[1][2] - here[1][2])]
            self._to(new, r, t)
            self.state[new] = "off"
        return new

    def other(self, change: list[dict], gone: list[str], of: str = "") -> dict | None:
        """A change that was described in words: parts as they are afterwards."""
        now, seen = {p["id"]: p for p in self.now()}, []
        for q in change:
            i = q["id"]
            if i not in now:
                q = {"of": of or i, **q}
                self.home[i] = q
                if q["of"] not in self.state:
                    self.names.append(q["of"])
                    self.pose[q["of"]], self.state[q["of"]] = self.whole, "on"
            self.new[i] = {**now.get(i, {}), **q}
            seen.append(self.new[i])
        gone = [g for g in gone if g in now]
        for g in gone:
            self.home.pop(g)
        for n in [n for n in self.names if not self.of(n)]:
            self.state[n] = "gone"
        return {"change": seen, **({"gone": gone} if gone else {})}

    # ---- where to

    def _to(self, name: str, r: Mat, t: Vec, about=None, lift=0.0, alone=False, strewn=None) -> list[dict] | None:
        """Moves a named part to the pose (r, t) and says how it gets there."""
        r0, t0 = self.pose[name]
        dr = mul(r, inv(r0))
        dt = sub(t, app(dr, t0))
        before, along = self.now(name), [] if alone else self.riders(name)
        axis, deg = axis_angle(dr)
        c = about or middle(before)
        by = sub(add(app(dr, c), dt), c)
        old, new = self.strewn.pop(name, {}), strewn or {}
        self.pose[name] = (r, t)
        if new:
            self.strewn[name] = new
        for n in along:
            before += self.now(n)
            self.pose[n] = (mul(dr, self.pose[n][0]), add(app(dr, self.pose[n][1]), dt))
        for p in before:                                      # a part that was changed in words is taken along as it is
            if p["id"] in self.new:
                self.new[p["id"]] = put(p, dr, dt)
        if deg < 1 and math.hypot(*by) < 0.2:
            return None
        ids, none = [p["id"] for p in before], [0.0, 0.0, 0.0]
        apart = [[i] for i in ids if i in old or i in new]
        out = []
        for group in ([i for i in ids if [i] not in apart], *apart):
            if group:
                far = add(by, sub(new.get(group[0], none), app(dr, old.get(group[0], none))))
                out.append({"ids": group, "about": [round(x, 3) + 0.0 for x in c], "axis": axis, "deg": deg, "by": [round(x, 3) + 0.0 for x in far], **({"lift": round(lift, 2)} if lift else {})})
        return out

    def _swing(self, name: str):
        """(about, axis, degrees) for a part that opens: a lid at its back edge, a door at its left side, seen from the front."""
        j = self.joints.get(name, {}).get("open")
        if j:
            return j
        (x0, y0, z0), (x1, y1, z1) = around(self.of(name))
        w, h, d = x1 - x0, y1 - y0, z1 - z0
        if h <= min(w, d):
            return [(x0 + x1) / 2, y0, z0], [1, 0, 0], -100
        if d <= w:
            return [x0, (y0 + y1) / 2, z0], [0, 1, 0], -100
        return [x1, (y0 + y1) / 2, z0], [0, 1, 0], 100 if x1 > 0 else -100

    def _round(self, name: str) -> bool:
        """Can it be turned about the way it faces: a knob or a cap, not a box?"""
        p = self.of(name)[0]
        up, way = app(matrix(p.get("turn")), [0, 1, 0]), p.get("face", [0, 1, 0])
        return p.get("form") in ("cylinder", "cone", "ring", "cup", "dome", "ball", "tube", "capsule", "screw", "hex") and abs(sum(a * b for a, b in zip(up, way, strict=True))) > 0.9

    def _slide(self, name: str) -> Vec:
        j = self.joints.get(name, {}).get("out")
        if j:
            return list(j)
        (x0, y0, z0), (x1, y1, z1) = around(self.of(name))
        lo, hi = around(self.home.values())
        c, m, size = middle(self.of(name)), [(a + b) / 2 for a, b in zip(lo, hi, strict=True)], [x1 - x0, y1 - y0, z1 - z0]
        side = [(c[i] - m[i]) / ((hi[i] - lo[i]) or 1) for i in range(3)]
        k = 0 if abs(side[0]) > 0.3 and abs(side[0]) > side[2] else 1 if side[1] > 0.35 and side[1] > side[2] else 2
        far = max(2.0, 0.65 * size[k])
        return [far * (1 if side[0] > 0 else -1) if k == 0 else 0, far if k == 1 else 0, far if k == 2 else 0]

    def _beside(self, name: str, strewn: dict) -> tuple[Mat, Vec]:
        """Lying in front of the thing, or to its left if there is no room; something tall and thin is laid flat."""
        r = self.pose[name][0]
        parts = [put(p, r, strewn.get(p["id"], [0, 0, 0])) for p in self.of(name)]
        (x0, y0, z0), (x1, y1, z1) = around(parts)
        if y1 - y0 > 10 and y1 - y0 > 2.2 * min(x1 - x0, z1 - z0) and self.joints.get(name, {}).get("flat", True):
            r = mul(rot((1, 0, 0), -90) if z1 - z0 <= x1 - x0 else rot((0, 0, 1), 90), r)
            (x0, y0, z0), (x1, y1, z1) = around([put(p, r, [0, 0, 0]) for p in self.of(name)])
        mine = [name, *self.riders(name)]
        body, lying = [n for n in self.attached() if n not in mine], [n for n in self.names if self.loose(n) and self.state[n] != "gone" and n not in mine]
        lo, hi = around(self.now(*body)) if body else ([0, 0, 0], [0, 0, 0])
        w, d = x1 - x0, z1 - z0
        front, left = hi[2] + 3, max([lo[0], *(around(self.now(n))[1][0] + 2 for n in lying if around(self.now(n))[0][2] >= hi[2])])
        if front + d <= TABLE and left + w <= max(hi[0], lo[0] + w) + 12:
            return r, [left - x0, -y0, front - z0]
        side = min([lo[0], *(around(self.now(n))[0][0] for n in lying)]) - 3
        return r, [side - x1, -y0, (lo[2] + hi[2]) / 2 - (z0 + z1) / 2]

    # ---- what a step does

    def able(self, result: str) -> str | None:
        """The part that is meant when none is named: "open the laptop"."""
        shut = next((n for n in self.names if "shut" in self.joints.get(n, {})), None)
        if shut and result in ("open", "closed"):
            return shut
        key = {"open": "open", "closed": "open", "out": "out", "in": "out"}.get(result)
        return next((n for n in self.names if key in self.joints.get(n, {})), None)

    def step(self, name: str, result: str, way: int = 0) -> dict | None:
        """What this does, as a look for custom.js ({"change", "move", "gone"}), or None if nothing changes."""
        if result in ("over", "side", "upright"):
            return self._turn(result)
        if not name:
            name = self.able(result) or (self.names[0] if len(self.names) == 1 and result not in ("off", "on") else "")
        if not name or name not in self.state:
            return None
        was, (wr, wt), along = self.state[name], self.base(name), self.riders(name)
        home = {"off": "on", "open": "closed", "out": "in"}.get(was, was)
        if result == "gone":
            if was == "gone":
                return None
            for n in (name, *along):
                self.state[n] = "gone"
            ids = [p["id"] for n in (name, *along) for p in self.of(n)]
            return {"change": [], "gone": ids, "fade": ids}
        if result == "open" and "out" in self.joints.get(name, {}) and not {"open", "shut", "with"} & set(self.joints[name]) and re.search(r"lid|cap|cover", name):
            result = "off"                                    # it has no hinge: a lid like that is lifted off
        if was == "gone":                                     # a new one takes its place
            if result not in ("on", "in", "closed"):
                return None
            self.state[name], self.pose[name] = "on", self.base(name)
            for p in self.of(name):
                self.new.pop(p["id"], None)
            return {"change": self.now(name)}
        if result == "off":
            if was == "off":
                return None
            strewn = self._gathered(name)
            r, t = self._beside(name, strewn)
            move = self._to(name, r, t, strewn=strewn, lift=self.joints.get(name, {}).get("lift") or 6 + 0.2 * math.dist(middle(self.now(name)), add(app(r, middle(self.of(name))), t)))
        elif "shut" in self.joints.get(name, {}) and was in ("on", "shut") and result in SHUT:      # made open
            to = SHUT[result]
            if to == was:
                return None
            j = self.joints[name]["shut"]
            r, by = (ID, j) if len(j) == 3 and isinstance(j[1], int | float) else (rot(j[1], j[2]), sub(j[0], app(rot(j[1], j[2]), j[0])))
            r, by = (r, by) if to == "shut" else (ID, [0.0, 0.0, 0.0])
            move, result = self._to(name, mul(wr, r), add(app(wr, by), wt), about=add(app(wr, j[0]), wt) if not isinstance(j[1], int | float) else None), to
        elif result in ("on", "in", "closed"):
            if home != "off" and was in ("on", "closed", "in"):
                return None
            move = self._to(name, wr, wt, about=self._pivot(name) if was == "open" else None, lift=(self.joints.get(name, {}).get("lift") or 6) if was == "off" else 0)
            if name.startswith("new_"):                       # what was on the old one belongs on the new one
                self._hand_over(name[4:], name)
            result = "on"
        elif result == "open":
            if was == "open":
                return None
            about, axis, deg = self._swing(name)
            r = rot(axis, deg)
            t = sub(about, app(r, about))
            move = self._to(name, mul(wr, r), add(app(wr, t), wt), about=self._pivot(name))
        elif result == "turned":
            if len(self.of(name)) > 1 and all(p.get("form") in ("screw", "hex") for p in self.of(name)):
                return None                                   # each one turns where it is: nothing to see afterwards
            if "turned" not in self.joints.get(name, {}) and not self._round(name):
                return None                                   # a spanner on the body of a tap: the nut turns, not the body
            j = self.joints.get(name, {}).get("turned", 90)      # seen from outside, anticlockwise
            j = self.angle[name] = self.angle.get(name, 0) + abs(j) * way if way else 0 if was == "turned" else j       # the step said which way, or it is turned back
            first = self.of(name)[0]
            about = first.get("spot") or (first["path"][len(first["path"]) // 2] if "path" in first else first.get("at", [0, 0, 0]))
            r = rot(first.get("face", [0, 1, 0]), j)
            t = sub(about, app(r, about))
            move, result = self._to(name, mul(wr, r), add(app(wr, t), wt), about=add(app(wr, about), wt)), "turned" if j else "on"
        elif result in ("out", "up", "down"):
            if was == result:
                return None
            if (result, was) in (("up", "down"), ("down", "up")):
                move, result = self._to(name, wr, wt), "on"
            else:
                lo, hi = around(self.home.values())
                by = self._slide(name) if result == "out" else self.joints.get(name, {}).get("up") or [0, 0.18 * (hi[1] - lo[1]) + 1, 0]
                by = [-x for x in by] if result == "down" else by
                if result == "down" and "up" not in self.joints.get(name, {}):
                    by[1] = max(by[1], lo[1] - around(self.of(name))[0][1])
                move = self._to(name, wr, add(app(wr, by), wt))
        else:
            return None
        self.state[name] = result
        return {"change": self.now(name, *along), "move": move, **({"back": True} if was == "off" and result == "on" else {})} if move else None

    def _hand_over(self, old: str, new: str) -> None:
        for n in [n for n in self.names if self.joints.get(n, {}).get("with") == old and n != new]:
            if self.state.get(old) == "off" and self.state[n] not in ("off", "gone"):
                self.state[n] = "off"                         # it lies there with the old one
            self.joints[n] = self.joints[n] | {"with": new}

    def base(self, name: str) -> tuple[Mat, Vec]:
        """Where home is now: with the part it is fixed to, or with the whole thing."""
        on = self.fixed_to(name)
        return self.pose[on] if on else self.whole

    def _pivot(self, name: str) -> Vec:
        r, t = self.base(name)
        return add(app(r, self._swing(name)[0]), t)

    def _turn(self, result: str) -> dict | None:
        was = self.state[""]
        result = "upright" if result in ("over", "side") and was == result else result
        if was == result:
            return None
        names, (wr, wt) = self.attached(), self.whole
        c = middle(self.now(*names))
        r = {"over": rot((1, 0, 0), 180), "side": rot((0, 0, 1), 90), "upright": ID}[result]
        dr = mul(r, inv(wr))
        t = sub(c, app(dr, sub(c, wt)))
        (_, y0, _), _ = around([put(p, dr, sub(t, app(dr, wt))) for p in self.now(*names)])
        t[1] -= y0
        if result == "upright":
            t = [0.0, 0.0, 0.0]
        moves = []
        for n in names:                                       # all in one piece: the same movement for every part
            pr, pt = self.pose[n]
            rel = (mul(inv(wr), pr), app(inv(wr), sub(pt, wt)))
            moves.append(self._to(n, mul(r, rel[0]), add(app(r, rel[1]), t), about=c, alone=True))
        self.whole, self.state[""] = (r, t), result
        moves = [m for ms in moves for m in ms or []]
        if not moves:
            return None
        return {"change": self.now(*names), "move": [{**moves[0], "ids": [i for m in moves for i in m["ids"]], "lift": round(0.35 * max(b - a for a, b in zip(*around(self.now(*names)), strict=True)), 2)}]}

    def begin(self, results: list[tuple[str, str]]) -> None:
        """Puts every part where it must have been before the first thing that happens to it: what is put on was off, a door
        that nobody opens but that is reached behind was open, and what is worked on from below was turned over."""
        seen, came_off = set(), set()
        stands_open = self.able("closed")                     # a laptop is shut before it is laid on its face
        first = next((i for i, (n, r) in enumerate(results) if r in ("over", "side") or n and n == stands_open), None)
        if first is not None and results[first][1] in ("over", "side") and "shut" in self.joints.get(stands_open, {}):
            self.step(stands_open, "closed")
            seen.add(stands_open)
        for name, result in results:
            name = "" if result in ("over", "side", "upright") else name or self.able(result) or ""
            j = self.joints.get(name, {})
            door = j.get("behind")
            if door in self.state and door not in seen and result != "gone":
                self.step(door, "open" if "open" in self.joints.get(door, {}) else "off")
                seen.add(door)
            if name.startswith("new_") and name[4:] in self.state and name[4:] not in seen and self.state[name[4:]] == "on":
                self.state[name[4:]] = "gone"                 # nobody says that the old one comes off: it is gone already
            if name and "" not in seen and self.of(name) and self.of(name)[0].get("face", [0, 1, 0])[1] < -0.7:
                self.step("", "over")
                seen.add("")
            if name not in seen and "shut" in j and SHUT.get(result) == "on":
                self.step(name, "closed")
            elif name not in seen and result in UNDO and not ("shut" in j and result in SHUT) and not (result == "on" and self.fixed_to(name) in came_off):      # it came off along with that
                self.step(name, UNDO[result])
            seen.add(name)
            came_off |= {name} if result == "off" else set()
