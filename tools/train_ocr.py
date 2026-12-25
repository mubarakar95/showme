"""Train ShowMe's handwriting line reader on CPU.

  python tools/train_ocr.py data/ocr_cache.pkl data/wide/ --wide --minutes 150                      # 1. every human line
  python tools/train_ocr.py data/ocr_cache.pkl models/ --init data/wide/wide.pt --minutes 60        # 2. the reader's own format
      (--style samples/real-handwriting adapts it to a writer)

Each batch mixes three sources, rendered fresh with augmentation every time:
  * human inks from MathWriting's train split                       45%
  * MathWriting synthetic inks                                      15%
  * homework working composed from real handwritten glyphs           40%

With --wide the first two may hold any one-line maths, and parts of fractions, in a wider alphabet (showme.ocr.wide):
19 times as many human lines. The second step keeps the reader's own 72 characters, and leaves out the fraction parts
that the first model reads as something else entirely (a cut in the wrong place).

Validation: MathWriting *valid* (unseen writers) and a fixed composed set.
Saves the best checkpoint by combined CER and exports ONNX for the server. What is validated and saved is a running average
of the weights.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import pickle
import random
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.ocr.compose import compose  # noqa: E402
from showme.ocr.data import CHARS, HEIGHT, augment, decode_ids, greedy_decode, prepare_crop, render_strokes  # noqa: E402
from showme.ocr.metrics import cer, edit_distance  # noqa: E402
from showme.ocr.model import CRNN  # noqa: E402
from showme.ocr.problems import to_plain, worked  # noqa: E402
from showme.ocr.style import compose_bitmap, cut_glyphs, extract_lines, style_strokes  # noqa: E402
from showme.ocr.wide import narrow  # noqa: E402

MAX_LABEL = 30
BUCKET = 12   # batches built at a time, sorted by width, so little of a batch is padding


class Lines:
    """The wide rows of one split (tools/build_ocr_cache.py), some of them more likely to be drawn than others."""

    def __init__(self, rows: dict, alphabet: list[str], p_line: float = 0.6, keep: np.ndarray | None = None):
        self.rows = rows
        self.at_point = np.r_[0, np.cumsum(rows["n_points"])]
        self.at_stroke = np.r_[0, np.cumsum(rows["n_strokes"])]
        known = set(alphabet)
        ok = np.array([all(t in known for t in ts) for ts in rows["tokens"]])
        if keep is not None:
            ok &= keep
        # Longer lines teach more than another "dt"; whole lines are what the reader meets.
        w = np.sqrt([len(t) for t in rows["tokens"]]) * ok
        part = rows["fraction"]
        for kind, share in ((~part, p_line), (part, 1 - p_line)):
            if w[kind].sum() > 0:
                w[kind] *= share / w[kind].sum()
        self.n = int(ok.sum())
        self.cum = np.cumsum(w) / w.sum()

    def __getitem__(self, i: int) -> tuple[list[np.ndarray], list[str]]:
        pts = self.rows["points"][self.at_point[i]:self.at_point[i + 1]].astype(np.float32)
        cuts = np.cumsum(self.rows["strokes"][self.at_stroke[i]:self.at_stroke[i + 1]])[:-1]
        return np.split(pts, cuts), self.rows["tokens"][i]

    def draw(self, rng: random.Random):
        return self[min(int(np.searchsorted(self.cum, rng.random(), side="right")), len(self.cum) - 1)]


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
    def __init__(self, cache: dict, seed: int, texts: list[str] | None = None, style: dict | None = None,
                 lines: tuple[Lines, Lines] | None = None):
        self.rng = random.Random(seed)
        self.nrng = np.random.default_rng(seed)
        self.lines = lines   # human, synthetic
        self.glyphs = cache["glyphs"]
        self.texts = texts
        self.p_human = 0.45
        self.p_style = 0.35
        self.style = style   # {"glyphs": writer's glyph bitmaps, "lines": [(mask, text)]}
        if lines:   # training, not the fixed validation set
            self.glyphs = {k: list(v) for k, v in self.glyphs.items()}
            for k, v in style_strokes(150, seed).items():
                self.glyphs[k] = self.glyphs.get(k, []) + v

    def text(self) -> str:
        while True:
            if self.texts:
                text = self.rng.choice(self.texts)
            else:
                w = worked(self.rng, p_mistake=0.4)
                text = to_plain(self.rng.choice(w.lines)).replace(";", "or")
            if 0 < len(text) <= MAX_LABEL:
                return text

    def writer(self):
        """A sample in the writer's own style, as the reader sees it at run time."""
        if self.rng.random() < 0.3:
            mask, text = self.rng.choice(self.style["lines"])
        else:
            while True:
                text = self.text()
                mask = compose_bitmap(text, self.style["glyphs"], self.glyphs, self.rng, self.nrng)
                if mask is not None:
                    break
        if self.rng.random() < 0.5:   # writing width varies
            mask = cv2.resize(mask, None, fx=self.rng.uniform(0.8, 1.25), fy=1.0, interpolation=cv2.INTER_NEAREST)
        return augment(prepare_crop(mask), self.nrng), text

    def composed(self):
        while True:
            if self.texts:
                text = self.rng.choice(self.texts)
            else:
                w = worked(self.rng, p_mistake=0.4)
                text = to_plain(self.rng.choice(w.lines)).replace(";", "or")
            if not (0 < len(text) <= MAX_LABEL):
                continue
            glyphs = self.glyphs
            if self.lines and self.rng.random() < 0.5:   # one hand writes its 3s alike
                glyphs = {c: [self.rng.choice(glyphs[c])] for c in set(text) if glyphs.get(c)}
            strokes = compose(text, glyphs, self.rng)
            if strokes is not None:
                return strokes, text

    def sample(self):
        """(strokes, text) or (image, text) when the image is already rendered."""
        if self.style and self.rng.random() < self.p_style:
            return self.writer()
        r = self.rng.random()
        if r < self.p_human:
            return self.lines[0].draw(self.rng)
        if r < self.p_human + 0.15:
            return self.lines[1].draw(self.rng)
        return self.composed()

    def batches(self, n: int):
        pairs = []
        for _ in range(n * BUCKET):
            item, text = self.sample()
            img = item if isinstance(item, np.ndarray) else render_strokes(item, self.nrng)
            if img.shape[1] // 4 < 2 * len(text) + 1:  # too narrow for CTC
                continue
            pairs.append((img, text))
        pairs.sort(key=lambda p: p[0].shape[1] + self.rng.random())
        chunks = [pairs[i:i + n] for i in range(0, len(pairs), n)]
        self.rng.shuffle(chunks)
        for c in chunks:
            if len(c) > n // 2:
                yield collate([i for i, _ in c], [t for _, t in c])


