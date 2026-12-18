# Cooking track

Prop a phone over the worktop, pick a recipe, and ShowMe follows along: it tracks your hands and the
ingredients and tools, works out which step you are on, and **draws the step onto the real objects**.

![Not yet: the milk is picked up too early](img/cooking-not-yet.png)
![Chop: the ghost hand saws over the board, the knife glows](img/cooking-chop.png)

*Screenshots from the end-to-end test (simulated cook, see below); the same page runs on a live camera.*

## What you see

| Drawing | When |
|---|---|
| Glow round an object | the thing to pick up now (red: the wrong thing) |
| Dashed outline + "here" | where it goes |
| Marching arrow | from the object to its destination |
| **Ghost hand** | acts the step out on the spot: *carry* along an arc, *pour* tilting with drops, *transfer* (a spoonful), *saw* back and forth, *stir* in circles |
| Countdown ring | on the pan during timed steps |
| Banner | mistakes and missing items, spoken too if Voice is on |
| Step list | the recipe, with done / possible now / later |

All drawings are anchored to tracked objects (`{obj, u, v}`: a point in an object's box) and re-resolved every
animation frame in the browser, so they stay on the pan when the pan or the phone moves.

## How it works

```
frame ─► FAST LOOP (every frame, ~23 ms on CPU)
         hands (MediaPipe landmarks → palm, size, grip)
         object boxes moved by optical flow
         scene → history (last 12 s) → step tracker → planner → instructions
         SLOW LOOP (every ~0.8 s, background thread, ~120 ms)
         open-vocabulary detection (YOLOE) with the recipe's prompts
         → tracker (ids kept; late results shifted by the motion since their frame)
```

**Recipes** (`recipes/*.json`) are step graphs. A step has an action (place, pour, transfer, saw, stir,
wait), the objects it uses, the steps it requires (so steps can run in parallel, e.g. chop the ginger while the
water heats) and a completion condition written in a small fact language:

| Condition | Meaning |
|---|---|
| `{"on": [a, b], "for": s}` | a rests on b (not held) for s seconds |
| `{"over": [a, b], "for": s}` | a is held above b: pouring, tipping in |
| `{"transfer": [a, b]}` | a hand stays at a, then dwells over b, holding nothing else on the way |
| `{"motion": "stir" \| "saw", "near": b, "holding": a}` | the palm path near b is a loop (≥ 1.5 turns) or a line (≥ 3 strokes) |
| `{"timer": s}` | s seconds after the step became possible |

Design rules learned while benchmarking (each fixed a measured failure):
- **A missed detection is not evidence.** Facts are *unknown* in frames where an object or the hand is not seen,
  and timed facts are judged over the frames that could be judged.
- **Holding is sticky.** Grip readings flicker; something held a moment ago stays held while a hand is on it.
- **Stir vs saw by the path's shape** (width/length after light smoothing), not by counting reversals alone.
- **Passing over is not taking from**: a transfer needs the hand to pause at the source.

**Mistakes** raised as they happen:

| Kind | Example |
|---|---|
| order | the milk went in before the 2-minute boil |
| skipped | the recipe ended without "add the ginger" (often caught earlier as *order*) |
| early | picking up the milk while the pan isn't on the stove yet: "Not the milk yet. First, put the saucepan on the stove." |
| missing | "I can't see the cups. Bring them into view." |
| overdue | a timer ran out minutes ago and the next step hasn't started (boiling over) |

## Results

### Step tracking (simulated cooks) — [COOKING_BENCHMARK.md](COOKING_BENCHMARK.md)
A simulated cook does each recipe with one hand (reach, grip, carry, pour, saw, stir, wait) while perception is
corrupted: missed detections, jittery boxes, a hand that drops out, misread grips, false objects. 25 cooks per
recipe, noise level and planted mistake.

| Noise | Steps recognised | False alarms per cook | Planted mistakes caught |
|---|---|---|---|
| low / standard | **100%** (all during the action) | **0** | **100%** (225/225 per level) |
| high | 91–92% | 0.3–1.0 | 86–91% overall; skips hardest (60–68%) |

This measures the **reasoning layer** under noise; it is not a measure of perception, and simulated cooks are
tidier than real ones. Real footage is the next test.

### Perception on real photos — [KITCHEN_VISION.md](KITCHEN_VISION.md)
350 Open Images kitchen photos, ShowMe's kitchen vocabulary (16 object types):

| Detector | ms / frame (CPU) | Right name (recall @ 0.2) | Located, any name |
|---|---|---|---|
| YOLOE-11s (default) | 120 | 33% | 79% |
| YOLOE-11m | 297 | 35% | 87% |

**Finding:** off the shelf, the detector finds kitchen things but often names them wrong — 92 of 106 kettles were
boxed, as jug (38), cup (25) or teapot (25). Naming among similar vessels, not localisation, is the weak link. Next:
fine-tune a kitchen detector, and bind vessels to recipe *roles* by tracking (whatever was put on the stove is the pan).

Hands (MediaPipe): 37% of hands found in general web photos (small, gloved, far), 27 ms per frame. A cook's own hands
are big and close, the case the model is built for; still to be measured on footage.

## Try it

```bash
pip install -e ".[kitchen]" && python tools/get_models.py
cd server && uvicorn showme.app:app --port 8000      # http://localhost:8000/cook
```

Simulated cook end to end (no kitchen needed):
```bash
python tools/make_cooking_video.py chai cook.mjpeg --plan early:milk --seed 3
cd server && SHOWME_COOK=sim SHOWME_SIM_PLAN=early:milk SHOWME_SIM_SEED=3 uvicorn showme.app:app --port 8000
chromium --use-fake-device-for-media-stream --use-file-for-fake-video-capture=cook.mjpeg "http://localhost:8000/cook?recipe=chai&debug=1"
```
The video carries its frame number in a strip of cells (top left); the stand-in perception reads it back and answers
with the simulator's detections for that exact frame.

Benchmarks: `python tools/bench_cooking.py` and `python tools/bench_kitchen_vision.py <openimages folder>`
(the folder layout is described in the script; images come from the public Open Images bucket).

## Limits
- Not yet scored on real cooking video; the live path runs, but step accuracy on footage is unmeasured.
- Detector naming (above); small things (spices, chopped ginger) are not detected at all, which is why "add the
  ginger" is a hand transfer, not an object fact.
- One phone view, worktop seen from the front and above; the spatial facts assume that.
- Grip is judged from finger curl only.
