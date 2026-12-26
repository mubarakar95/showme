# Model card: ShowMe handwriting line reader

**File:** `models/ocr.onnx` (ONNX, ~4.8 MB) · weights `models/ocr.pt`
**Task:** read one line of handwritten school maths (e.g. `3(x-2)=2x+5`, `x^2-5x+6=0`, `x=2 or x=3`) from an ink mask.
**Code:** `server/showme/ocr/`, trained by `tools/train_ocr.py`, evaluated by `tools/benchmark.py`.

## Architecture
CRNN with CTC: 6 convolution blocks (32 px input height, so the sequence is 1/4 of the image width), then a 2-layer BiLSTM (128 per direction), then a linear layer over 71 characters plus a blank.
It has **1.21M parameters**. Greedy decoding. Per-character probabilities give a line confidence (the minimum over characters), which `RoutedRecognizer` uses to decide when to fall back to a large vision model.

**Why this design:** reading must happen every time new ink appears, on a CPU, in milliseconds. A CTC line reader is the smallest model that fits that budget. A vision-language model stays as the fallback, not the default.

## Input representation
The model reads the **ink mask** (white strokes on black), not camera pixels. The live pipeline extracts the same mask from the flattened page (adaptive threshold, with ruling and paper texture removed). Training on masks keeps lighting, paper colour and camera noise out of the domain gap.

