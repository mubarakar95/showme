# ShowMe: AI that draws the next step on your world

Live AI assistants can *see* through your camera now, but they can only **talk** back.
ShowMe **shows** you instead: it draws the next step onto your own camera view,
attached to the real objects, and keeps it attached while you and the camera move.

The first track is **homework**. Point a phone or webcam at a page of maths working and ShowMe:

- tracks the sheet of paper in real time and flattens it,
- reads the handwritten lines,
- checks every step symbolically (exact, not guessed by a language model),
- **circles the first wrong line** with a hand-drawn red ring, and
- **writes the correct or next line onto your page in "ghost ink"**, lined up with your handwriting.

You choose how much help to get: **Marks** (only where), **Nudge** (what to do) or **Show me** (the line itself).
Cooking and repair tracks come next, on the same engine (see [docs/ROADMAP.md](docs/ROADMAP.md)).

![Ghost ink correcting a wrong step](docs/img/homework-show-me.png)

## How it works: two speeds

```
camera ──frames──► FAST LOOP (every frame, ~3-5 ms)
                   find the page → page↔camera homography → keeps drawings glued to the paper
                   SLOW LOOP (only when the page is still AND new ink appeared)
                   flatten page → read lines → check steps (SymPy) → plan visual instructions
                                                                   │
browser ◄──────── corners every frame + visual instructions ───────┘
                   SVG in page coordinates, pinned with a CSS matrix3d perspective transform
```

Reading the page with a vision model takes about a second. Tracking the page takes milliseconds.
Splitting the two means the guidance never lags the paper, even though the reasoning behind it is slow.

**Visual instructions** are a small format (`server/showme/instructions.py`): `circle`, `check`, `ghost_ink`, `note`,
`arrow`, `highlight`, each anchored in a coordinate space. Homework uses the flattened page. Cooking and repair will
anchor to tracked objects.

| Part | Where | Notes |
|---|---|---|
| Page detection and tracking | `server/showme/vision/page.py` | OpenCV: brightness and edge contours, a paper-likeness check, smoothing, hold through dropouts, a "steady" signal |
| Handwriting lines, new-ink detection | `server/showme/vision/lines.py` | Ruling removal, projection profiles, max-pooled ink fingerprint |
| Safe maths parsing | `server/showme/reasoning/mathparse.py` | Character whitelist, explicit implicit multiplication, no `eval` of arbitrary text |
| Step checking and next step | `server/showme/reasoning/steps.py` | Linear (expand, collect, isolate, divide), quadratics (rearrange, factor, roots), expressions |
| **Our handwriting reader** | `server/showme/ocr/`, `models/ocr.onnx` | 1.2M-parameter CRNN + CTC trained on CPU, about 1.5 ms per line. See the [model card](docs/MODEL_CARD.md). |
| Recognisers | `server/showme/recognize/` | Local model first. Gemini only when a line is unsure or doesn't parse (routing). An oracle stand-in for tests. |
| Guidance planner | `server/showme/homework.py` | Hint levels, placement that never covers the student's later lines |
| Web client | `web/` | Camera, frame streaming with backpressure, perspective pinning, write-on animation, optional voice |
| Synthetic scenes | `server/showme/synth.py`, `tools/make_demo_video.py` | Handwriting-style pages photographed on a desk, with ground truth |

## Results

Full details are in [docs/BENCHMARK.md](docs/BENCHMARK.md) and [docs/MODEL_CARD.md](docs/MODEL_CARD.md).

| | |
|---|---|
| Homework pages through the full camera pipeline: **correct verdict** | **99.5%** (200 pages) |
| Homework lines read exactly | 99.7% |
| MathWriting test lines, writers never seen: CER / exact | 0.200 / 28.0% |
| Read time per page (CPU, local model) | ~30 ms |
| Overlay error while the page moves, with motion prediction | 14 px median (26 px without) |

The pages are synthetic photographs written with real handwritten glyphs.

**Real handwriting:** on a student's own photos, the reader went from 9.5% to 57% of lines read exactly on problems it never trained on, after adapting it to their style from 10 labelled photos (characters cut out automatically and recomposed into new lines). Details in [docs/REAL_HANDWRITING.md](docs/REAL_HANDWRITING.md).

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

# Reads handwriting with the bundled local model (models/ocr.onnx).
export GEMINI_API_KEY=...            # optional: fallback for lines the local model is unsure about
# export SHOWME_RECOGNIZER=gemini    # optional: Gemini only
# export SHOWME_GEMINI_MODEL=...     # optional; defaults to the gemini-flash-latest alias
cd server && uvicorn showme.app:app --port 8000
```

Open http://localhost:8000, allow the camera, and hold a page of working under it.
On a phone the camera needs HTTPS: run uvicorn with `--ssl-keyfile/--ssl-certfile`, or use a tunnel.

`SHOWME_RECOGNIZER=oracle` switches to a test stand-in that returns a fixed script (`SHOWME_ORACLE="2x + 3 = 11|2x = 14|x = 7"`).
It never reads the pixels.

### Demo without a camera

```bash
python tools/make_demo_video.py demo.mjpeg
chromium --use-fake-device-for-media-stream --use-file-for-fake-video-capture=demo.mjpeg http://localhost:8000
```

## Train and benchmark the reader

```bash
curl -O https://storage.googleapis.com/mathwriting_data/mathwriting-2024.tgz && tar xzf mathwriting-2024.tgz
python tools/build_ocr_cache.py mathwriting-2024 data/ocr_cache.pkl     # about 1 minute, 4 cores
python tools/train_ocr.py data/ocr_cache.pkl models/ --minutes 90       # CPU is enough
python tools/benchmark.py data/ocr_cache.pkl --pages 200                # writes docs/BENCHMARK.md
```

## Tests

```bash
pytest -q        # 75 tests: parsing safety, step logic, page tracking, ink detection, guidance, data and routing, WebSocket end to end
```

## Status

Built and verified:
- Page tracking within 8 px on synthetic scenes at several angles. The overlay stays pinned while the page slides and rotates, checked in Chromium with a fake camera.
- About 3–5 ms tracking per frame and about 50 ms round trip, measured on CPU in a local browser.
- Our own handwriting reader and the benchmark numbers above.
- Small frames for tracking, plus full-resolution keyframes for reading.
- Step checking and hints for linear equations, quadratics and expressions.

Not yet verified:
- **Gemini.** The code and response parsing are tested, but it hasn't been run against the live API. The benchmark's Gemini and routed rows need a key.
- **Live phone footage** with shadows, curled pages and hands in the way. Still photos from one student are tested so far.
