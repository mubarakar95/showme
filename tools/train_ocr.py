"""Train ShowMe's handwriting line reader on CPU.

  python tools/train_ocr.py data/ocr_cache.pkl models/ --minutes 60

Each batch mixes three sources, rendered fresh with augmentation every time:
  * MathWriting human inks (train split), filtered to our format   45%
  * MathWriting synthetic inks, filtered                            15%
  * Homework working composed from real handwritten glyphs           40%

Validation: MathWriting *valid* (unseen writers) and a fixed composed set.
Saves the best checkpoint by combined CER and exports ONNX for the server.
"""
from __future__ import annotations

import argparse
import json
import math
import pickle
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.ocr.compose import compose  # noqa: E402
from showme.ocr.data import CHAR_TO_ID, HEIGHT, decode_ids, encode, render_strokes  # noqa: E402
from showme.ocr.metrics import cer  # noqa: E402
from showme.ocr.model import CRNN, greedy_decode  # noqa: E402
from showme.ocr.problems import to_plain, worked  # noqa: E402

MAX_LABEL = 30


def strokes_of(row):
    return [s.astype(np.float32) for s in row[0]]


def _texts_for_seed(seed: int) -> list[str]:
    rng = random.Random(seed)
    out = []
    for _ in range(400):
        for line in worked(rng, p_mistake=0.4).lines:
            text = to_plain(line).replace(";", "or")  # students write the word 'or'
            if 0 < len(text) <= MAX_LABEL:
                out.append(text)
    return out


def homework_texts(n_seeds: int, base: int) -> list[str]:
    """Pre-generate homework lines (SymPy is too slow to call per sample)."""
    from multiprocessing import Pool
    with Pool(4) as pool:
        return [t for chunk in pool.map(_texts_for_seed, range(base, base + n_seeds)) for t in chunk]


class Mixture:
    def __init__(self, cache: dict, seed: int, texts: list[str] | None = None):
        self.rng = random.Random(seed)
        self.nrng = np.random.default_rng(seed)
        self.human = [r for r in cache["train"] if len(r[1]) <= MAX_LABEL]
        self.synth = [r for r in cache["synthetic"] if len(r[1]) <= MAX_LABEL]
        self.glyphs = cache["glyphs"]
        self.texts = texts
        self.p_human = 0.45

    def composed(self):
        while True:
            if self.texts:
                text = self.rng.choice(self.texts)
            else:
                w = worked(self.rng, p_mistake=0.4)
                text = to_plain(self.rng.choice(w.lines)).replace(";", "or")
            if not (0 < len(text) <= MAX_LABEL):
                continue
            strokes = compose(text, self.glyphs, self.rng)
            if strokes is not None:
                return strokes, text

    def sample(self):
        r = self.rng.random()
        if r < self.p_human:
            row = self.rng.choice(self.human)
            return strokes_of(row), row[1]
        if r < self.p_human + 0.15:
            row = self.rng.choice(self.synth)
            return strokes_of(row), row[1]
        return self.composed()

    def batch(self, n: int):
        imgs, labels = [], []
        for _ in range(n):
            strokes, text = self.sample()
            img = render_strokes(strokes, self.nrng)
            if img.shape[1] // 4 < 2 * len(text) + 1:  # too narrow for CTC
                continue
            imgs.append(img)
            labels.append(text)
        return collate(imgs, labels)


class Batches(torch.utils.data.IterableDataset):
    """Endless batches, built in worker processes so rendering overlaps training."""

    def __init__(self, cache, texts, batch, seed, p_human=0.45):
        self.cache, self.texts, self.batch, self.seed, self.p_human = cache, texts, batch, seed, p_human

    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        wid = info.id if info else 0
        torch.set_num_threads(1)
        mix = Mixture(self.cache, self.seed * 100 + wid + 1, self.texts)
        mix.p_human = self.p_human
        while True:
            yield mix.batch(self.batch)


def collate(imgs, labels):
    w = max(i.shape[1] for i in imgs)
    w = int(math.ceil(w / 4) * 4)
    x = np.zeros((len(imgs), 1, HEIGHT, w), np.float32)
    for k, im in enumerate(imgs):
        x[k, 0, :, : im.shape[1]] = im / 255.0
    targets = torch.tensor([i for t in labels for i in encode(t)], dtype=torch.long)
    lengths = torch.tensor([len(t) for t in labels], dtype=torch.long)
    return torch.from_numpy(x), targets, lengths, labels


def fixed_set(cache, split_rows, n, seed, composed=False):
    rng = random.Random(seed)
    out = []
    if composed:
        mix = Mixture(cache, seed)
        while len(out) < n:
            s, t = mix.composed()
            out.append((render_strokes(s), t))
    else:
        rows = [r for r in split_rows if len(r[1]) <= MAX_LABEL]
        for row in rng.sample(rows, min(n, len(rows))):
            out.append((render_strokes(strokes_of(row)), row[1]))
    return out


