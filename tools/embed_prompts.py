"""Embed each recipe's detector prompts once (needs the YOLOE text encoder,
``python tools/get_models.py --text``) and cache them in recipes/cache/,
so the server never loads the 570 MB text model.

  python tools/embed_prompts.py            # all recipes
  python tools/embed_prompts.py chai
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.cooking.engine import RECIPES, load_recipe  # noqa: E402


def main():
    import torch
    from ultralytics import YOLOE
    os.chdir(ROOT / "models")   # the text encoder is looked up in the working directory
    model = YOLOE("yoloe-11s-seg.pt")
    names = sys.argv[1:] or [p.stem for p in sorted(RECIPES.glob("*.json"))]
    (RECIPES / "cache").mkdir(exist_ok=True)
    for n in names:
        r = load_recipe(n)
        prompts = [p for p, _ in r.prompts()]
        pe = model.get_text_pe(prompts)
        torch.save(pe, RECIPES / "cache" / f"{r.id}.pt")
        print(r.id, tuple(pe.shape))


if __name__ == "__main__":
    main()
