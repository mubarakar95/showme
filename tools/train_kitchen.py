"""Fine-tune YOLOE's class head on kitchen photos (Open Images train split).

  python tools/train_kitchen.py /path/to/kitchen.yaml --epochs 8 --open cv3

The detector already finds most kitchen objects; what it gets wrong is the
name (a kettle read as a jug, cup or teapot). So the backbone, neck and box
branch stay frozen and only the class branch learns:

  --open last   only the last conv of each class branch: a linear probe,
                started from the text embeddings of the class names
  --open cv3    the whole class branch (three small conv blocks per scale)

The result is a model with fixed classes (the names in the yaml), saved to
models/kitchen-yoloe-11s.pt. With --base models/yoloe-11m-seg.pt the 11m detector's
class branch is trained instead (the architecture follows the base's size);
tools/make_ego_set.py builds the egocentric set for that (models/ego-yoloe-11m.pt). The dataset is built by
tools/make_kitchen_set.py; benchmark with
tools/bench_kitchen_vision.py --weights models/kitchen-yoloe-11s.pt.
"""
from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--base", default=str(ROOT / "models" / "yoloe-11s-seg.pt"))
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--open", choices=["last", "cv3"], default="cv3")
    ap.add_argument("--fraction", type=float, default=1.0)
    ap.add_argument("--out", default=str(ROOT / "models" / "kitchen-yoloe-11s.pt"))
    ap.add_argument("--project", default="/home/user/data/runs")
    ap.add_argument("--name", default=None, help="run name (default: kitchen-<open>)")
    ap.add_argument("--lr0", type=float, default=1e-3)
    ap.add_argument("--mosaic", type=float, default=0.5)
    ap.add_argument("--save-period", type=int, default=-1,
                    help="also keep a checkpoint every N epochs (epochN.pt), to choose one on another set")
    ap.add_argument("--resume", action="store_true",
                    help="continue the run <project>/<name> from its last.pt (same settings), e.g. after a restart")
    a = ap.parse_args()

    from ultralytics import YOLOE
    from ultralytics.models.yolo.yoloe import YOLOEPETrainer

    a.out, a.data, a.base = (str(Path(v).resolve()) for v in (a.out, a.data, a.base))
    # the text encoder (mobileclip_blt.ts) is looked up next to the run
    os.chdir(Path(a.base).resolve().parent)
    run = Path(a.project) / (a.name or f"kitchen-{a.open}")
    if a.resume:      # the checkpoint keeps the data, freeze list and schedule; only the trainer class is not saved
        YOLOE(str(run / "weights" / "last.pt")).train(resume=True, trainer=YOLOEPETrainer)
        shutil.copy(run / "weights" / "best.pt", a.out)
        print("saved", a.out)
        return
    size = Path(a.base).stem.split("-")[1][-1]          # yoloe-11m-seg.pt -> "m"
    model = YOLOE(f"yoloe-11{size}.yaml")
    model.load(a.base)

    head = len(model.model.model) - 1
    freeze = [str(i) for i in range(head)]
    for name, _ in model.model.model[-1].named_children():
        if name != "cv3":
            freeze.append(f"{head}.{name}")
    if a.open == "last":
        freeze += [f"{head}.cv3.{s}.{k}" for s in range(3) for k in (0, 1)]

    model.train(data=a.data, trainer=YOLOEPETrainer, epochs=a.epochs, imgsz=a.imgsz, batch=a.batch,
                device="cpu", workers=4, freeze=freeze, fraction=a.fraction, optimizer="AdamW", lr0=a.lr0,
                warmup_epochs=1, close_mosaic=2, mosaic=a.mosaic, plots=False, project=a.project,
                name=a.name or f"kitchen-{a.open}", exist_ok=True, patience=100, cos_lr=True,
                save_period=a.save_period)
    best = Path(a.project) / (a.name or f"kitchen-{a.open}") / "weights" / "best.pt"
    shutil.copy(best, a.out)
    print("saved", a.out)


if __name__ == "__main__":
    main()
