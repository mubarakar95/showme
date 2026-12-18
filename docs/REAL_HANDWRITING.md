# Real handwriting: first test and adaptation

**Data:** two phone photos of one student's algebra, cut into 16 problems (`samples/real-handwriting/`, labels in `labels.json`, written as the student wrote them, ✗ marks ignored). Linear equations, brackets, quadratics (one with a factorising mistake), simplifying, one crossed-out problem.

## What went wrong at first (v3)

| | Result |
|---|---|
| Lines read exactly | 7.3% |
| Character error | 0.473 |
| Verdict correct | 3 / 16 |

Two separate causes:

1. **Line finding.** Long `y` tails joined lines together, so three or four lines were read as one. *Fix:* bands taller than ~1.8 characters are split at deep valleys with a full line of ink on both sides, and each stroke then goes to the line holding its centre (a descender stays with its line; a crossing-out is cut to each line). All 16 photos now split correctly. Alone, this took verdicts from 3/16 to 4/16.
2. **Writing style.** This student writes `x` as two back-to-back arcs (read as `n` or `a`), `=` like a `z`, `+` like a hooked `t`, and `2` with a loop (read as `q` or `R`). None of these is common in MathWriting.

## Adapting the reader (v4)

Training samples in the writer's style (35% of each batch), on top of the usual data so nothing is forgotten:
- **Lines composed from the student's own characters.** Labelled lines are cut into characters automatically; a line's cuts are kept only if they match the label in number and pass shape checks (a `-` is wide and flat, a `1` narrow...). 34 lines gave 40 clean characters.
- **The student's real lines**, augmented.
- **Procedural** curly `x` and looped `2` glyphs added to the general glyph bank, for students who write the same way.

Code: `server/showme/ocr/style.py`; `tools/train_ocr.py --style samples/real-handwriting`.

## Held-out result (6 photos the model never saw: 02, 06, 09, 10, 13, b1)

| | v3 (+ new line splitter) | v4 trained on the other 10 photos |
|---|---|---|
| Lines read exactly | 9.5% | **57.1%** |
| Character error | 0.308 | **0.084** |
| Verdict correct | 2 / 6 | **4 / 6** |

The shipped v4 then trained on all 16 photos. On the general benchmarks it is level with v3 (MathWriting unseen writers CER 0.206 vs 0.200; 200 homework pages: verdict 100% vs 99.5%).

## Still wrong, and why
- `a` read as `x` in problem 13: there were no clean `a` samples from this writer in the 10 training photos.
- `3` read as `9` or `5` inside brackets: `(x-3)` written with the `x` curling into the bracket.
- A `✗` written after a line is read as part of it (`x=3x`). ShowMe should learn to ignore tick and cross marks.
- 21 held-out lines is a small sample: more photos would make these numbers firmer and the model better.

Reproduce: `python tools/eval_real.py samples/real-handwriting --only 02.jpg,06.jpg,09.jpg,10.jpg,13.jpg,b1.jpg --model <model.onnx>`.
