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
         object boxes moved by optical flow (points on a hand left out)
         tracks → recipe roles (one pan, one jug) → holds (one object per hand)
         scene → history (last 12 s) → step tracker → planner → instructions
         SLOW LOOP (every ~0.8 s, background thread, ~100 ms)
         open-vocabulary detection (YOLOE) with the recipe's prompts
         → tracker (ids kept; names voted over time; late results shifted by
           the motion since their frame) → context votes for roles
```

### From detections to roles

The step tracker reasons about *roles*: "the pan", "the jug". The detector gives boxes with names that change from
one detection to the next. Between them sit four pieces (`scene/objects.py`, `scene/roles.py`, `cooking/observe.py`):

| Piece | What it does | Why |
|---|---|---|
| Name votes | a track keeps a decayed, score-weighted vote per name; a box under another name on the same spot updates it | one misreading no longer creates a second object |
| Re-identification | a track no box matched + a box of its name elsewhere = the same object, moved | a jug lifted to pour moves faster than optical flow follows |
| Exclusive roles | one object per role (recipe `"count"`, default 1), best evidence first, a bonus for keeping a role, half weight for a track the detector stopped confirming | a jug sometimes called "pan" loses "pan" to the pan and falls back to "jug"; ghosts don't keep roles |
| Context | `"found_on": "stove"`: a thing resting on the stove, not held, collects votes for "pan" | whatever sits on the stove is the pan, even if the detector says jug |
| Holds | one object per hand: keep it until the hand opens (not on a one-frame flicker); take a new one only while nearly still, the smallest box under the palm; never a fixture (`"fixed": true`) | a palm above the pan is also inside the stove's box; a hand carrying a pinch of sugar passes over the milk; a knife's box lags a sawing hand |
| Hand-free flow | optical flow ignores points near a hand unless that object is held | a hand reaching into a jar dragged the jar's box away |

These were found by running the *whole* live path on rendered video of simulated cooks
([LIVE_SIM_BENCHMARK.md](LIVE_SIM_BENCHMARK.md), `tools/bench_live_sim.py`): every frame drawn, optical flow on the
pixels, detection every 0.8 s, then tracker, roles, holds and steps. The scene-level benchmark above hands the step
tracker perfect object identities, so it could not see them.

**Recipes** (`recipes/*.json`) are step graphs. A step has an action (place, pour, transfer, saw, stir,
wait), the objects it uses, the steps it requires (so steps can run in parallel, e.g. chop the ginger while the
water heats) and a completion condition written in a small fact language:

| Condition | Meaning |
|---|---|
| `{"on": [a, b], "for": s}` | a rests on b (not held) for s seconds |
| `{"over": [a, b], "for": s}` | a is held over b: pouring, tipping in. Above it in the image (camera in front), or covering at least 30% of the smaller box with a hand at a (camera looking down) |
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
| high | 91–93% | 0.3–0.8 | 86–91% overall; skips hardest (60–68%) |

This measures the **reasoning layer** under noise; it is not a measure of perception, and simulated cooks are
tidier than real ones.

### Real video — [REAL_VIDEO.md](REAL_VIDEO.md)

Five held-out CaptainCook4D recordings (tomato mozzarella salad, head-mounted GoPro, 40 labelled steps, 9 planted
mistakes), run through `tools/run_video.py` with the recipe `recipes/salad.json`:

| | App default (11s + kitchen head) | YOLOE-11m, prompts only |
|---|---|---|
| Steps recognised | 1/40 | 4/40 |
| Mistakes caught | 0/9 | 1/9 |
| False alarms | 19 | 24 |
| Detection, CPU | 118 ms | 289 ms |

The reasoning layer credits what it sees correctly; perception fails. The photo-tuned head is worse than none on
egocentric frames, held tools and bottles are covered by the hand, a spoon in the hand makes the platter look held,
and one missed step makes every later one look out of order.

### Hand–object contact — [CONTACT.md](CONTACT.md)

What a hand holds now comes from the image (`scene/contact.py`): a hand-state classifier on a crop around each hand
(free / holding / touching), the box the fingers touch rather than the box under the palm, and detection on a zoomed
crop around each hand. On 514 test hand crops labelled by eye, the right held object goes from 8% to 28%. The ceiling
is the detector, which finds the held object near the hand in only 53% of them. On the five videos it gives
4/40 → 7/40 steps and 1/9 → 2/9 mistakes, with false alarms 24 → 35. It is opt-in
(`run_video.py --contact models/hand-state.pt --zoom 320`).

### A class head for head-camera frames — [EGO_DETECTOR.md](EGO_DETECTOR.md)

YOLOE-11m's class branch retrained on 1.4k boxes from nine other CaptainCook4D cooks, labelled by eye on contact
sheets, with spoon, bowl and container as decoy classes no role binds to (`run_video.py --ego`). On test frames,
recipe objects misnamed 6.4% → 1.5% and decoys given a recipe name 31% → 4%; held object named right 28% → 42%.
Knife and plate get worse. End to end, with contact: 10/40 → 12/40 steps, false alarms 39 → 37. A second head,
trained with 229 mined hand and disagreement regions and an oil threshold of its own, finds knives and plates in
frames nearly twice as often (25% / 27% → 44% / 49%) and ends "oil" credited during the shaker steps (4 recordings
→ 1), but names held objects less well (42% → 35%); end to end 11/40 steps, 6 at the wrong time (from 9), 31 false
alarms. On a held-object validation set (555 crops from the validation cooks, 121 of them held shakers and oil
bottles) the first head names held objects better (55% of crops right against 53%; per object 41% against 32%),
because the second head often does not detect a held shaker at all. A third head, trained with 191 more held
regions from the shaker and oil steps, gets 57% there: on test it names held objects as well as
the first head (52.5% of crops right against 51.8%) and ends 11/40 steps with 6 at the wrong time, but 40 false
alarms, and finds fewer recipe objects in whole frames (55% → 48%). A fourth, trained with whole frames repeated and
with its own thresholds, is the default: 57% found in whole frames, the hand about the same (51.0%), still 11/40 steps.

### Perception on real photos — [KITCHEN_VISION.md](KITCHEN_VISION.md)
350 Open Images kitchen photos, ShowMe's kitchen vocabulary (16 object types):

| Detector | ms / frame (CPU) | Right name (recall @ 0.2) | Located, any name | AP50 (lower bound) |
|---|---|---|---|---|
| YOLOE-11s, text prompts | 111 | 33% | 79% | 0.33 |
| YOLOE-11m, text prompts | 317 | 35% | 87% | 0.36 |
| YOLOE-11s, linear probe (last conv only) | 83 | 34% | 64% | 0.43 |
| **YOLOE-11s, class branch tuned (default)** | **82** | **41%** | 72% | **0.46** |

**Finding:** off the shelf, the detector finds kitchen things but often names them wrong — 92 of 106 kettles were
boxed, as jug (38), cup (25) or teapot (25). Naming among similar vessels, not localisation, is the weak link.

**Kitchen-tuned detector** (`tools/make_kitchen_set.py`, `tools/train_kitchen.py`):
- *Data:* Open Images **train** split (the benchmark is validation + test, so no photo is in both); 3,576 photos picked
  rarest object first, ~260 per object (spatula: all 33 there are); photos with group-of or drawn boxes dropped;
  300 held out for validation.
- *What trains:* only the class branch of the head. Backbone, neck and box branch stay frozen: localisation was
  already good, and freezing keeps the features identical to the base model's (that is what makes the merge below
  possible). It starts from the text embeddings of the class names, so step 0 is the zero-shot model.
- *Cost:* 4 epochs on a 4-core CPU, ~15 min each (validation mAP50 0.28 → 0.46 → 0.49 → 0.51 → 0.52, flat by then).
  A pure linear probe (last 1×1 conv only, 3 epochs) reached 0.37: it ranks better than zero-shot (AP50 0.43) but its
  scores stay low, so recall at the 0.2 threshold barely moves. Opening the whole class branch was worth it.
- *Gains:* kettle 0% → 22% right (AP50 0.00 → 0.26), saucer 22% → 67%, board 11% → 37%, teapot 26% → 35%,
  bowl 34% → 40%; AP50 up for 11 of 16 objects.
- *Losses, reported as they are:* cup 67% → 49% and plate 60% → 29%. The prompted model had many synonyms (29 prompts for
  16 objects) and so more boxes; the tuned head is stricter, which also lowers "located, any name" (79% → 72%). The
  tuned model's AP50 is higher, so a lower threshold for tuned classes would trade some of that back; not done yet.
- *One pass, still open-vocabulary:* recipes name things Open Images has no class for (tea tin, milk carton, sugar jar).
  `merge_tuned` (in `server/showme/scene/objects.py`) puts both class branches side by side on the shared features:
  objects the tuned model knows use its branch, the rest keep the base branch with their text prompts. It checks that
  every non-class weight really is shared and refuses otherwise. A recipe object can opt out with `"kitchen": null`
  (chai's saucepan: the tuned "pan" learnt frying pans and woks). On chai, 103 ms per detection vs 116 ms prompts-only.

Next: per-class thresholds for the tuned classes.

### The live path end to end (rendered video) — [LIVE_SIM_BENCHMARK.md](LIVE_SIM_BENCHMARK.md)
Each simulated cook rendered frame by frame and run through the live session. 3 cooks per recipe and plan:

| | Steps recognised (clean) | False alarms per clean cook | Planted mistakes caught |
|---|---|---|---|
| Before (detector names taken as they come, every object under a gripping palm "held") | chai 73%, sandwich 89% | chai 4.0, sandwich 2.3 | 20/27 |
| **After (roles, holds, re-identification, hand-free flow)** | **100%, 100%** | **0, 0** | **27/27** |

Before, a clean chai cook already raised "Not the milk yet" and never credited "add the ginger". Small sample (3 cooks
per cell, 33 cooks in all); the scene-level benchmark (225 cooks per level) is unchanged by this work.

### A detector that mixes up look-alikes — [ROLES_BENCHMARK.md](ROLES_BENCHMARK.md)
Simulated cooks through the real tracker, with each detection given its object's look-alike name (pan/jug/cup,
tea/milk/sugar, bread/cheese, plate/board) with probability p. 10 cooks per recipe and level (`tools/bench_roles.py`):

| p (wrong name) | Named right: per detection → roles | Steps recognised: per detection → roles | False alarms per cook |
|---|---|---|---|
| 20% | chai 73% → **99.7%**, sandwich 74% → **100%** | 96–98% → **100%** | 2.2–3.8 → **0** |
| 35% | 66–67% → **97.5–99%** | 93–95% → **98–99%** | 1.7–3.8 → **0.7–0.9** |
| 50% | 61% → 64–80% | 84–95% → 63–68% | 3.5–5.4 → 4.2–5.0 |
| 65% | 56% → 38–51% | 72–90% → 37–44% | 4.5–7.0 → 5.5–6.4 |

**Where it stops working:** voting assumes the detector is right more often than wrong for each object. Past about
50% wrong, it settles on the wrong name, and taking each detection as it comes does better (it is right some of the
time). Context helps where a recipe has it: at 50%, chai's pan context lifts steps from 36% to 68%, still short of
per-detection. This is why the detector was tuned first: tuning moves objects below that line, and binding cleans up
what is left.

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

Benchmarks: `python tools/bench_cooking.py`, `python tools/bench_live_sim.py`, `python tools/bench_roles.py` and `python tools/bench_kitchen_vision.py <openimages folder> --weights ...`
(a fine-tuned model with fixed classes is detected and scored by its own class names)
(the folder layout is described in the script; images come from the public Open Images bucket).

Your own video: `python tools/run_video.py <video> --recipe sandwich [--truth labels.json]` runs a recording through
the same pipeline and writes an annotated video and a scored report. What to film and how:
[samples/real-cooking/README.md](../samples/real-cooking/README.md).

## Limits
- **On real head-camera video it recognises at most 12 of 40 steps**, with 37 false alarms ([REAL_VIDEO.md](REAL_VIDEO.md),
  [EGO_DETECTOR.md](EGO_DETECTOR.md)); a fixed phone in a real
  kitchen is untested (filming guide: `samples/real-cooking/`).
- Role binding needs the detector right more often than wrong for each object (see above); below that, it locks in
  the error. Context (`found_on`) covers only objects with a usual place.
- Detector naming is better but still the weak link (41% right at the operating threshold); small things (spices, chopped ginger) are not detected at all, which is why "add the
  ginger" is a hand transfer, not an object fact.
- "Over" works seen from the front or from above ([VIEW_GEOMETRY.md](VIEW_GEOMETRY.md)); "on" and transfers still assume
  a phone in front of the worktop.
- Grip is judged from finger curl by default; the hand-state classifier (`--contact`) is better on head-camera video
  (balanced accuracy 0.33 → 0.52) but trained on 1.1k crops from one dataset.