@torch.no_grad()
def evaluate(model, items, bs=64):
    model.eval()
    preds = []
    for i in range(0, len(items), bs):
        chunk = items[i:i + bs]
        x, _, _, _ = collate([c[0] for c in chunk], [c[1] for c in chunk])
        preds += [decode_ids(ids) for ids, _ in greedy_decode(model(x))]
    model.train()
    truths = [c[1] for c in items]
    return {
        "cer": float(np.mean([cer(p, t) for p, t in zip(preds, truths)])),
        "exact": float(np.mean([p == t for p, t in zip(preds, truths)])),
        "examples": list(zip(truths[:6], preds[:6])),
    }


def export_onnx(model, path: Path):
    model.eval()
    dummy = torch.zeros(1, 1, HEIGHT, 256)
    torch.onnx.export(model, dummy, str(path), input_names=["image"], output_names=["logp"],
                      dynamic_axes={"image": {0: "batch", 3: "width"}, "logp": {0: "batch", 1: "time"}},
                      opset_version=17, dynamo=False)
    model.train()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cache")
    ap.add_argument("out")
    ap.add_argument("--minutes", type=float, default=60)
    ap.add_argument("--batch", type=int, default=48)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--init", help="start from this checkpoint (fine-tuning)")
    ap.add_argument("--warmup", type=int, default=300)
    ap.add_argument("--p-human", type=float, default=0.45, help="share of MathWriting human inks per batch")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    torch.set_num_threads(3)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(args.cache, "rb") as f:
        cache = pickle.load(f)
    texts = homework_texts(60, base=10_000 * (args.seed + 1))   # training problems
    mix = Mixture(cache, args.seed, texts)
    val_human = fixed_set(cache, cache["valid"], 600, 1)
    # Validation problems come from a separate seed range, so they are new problems.
    val_comp = fixed_set(cache, None, 400, 2, composed=True)
    print(f"train human={len(mix.human)} synth={len(mix.synth)} homework lines={len(texts)} "
          f"glyph classes={len(mix.glyphs)}; val human={len(val_human)} composed={len(val_comp)}", flush=True)
    loader = iter(torch.utils.data.DataLoader(Batches(cache, texts, args.batch, args.seed, args.p_human), batch_size=None,
                                              num_workers=2, prefetch_factor=4, persistent_workers=True))

    model = CRNN()
    if args.init:
        model.load_state_dict(torch.load(args.init))
        print("initialised from", args.init, flush=True)
    print("parameters:", sum(p.numel() for p in model.parameters()), flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    ctc = nn.CTCLoss(blank=0, zero_infinity=True)
    deadline = time.time() + args.minutes * 60
    total_est = None
    step, best, log = 0, 1e9, []
    t0 = time.time()
    while time.time() < deadline:
        x, targets, lengths, _ = next(loader)
        # One-cycle-ish schedule over the time budget.
        frac = (time.time() - t0) / (deadline - t0)
        lr = args.lr * min(1.0, (step + 1) / args.warmup) * (0.5 * (1 + math.cos(math.pi * min(frac, 1.0))) * 0.97 + 0.03)
        for g in opt.param_groups:
            g["lr"] = lr
        logp = model(x)
        T = logp.shape[1]
        loss = ctc(logp.transpose(0, 1), targets, torch.full((x.shape[0],), T, dtype=torch.long), lengths)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        opt.step()
        step += 1
        if step % 50 == 0:
            print(f"step {step} loss {loss.item():.3f} lr {lr:.5f} {time.time() - t0:.0f}s", flush=True)
        if step % 500 == 0 or time.time() >= deadline:
            h, c = evaluate(model, val_human), evaluate(model, val_comp)
            score = h["cer"] + c["cer"]
            rec = {"step": step, "seconds": round(time.time() - t0), "val_human": h, "val_composed": c}
            log.append({k: v for k, v in rec.items()})
            print(json.dumps({"step": step, "human_cer": round(h["cer"], 4), "human_exact": round(h["exact"], 3),
                              "composed_cer": round(c["cer"], 4), "composed_exact": round(c["exact"], 3)}), flush=True)
            print("   ", c["examples"][:3], flush=True)
            if score < best:
                best = score
                torch.save(model.state_dict(), out / "ocr.pt")
                export_onnx(model, out / "ocr.onnx")
    (out / "train_log.json").write_text(json.dumps(log, indent=1))
    print("done; best combined CER", round(best, 4))


if __name__ == "__main__":
    main()