class Batches(torch.utils.data.IterableDataset):
    """Endless batches, built in worker processes so rendering overlaps training."""

    def __init__(self, cache, texts, batch, seed, lines, p_human=0.45, style=None, p_style=0.35, ids=None):
        self.cache, self.texts, self.batch, self.seed, self.lines = cache, texts, batch, seed, lines
        self.p_human, self.style, self.p_style, self.ids = p_human, style, p_style, ids

    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        wid = info.id if info else 0
        torch.set_num_threads(1)
        cv2.setNumThreads(1)
        mix = Mixture(self.cache, self.seed * 100 + wid + 1, self.texts, self.style, self.lines)
        mix.p_human, mix.p_style = self.p_human, self.p_style
        while True:
            for x, labels in mix.batches(self.batch):
                targets = torch.tensor([self.ids[c] for t in labels for c in t], dtype=torch.long)
                yield x, targets, torch.tensor([len(t) for t in labels], dtype=torch.long)


def collate(imgs, labels):
    w = max(i.shape[1] for i in imgs)
    w = int(math.ceil(w / 4) * 4)
    x = np.zeros((len(imgs), 1, HEIGHT, w), np.float32)
    for k, im in enumerate(imgs):
        x[k, 0, :, : im.shape[1]] = im / 255.0
    return torch.from_numpy(x), labels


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
        x, _ = collate([c[0] for c in chunk], [c[1] for c in chunk])
        # A wide model is judged as what it will be: only the reader's own characters can be read.
        preds += [decode_ids(ids) for ids, _ in greedy_decode(model(x)[..., : len(CHARS) + 1])]
    model.train()
    truths = [c[1] for c in items]
    return {
        "cer": float(np.mean([cer(p, t) for p, t in zip(preds, truths)])),
        "exact": float(np.mean([p == t for p, t in zip(preds, truths)])),
        "examples": list(zip(truths[:6], preds[:6])),
    }


