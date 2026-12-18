# Model card: ShowMe handwriting line reader

**File:** `models/ocr.onnx` (ONNX, ~4.8 MB) · weights `models/ocr.pt`
**Task:** read one line of handwritten school maths (e.g. `3(x-2)=2x+5`, `x^2-5x+6=0`, `x=2 or x=3`) from an ink mask.
**Code:** `server/showme/ocr/`, trained by `tools/train_ocr.py`, evaluated by `tools/benchmark.py`.

## Architecture
CRNN with CTC: 6 convolution blocks (32 px input height, so the sequence is 1/4 of the image width), then a 2-layer BiLSTM (128 per direction), then a linear layer over 72 characters plus a blank.
It has **1.21M parameters**. Greedy decoding. Per-character probabilities give a line confidence (the minimum over characters), which `RoutedRecognizer` uses to decide when to fall back to a large vision model.

**Why this design:** reading must happen every time new ink appears, on a CPU, in milliseconds. A CTC line reader is the smallest model that fits that budget. A vision-language model stays as the fallback, not the default.

## Input representation
The model reads the **ink mask** (white strokes on black), not camera pixels. The live pipeline extracts the same mask from the flattened page (adaptive threshold, with ruling and paper texture removed). Training on masks keeps lighting, paper colour and camera noise out of the domain gap.

## Training data
All of it is rendered fresh, with augmentation, at every step:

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
- **v3 (shipped):** v2 fine-tuned for 75 minutes at 1e-3 with **writer-style augmentation**: each pen stroke shifted, resized and wobbled, plus elastic warping of the image. The share of human inks went from 45% to 55%. The aim was to narrow the gap on writers the model has never seen.

## Results
Full tables are in [BENCHMARK.md](BENCHMARK.md).

| Evaluation | v1 | v2 | **v3** |
|---|---|---|---|
| MathWriting **test** lines, writers unseen (618 lines): CER | 0.229 | 0.222 | **0.200** |
| MathWriting test lines: exact match | 23.8% | 25.2% | **28.0%** |
| Homework pages through the full camera pipeline (standard 200): lines read exactly | 94.8% | 98.4% | **99.7%** |
| Homework pages (standard 200): **verdict correct** | 94.5% | 98.5% | **99.5%** |
| Homework pages, a separate fresh set of 300: verdict correct | – | 98.0% | **99.0%** |
| Latency, CPU | ~1.5 ms per line · ~30 ms per page | same | same |

v3 was chosen over v2 because it was better on every row, including the 300-page set that played no part in checkpoint selection.

## Error analysis that led to v2
Almost every v1 page failure was the same: the word **"or"** in solution lines (`x = 6 or x = 7` was read as `x=60 or x=7`). The v1 homework text had dropped the word "or", so the model had never seen it and read the "o" as a zero.
After fixing the generator and fine-tuning briefly, page verdict accuracy rose from 94.5% to 98.5%. The 3 remaining failures out of 200 are ordinary misreads: a dropped leading minus, 9 read as 1, 9 read as 4.

## Limitations: read before quoting numbers
- **The homework pages use glyphs from MathWriting's training writers.** That suite measures the pipeline and the homework domain, not generalisation to new writers. The MathWriting *test* row measures that, and it's much lower (28% exact). Those lines are broader maths (functions, words, capitals), but the gap is real.
- **The pages are synthetic photographs.** Real phone footage with shadows, curled pages and a hand in the shot hasn't been measured.
- **No 2D layout.** Fractions written stacked, roots and subscripts are out of scope. That needs an encoder-decoder reader.
- **The Gemini teacher and routing rows of the benchmark haven't been run yet** (they need an API key). So there's no measured comparison with a frontier model yet.

## Next
Distillation from Gemini on real page photos (label unlabelled pages with the teacher, then fine-tune), a real-footage test set, and a writer-held-out split of the glyph bank so the pages suite also measures new writers.
