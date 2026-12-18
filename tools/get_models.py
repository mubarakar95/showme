"""Download the kitchen perception models into models/ (not kept in git).
The kitchen-tuned detector (models/kitchen-yoloe-11s.pt, 19 MB) is kept in git;
it is used together with the base detector downloaded here.

  python tools/get_models.py            # detector + hand landmarker (~36 MB)
  python tools/get_models.py --text     # also the YOLOE text encoder (~570 MB),
                                        # only needed to embed a new recipe's prompts
"""
import argparse
import urllib.request
from pathlib import Path

MODELS = Path(__file__).resolve().parents[1] / "models"
FILES = {
    "yoloe-11s-seg.pt": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yoloe-11s-seg.pt",
    "hand_landmarker.task": "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
}
TEXT = {"mobileclip_blt.ts": "https://github.com/ultralytics/assets/releases/download/v8.4.0/mobileclip_blt.ts"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", action="store_true")
    args = ap.parse_args()
    MODELS.mkdir(exist_ok=True)
    for name, url in {**FILES, **(TEXT if args.text else {})}.items():
        dst = MODELS / name
        if dst.exists():
            print("have", dst.name)
            continue
        print("downloading", name)
        urllib.request.urlretrieve(url, dst)


if __name__ == "__main__":
    main()