## Training data
All of it is rendered fresh, with augmentation, at every step. This is what v1 to v4 learned from; v5 learned from far more human lines, see [below](#v5-19-times-as-many-human-lines).

| Share | Source | Size |
|---|---|---|
| 45% | MathWriting `train` (human inks), filtered to left-to-right maths | 7,892 lines |
| 15% | MathWriting `synthetic`, filtered | 36,850 lines |
| 40% | **Homework working composed from real handwritten glyphs.** Text comes from ShowMe's own step engine (linear, bracket and quadratic problems, about 40% with planted slips). Glyphs come from MathWriting `symbols` (70 classes). | 48k distinct lines |

**Filter:** LaTeX labels are converted to ShowMe's plain format. Anything without a left-to-right reading is dropped: stacked fractions, subscripts, roots, matrices. That keeps about 7% of MathWriting.

**Augmentation:** stroke thickness, shear, horizontal scale, baseline jitter, blur and re-threshold, dilation and erosion, speckle noise, small rotations.

## Training run
- **v1:** CPU only (4 cores), 90 minutes, 12.6k steps at batch 48, AdamW with cosine decay from 2e-3.
- **v2:** v1 fine-tuned for about 12 minutes at 7e-4, after error analysis (see below). The run was cut short by a container restart.
- **v3:** v2 fine-tuned for 75 minutes at 1e-3 with **writer-style augmentation**: each pen stroke shifted, resized and wobbled, plus elastic warping of the image. The share of human inks went from 45% to 55%. The aim was to narrow the gap on writers the model has never seen.
- **v4: adapted to a real writer.** The first real phone photos (16 problems, one student) read badly under v3, so v4 adds a **writer-style** source to training (35% of samples):
  - the student's own line crops (10% of those), augmented;
  - new homework lines **composed from the student's own characters**, cut automatically from their labelled lines (a cut is kept only if its strokes split into exactly as many characters as the label has, and every piece passes a shape check);
  - procedural variants of two school styles public data barely covers: an `x` written as two back-to-back arcs, and a `2` with a loop.

  First a 35-minute run trained on 10 photos with 6 **held out** to measure honestly; then 18 more minutes on all 16 photos for the model that shipped.
- **v5 (shipped): 19 times as many human lines.** See the next section.

### v5: 19 times as many human lines
v1 to v4 saw 7,892 human lines, because the filter kept only expressions written entirely in the reader's own characters. v5 has two steps:

1. **Everything on one line** (`--wide`): 152,123 human and 307,315 synthetic lines in an alphabet of 193 characters: subscripts, commas and Greek letters count too, and so do the parts of a fraction, cut apart at its bar. From scratch: 9,000 steps, then 72 minutes at 1.6e-3.
2. **The reader's own format:** the last layer is cut down to the 71 characters, then 40 minutes at 8e-4 on the 56,439 human lines and 76,057 synthetic ones that fit. 6,758 of the 101,107 fraction parts are left out, because the first model reads them as something else entirely (a cut in the wrong place). Shares: 22% the student's style, 47% human, 12% synthetic, 19% composed homework.

The validated weights are a running average. The shipped checkpoint is step 7,500 of 12,712, the best on validation; later ones were worse. Shape, size and speed are the same as v4's.

**On validation, which chose it:**

| | v4 | v5 |
|---|---|---|
| MathWriting *valid*, 775 lines: exact / CER | 41.0% / 0.200 | **45.9% / 0.174** |
| 300 homework pages, seeds the benchmark does not use: verdict / lines exact | 99.0% / 98.2% | 99.0% / 98.2% |
| 1,000 further pages (run after the benchmark): wrong verdicts / pages with a misread line | 20 / 39 | **12 / 25** |

## Results
Full tables are in [BENCHMARK.md](BENCHMARK.md).

| Evaluation | v1 | v2 | v3 | v4 | **v5** |
|---|---|---|---|---|---|
| **Real photos, held-out problems** (6 photos, 21 lines, never trained on): lines exact | – | – | 9.5% | 57.1% | 57.1% |
| Real photos, held-out: character error rate | – | – | 0.308 | **0.084** | 0.091 |
| Real photos, held-out: verdict correct | – | – | 2/6 | **4/6** | 1/6 |
| MathWriting **test** lines, writers unseen (618 lines): CER | 0.229 | 0.222 | 0.200 | 0.206 | **0.172** |
| MathWriting test lines: exact match | 23.8% | 25.2% | 28.0% | 26.9% | **33.0%** |
| Homework pages through the full camera pipeline (standard 200): lines read exactly | 94.8% | 98.4% | **99.7%** | **99.7%** | 99.5% |
| Homework pages (standard 200): **verdict correct** | 94.5% | 98.5% | 99.5% | **100%** | 99.5% |
| Homework pages, a separate fresh set of 300: verdict correct | – | 98.0% | 99.0% | not run | not run |
| Latency, CPU | ~1.5 ms per line · ~30 ms per page | same | same | same | same |

**What got worse in v5:**
- **Verdicts on the student's unseen photos: 4 of 6 → 1 of 6**, and 11 of 16 → 7 of 16 when every photo is read by a model that never saw it. As many lines are read exactly and fewer characters are wrong, but v5's mistakes look more like maths. With v4's recipe `3(x-2)=2x+5` was read as `5(-2)=2x+5` and the checker let it pass; with v5's it is `2(x-2)=2x+5`, which is a false alarm. The checker now asks about such a line first. The answer key behind these verdicts was also wrong for 3 of the 16 photos, so read them as rough. Details in [REAL_HANDWRITING.md](REAL_HANDWRITING.md#fewer-false-alarms-asking-first).
- **One of the 200 benchmark pages**: `-2a-1=-27` lost its last minus sign. On the 1,000 further pages v5 makes fewer mistakes than v4, so this is chance rather than a trend.

The held-out rows come from the 10-photo models (v5: `docs/train_log_v5_heldout.json`, `docs/real_heldout_results.json`; v4: `docs/train_log_v4_heldout.json`); the shipped models also trained on those 6 photos, so they can't be scored on them. The v3 real-photo numbers include the new line splitter, so the gain shown is the reader's alone. See [REAL_HANDWRITING.md](REAL_HANDWRITING.md).

v3 was chosen over v2 because it was better on every row, including the 300-page set that played no part in checkpoint selection.

## Error analysis that led to v2
Almost every v1 page failure was the same: the word **"or"** in solution lines (`x = 6 or x = 7` was read as `x=60 or x=7`). The v1 homework text had dropped the word "or", so the model had never seen it and read the "o" as a zero.
After fixing the generator and fine-tuning briefly, page verdict accuracy rose from 94.5% to 98.5%. The 3 remaining failures out of 200 are ordinary misreads: a dropped leading minus, 9 read as 1, 9 read as 4.

## What was tried for v5 and didn't work
- **The first pretraining run broke** after 9,000 steps: one gradient came out as NaN and turned every weight into NaN. The same batch is fine when tried again, so it is not the data; the cause is not known. The trainer now leaves such a step out. It has happened three more times since, and training carried on.
- **More of the student's style** (22%, 35% or 50% of samples) made no difference: character error 0.144, 0.146 and 0.148 on training photos left out, and slightly fewer MathWriting lines exact at each step up. That refuted the first explanation for the lost verdicts.
- **Training longer** made held-out writers worse. After step 7,500 validation fell from 45.8% to 44.4% of lines.

The MathWriting test lines and the 200 pages were each read once by v5, after it had been chosen. The 300 and 1,000 pages above are made like the 200, from the same letters.

## Limitations: read before quoting numbers
- **The homework pages use glyphs from MathWriting's training writers.** That suite measures the pipeline and the homework domain, not generalisation to new writers. The MathWriting *test* row measures that, and it's much lower (33% exact). Those lines are broader maths (functions, words, capitals), but the gap is real.
- **A misread that still looks like maths is a false alarm.** The checker asks about a line it may have misread, but trusts one the reader is sure of, and v5 is more often plausible when it is wrong.
- **Real handwriting is measured on one student, 16 problems.** v4 and v5 are adapted to that student. Another writer's style will start nearer v3's numbers (or MathWriting test's) until they add photos. The held-out set is 21 lines, so treat its percentages as rough.
- **Live video** with shadows, curled pages and a hand in the shot hasn't been measured; the real test used still photos.
- **No 2D layout.** Fractions written stacked, roots and subscripts are out of scope. That needs an encoder-decoder reader.
- **The Gemini teacher and routing rows of the benchmark haven't been run yet** (they need an API key). So there's no measured comparison with a frontier model yet.

## Next
Distillation from Gemini on real page photos (label unlabelled pages with the teacher, then fine-tune), a real-footage test set, and a writer-held-out split of the glyph bank so the pages suite also measures new writers.
