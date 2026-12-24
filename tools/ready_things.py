"""Every ready-made thing (server/showme/things.py) as tutorials that take it apart and put it back: each named part comes off,
goes on, opens, is turned, sprayed, wiped, hit. tools/check_tutorials.js draws them. Prints JSON."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
from showme import moves, things

TOOLS = [("screwdriver", "screwdriver"), ("hammer", "hammer"), ("cloth", "towel"), ("bag", "bag")]
ACTS = [("twist", "screwdriver"), ("hit", "hammer"), ("wipe", "cloth"), ("place", "bag"), ("check", None), ("press", None), ("remove", "screwdriver"), ("insert", None)]


def tutorials():
    for n, (key, t) in enumerate(things.THINGS.items()):
        parts, joints, tool = things.make(key, "", "flame crack hair hole stain limescale jammed page")
        body, looks, steps = moves.Body(parts, joints), {}, []

        def step(name, result, action, uses, body=body, looks=looks, steps=steps):
            look = body.step(name, result)
            if look:
                looks[f"look_{len(looks)}"] = look
            steps.append({"say": f"{action} {name} {result}", "action": action, "uses": [uses] if uses else [], "target": "x", **({"at": name} if name else {}),
                          **({"after": {"x.look": f"look_{len(looks) - 1}"}} if look else {})})
        for i, name in enumerate(list(body.names)):
            action, uses = ACTS[(n + i) % len(ACTS)]
            joint = body.joints.get(name, {})
            for result in [r for r in ("open", "out", "up", "shut") if r in joint][:1] or ["off"]:
                step(name, "closed" if result == "shut" else result, "change", None)
            step(name, "", action, uses)
            step(name, "open" if "shut" in joint else "on", "change", None)
            if i == len(body.names) // 2:
                step("", "over", "flip", None)
        step("", "upright", "flip", None)
        objects = [{"id": "x", "name": key, "shape": "custom", "color": "", "build": parts, "looks": looks, "made": True, **({"tool": tool} if tool else {})}]
        objects += [{"id": i, "name": i, "shape": s, "color": ""} for i, s in TOOLS]
        if tool:
            steps += [{"say": f"{a} with it", "action": a, "uses": ["x"], "target": "board"} for a in ("wipe", "twist", "press", "place", "spray" if tool.get("nozzle") else "check")]
            objects.append({"id": "board", "name": "board", "shape": "board", "color": ""})
        yield {"title": key, "kind": "repair", "scene": t["scene"] or "table", "source": "model", "objects": objects, "steps": [{"id": f"s{i}", **s} for i, s in enumerate(steps)]}


if __name__ == "__main__":
    print(json.dumps(list(tutorials())))
