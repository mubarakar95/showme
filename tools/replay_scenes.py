"""Re-run the step tracker on scenes saved by ``run_video.py --scenes``.

    python tools/replay_scenes.py out/c_12_2.scenes.json.gz [...] --truth-dir samples/cc4d [--out results.json]

Perception (detection, hands, tracking, roles, holds) is the slow part of a
video run and does not depend on the step tracker's facts; replaying what it
saw makes a change to the facts (``cooking/observe.py``, ``engine.py``) a
matter of seconds to score on real video instead of hours.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tools"))
from run_video import score  # noqa: E402
from showme.cooking.engine import StepTracker, load_recipe  # noqa: E402
from showme.cooking.observe import History  # noqa: E402
from showme.cooking.session import scene_from_record  # noqa: E402


def replay(path: str | Path) -> tuple[StepTracker, str]:
    d = json.load(gzip.open(path, "rt"))
    tracker, hist = StepTracker(load_recipe(d["recipe"])), History()
    for r in d["scenes"]:
        hist.add(scene_from_record(r))
        tracker.update(hist)
    return tracker, d["recipe"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--truth-dir", default=str(ROOT / "samples" / "cc4d"))
    ap.add_argument("--out")
    a = ap.parse_args()
    res, tot = {}, {"steps": 0, "recognised": 0, "planted": 0, "caught": 0, "false_alarms": 0}
    for p in a.scenes:
        tracker, _ = replay(p)
        rid = Path(p).name.split(".")[0].split("_", 1)[1]
        events = [e.as_dict() for e in tracker.events]
        s = score(json.load(open(Path(a.truth_dir) / f"{rid}.json")), tracker.done, events)
        res[rid] = {"steps_recognised": s["steps_recognised"], "steps": s["steps"],
                    "per_step": {k: v["recognised"] for k, v in s["per_step"].items()},
                    "mistakes_caught": s["mistakes_caught"], "false_alarms": len(s["false_alarms"]),
                    "false_alarm_kinds": sorted(e["kind"] for e in s["false_alarms"])}
        tot["steps"] += s["steps"]
        tot["recognised"] += s["steps_recognised"]
        tot["planted"] += len(s["mistakes_caught"])
        tot["caught"] += sum(s["mistakes_caught"].values())
        tot["false_alarms"] += len(s["false_alarms"])
        print(f"{rid:6s} {s['steps_recognised']}/{s['steps']}  caught {sum(s['mistakes_caught'].values())}/"
              f"{len(s['mistakes_caught'])}  false alarms {len(s['false_alarms'])}  "
              f"{[k for k, v in res[rid]['per_step'].items() if v]}")
    print(f"total  {tot['recognised']}/{tot['steps']}  caught {tot['caught']}/{tot['planted']}  "
          f"false alarms {tot['false_alarms']}")
    if a.out:
        json.dump({"total": tot, "recordings": res}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