@torch.no_grad()
def misread(model, lines: Lines, alphabet: list[str], limit: float = 0.6, bs=256) -> np.ndarray:
    """Which fraction parts a trained wide model reads as something else entirely: the cut was in the wrong place."""
    model.eval()
    bad = np.zeros(len(lines.rows["tokens"]), bool)
    todo = [i for i in np.flatnonzero(lines.rows["fraction"])]
    todo.sort(key=lambda i: len(lines.rows["tokens"][i]))
    for k in range(0, len(todo), bs):
        rows = [lines[i] for i in todo[k:k + bs]]
        x, _ = collate([render_strokes(s) for s, _ in rows], [t for _, t in rows])
        with torch.autocast("cpu", torch.bfloat16):
            logp = model(x)
        for i, (_, truth), (ids, _) in zip(todo[k:k + bs], rows, greedy_decode(logp.float())):
            bad[i] = edit_distance([alphabet[j - 1] for j in ids], truth) > limit * len(truth)
    model.train()
    return bad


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
    ap.add_argument("--batch", type=int, default=96)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--init", help="start from this checkpoint (fine-tuning)")
    ap.add_argument("--warmup", type=int, default=300)
    ap.add_argument("--p-human", type=float, default=0.45, help="share of MathWriting human inks per batch")
    ap.add_argument("--every", type=int, default=1000, help="steps between validations")
    ap.add_argument("--wide", action="store_true", help="any one-line maths in a wider alphabet: the first step")
    ap.add_argument("--p-style", type=float, default=0.35, help="share of the writer's own style, with --style")
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--average", type=float, default=0.999, help="decay of the running average of the weights")
    ap.add_argument("--style", help="folder of a writer's labelled photos to adapt to (labels.json)")
    ap.add_argument("--style-train", help="comma-separated photo names to train on (default: all)")
    ap.add_argument("--style-test", help="comma-separated held-out photo names, reported only")
    ap.add_argument("--resume", action="store_true", help="carry on from state.pt in the out folder, if there is one: give the same options again")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    cv2.setNumThreads(1)                                        # its threads, once started here, would hang the forked worker
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(args.cache, "rb") as f:
        cache = pickle.load(f)
    texts = homework_texts(60, base=10_000 * (args.seed + 1))   # training problems
    alphabet = cache["alphabet"] if args.wide else list(CHARS)
    n_out = len(alphabet) + 1
    start = torch.load(args.init) if args.init else None
    saved = torch.load(out / "state.pt", weights_only=False) if args.resume and (out / "state.pt").exists() else None
    keep = saved["keep"] if saved else None
    if start is not None and not args.wide and len(start["head.bias"]) > n_out:
        full = CRNN(len(start["head.bias"]))
        full.load_state_dict(start)
        everything = Lines(cache["wide"]["train"], cache["alphabet"])
        if keep is None:
            keep = ~misread(full, everything, cache["alphabet"])
        print(f"left out {int((~keep).sum())} of {int(everything.rows['fraction'].sum())} fraction parts: misread", flush=True)
        start = narrow(start)
    lines = (Lines(cache["wide"]["train"], alphabet, keep=keep), Lines(cache["wide"]["synthetic"], alphabet, p_line=0.8))
    val_human = fixed_set(cache, cache["valid"], len(cache["valid"]), 1)
    # Validation problems come from a separate seed range, so they are new problems.
    val_comp = fixed_set(cache, None, 400, 2, composed=True)
    print(f"train human={lines[0].n} synth={lines[1].n} homework lines={len(texts)} "
          f"characters={len(alphabet)}; val human={len(val_human)} composed={len(val_comp)}", flush=True)
    style, val_style = None, []
    if args.style:
        photos = Path(args.style)
        names = args.style_train.split(",") if args.style_train else sorted(json.loads((photos / "labels.json").read_text()))
        theirs = extract_lines(photos, names)
        style = {"glyphs": cut_glyphs(theirs), "lines": theirs}
        print(f"style: {len(theirs)} lines, {sum(map(len, style['glyphs'].values()))} glyphs from {len(names)} photos", flush=True)
        if args.style_test:
            val_style = [(prepare_crop(m), t) for m, t in extract_lines(photos, args.style_test.split(","))]
            print(f"held-out writer lines: {len(val_style)}", flush=True)
    loader = iter(torch.utils.data.DataLoader(
        Batches(cache, texts, args.batch, args.seed + (saved["step"] if saved else 0), lines, args.p_human, style, args.p_style, {c: i + 1 for i, c in enumerate(alphabet)}),
        batch_size=None, num_workers=1, prefetch_factor=16, persistent_workers=True))

    model = CRNN(n_out)
    if start is not None:
        model.load_state_dict(start)
        print("initialised from", args.init, flush=True)
    print("parameters:", sum(p.numel() for p in model.parameters()), flush=True)
    model.conv = model.conv.to(memory_format=torch.channels_last)   # a third faster on a CPU
    average = copy.deepcopy(model)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4, fused=True)
    floats = [[t for t in m.state_dict().values() if t.is_floating_point()] for m in (average, model)]
    ctc = nn.CTCLoss(blank=0, zero_infinity=True)
    step, skipped, best, log = 0, 0, 1e9, []
    t0 = time.time()
    if saved:
        for m, name in ((model, "model"), (average, "average"), (opt, "opt")):
            m.load_state_dict(saved[name])
        step, skipped, best, log = saved["step"], saved["skipped"], saved["best"], saved["log"]
        t0 -= saved["seconds"]
        print(f"resumed at step {step}, {saved['seconds']:.0f}s", flush=True)
    deadline = t0 + args.minutes * 60

    def save_state():                                          # whole or not at all, should the machine stop in the middle
        torch.save({"model": model.state_dict(), "average": average.state_dict(), "opt": opt.state_dict(), "step": step, "skipped": skipped,
                    "best": best, "log": log, "keep": keep, "seconds": time.time() - t0}, out / "state.tmp")
        (out / "state.tmp").replace(out / "state.pt")
    while time.time() < deadline:
        x, targets, lengths = next(loader)
        # One-cycle-ish schedule over the time budget.
        frac = (time.time() - t0) / (deadline - t0)
        lr = args.lr * min(1.0, (step + 1) / args.warmup) * (0.5 * (1 + math.cos(math.pi * min(frac, 1.0))) * 0.97 + 0.03)
        for g in opt.param_groups:
            g["lr"] = lr
        with torch.autocast("cpu", torch.bfloat16):   # twice as fast on a CPU with AMX
            logp = model(x.to(memory_format=torch.channels_last))
        logp = logp.float()
        T = logp.shape[1]
        loss = ctc(logp.transpose(0, 1), targets, torch.full((x.shape[0],), T, dtype=torch.long), lengths)
        opt.zero_grad()
        loss.backward()
        size = nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        if not (torch.isfinite(loss) and torch.isfinite(size)):
            # Once in some thousand steps the gradient comes out as NaN. The same batch is fine when tried again, so it is not the
            # data. One such step would turn every weight into NaN: leave it out, and undo what it did to the normalisation.
            skipped += 1
            where = [n for n, p in model.named_parameters() if not torch.isfinite(p.grad).all()]
            print(f"skipped a step after {step}: loss {loss.item()}, gradient {size.item()}, not finite in {where}", flush=True)
            torch.save({"x": x, "targets": targets, "lengths": lengths, "model": model.state_dict()}, out / "skipped.pt")
            if skipped > 5 + step // 1000:
                raise SystemExit("too many steps that are not finite")
            for a, b in zip(average.buffers(), model.buffers()):
                b.copy_(a)
            continue
        opt.step()
        step += 1
        with torch.no_grad():
            d = min(args.average, step / (step + 20))
            torch._foreach_lerp_(*floats, 1 - d)
        if step % 200 == 0:
            print(f"step {step} loss {loss.item():.3f} lr {lr:.5f} {time.time() - t0:.0f}s", flush=True)
        if step % 1000 == 0:
            save_state()
        if step % args.every == 0 or time.time() >= deadline:
            h, c = evaluate(average, val_human), evaluate(average, val_comp)
            score = h["cer"] + c["cer"]
            rec = {"step": step, "seconds": round(time.time() - t0), "val_human": h, "val_composed": c}
            if val_style:  # held-out photos: reported, never used to pick the checkpoint
                w = evaluate(average, val_style)
                rec["held_out_writer"] = w
                print(json.dumps({"held_out_writer_cer": round(w["cer"], 4), "exact": round(w["exact"], 3)}), flush=True)
            log.append({k: v for k, v in rec.items()})
            print(json.dumps({"step": step, "human_cer": round(h["cer"], 4), "human_exact": round(h["exact"], 3),
                              "composed_cer": round(c["cer"], 4), "composed_exact": round(c["exact"], 3)}), flush=True)
            print("   ", c["examples"][:3], flush=True)
            if score < best:
                best = score
                if args.wide:
                    torch.save(average.state_dict(), out / "wide.pt")
                else:
                    torch.save(average.state_dict(), out / "ocr.pt")
                    export_onnx(average, out / "ocr.onnx")
            save_state()
    (out / "train_log.json").write_text(json.dumps(log, indent=1))
    (out / "state.pt").unlink(missing_ok=True)
    print("done; best combined CER", round(best, 4))


if __name__ == "__main__":
    main()
