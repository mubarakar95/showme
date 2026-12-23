# Cooking track on real video (CaptainCook4D)

The first test of the cooking track on real footage, and the result is that it does not work yet. On real video it
recognises **4 of 40 steps** (1 of 40 with the app's default detector), against 100% on simulated cooks. This page
records what was run, the numbers, and why each part fails.

## Data

[CaptainCook4D](https://captaincook4d.github.io/captain-cook/) (Peddi et al., 2023): people cooking from recipes,
filmed with a **head-mounted GoPro**, some of them making deliberate mistakes. Step labels with times and the recipe
task graphs come from [CaptainCook4D/annotations](https://github.com/CaptainCook4D/annotations) (MIT). The videos are
downloaded with their [downloader](https://github.com/CaptainCook4D/downloader) (360p, 30 fps). They are **not** in
this repository.

Recipe: **tomato mozzarella salad** (activity 12), chosen because its steps fit ShowMe's facts: slice (saw), lay
slices on a platter (transfer), season, sprinkle, drizzle (held over). `recipes/salad.json` copies the dataset's task
graph: rinse → dry → slice → place → {salt, pepper, cheese, Italian seasoning} → oil.

| Recording | Length | Labelled mistakes | Use |
|---|---|---|---|
| 12_17 | 4.1 min | none | **development**: the detector and threshold were chosen by looking at it |
| 12_2, 12_16 | 7.1, 5.6 min | none | held out |
| 12_26 | 5.5 min | oil skipped | held out |
| 12_41 | 7.8 min | salt, pepper, cheese, seasoning done before the slices were on the platter | held out |
| 12_43 | 3.3 min | salt, pepper, cheese, oil skipped | held out |

Truth files (`samples/cc4d/*.json`) are made by `tools/cc4d_truth.py`. Each video runs through the live pipeline
with `tools/run_video.py`. A step counts as recognised if ShowMe marks it done between its labelled start and 5 s
after its labelled end.

## Results (held-out: 5 cooks, 40 steps, 9 planted mistakes)

| | App default (YOLOE-11s + kitchen-tuned head) | YOLOE-11m, text prompts only |
|---|---|---|
| Steps recognised | 1/40 | **4/40** (rinse 1/5, slice 1/5, place 2/5; none of the seasoning steps) |
| Planted mistakes caught | 0/9 | 1/9 |
| False alarms | 19 | 24 |
| Detection, CPU (per frame it runs on) | 118 ms | 289 ms |
| Development video 12_17 | 1/9 | 3/9 |

Per-recording numbers: [REAL_VIDEO.json](REAL_VIDEO.json).

## Why it fails

`run_video.py --trace` records, frame by frame, which recipe objects ShowMe had in its scene and which it thought were
held. Comparing that with the labels separates perception failures from reasoning failures.

**1. The kitchen-tuned detector is worse on this footage than no tuning.** Share of each step's frames in which the
main object was in the scene (held-out mean):

| Object | 11s + tuned head | 11m, prompts |
|---|---|---|
| tomato (rinse) | 20% | 68% |
| cutting board (place) | 29% | 66% |
| knife (slice) | 0% | 30% |
| oil bottle | 0% | 71% |
| cheese bag | 20% | 26% |
| salt / pepper / seasoning | 36% / 12% / 56% | 12% / 39% / 61% |

The head was tuned on Open Images: third-person photos, mostly whole objects at a distance. These frames are 360p,
fisheye, often blurred, and seen from above at arm's length. Tuning to one look cost generality on another. The larger
model with plain text prompts did better on every object that matters except salt.

**2. Holding is inferred from geometry, and that breaks here.** ShowMe decides what a hand holds by which recipe
object's box is under the palm. In these videos the hand often holds something that is not a recipe object (a
measuring spoon of pepper), so the platter beneath gets marked as held (80–99% of the frames of the seasoning steps).
The oil bottle was in view 71% of the time during the oil step but counted as held only 5%: a hand wrapped round a
bottle covers it, and the detector loses it exactly while it is being used.

**3. The spatial facts assume a fixed camera.** "Held over the platter" means *above it in the image*, which is
right for a phone propped up in front of the worktop, and wrong for a head-mounted camera looking straight down.
The head also turns constantly, so things leave the view mid-step.

**4. The recipe has to match how people actually cook.** Every cook measured salt, pepper and seasoning with
measuring spoons. The recipe expected the container to move to the platter, so even perfect detection would have
missed those steps.

**5. One missed step floods the cook with alarms.** When "dry the tomato" is not seen, every later step looks out of
order, and the tracker says so ("That was early..."). Most false alarms are this cascade, not new mistakes.

The reasoning layer was right on what it saw. The single caught mistake (12_41, pepper before the slices were placed)
and the steps it recognised were credited at the right moment. Failures 1–3 are perception, 4 is recipe writing,
5 is policy.

## What would fix it, in order

1. **Hand–object contact from the image**, not box geometry: a detector trained for "this hand holds this object"
   (for example the 100 Days of Hands hand-object detector) and, for objects ShowMe was not told about, an
   "unknown thing in hand" so that a spoon does not make the platter count as held.
   *Done:* [CONTACT.md](CONTACT.md). A hand-state classifier plus finger contact plus zoomed detection: 4/40 → 7/40
   steps, 1/9 → 2/9 mistakes, but 24 → 35 false alarms.
2. **A detector adapted to egocentric frames**, trained on egocentric kitchen data (EPIC-KITCHENS has object boxes),
   kept as a separate head next to the photo-tuned one, chosen by camera type.
   *Done:* [EGO_DETECTOR.md](EGO_DETECTOR.md). A class head trained on other CaptainCook4D cooks' frames labelled by
   eye (EPIC-KITCHENS was not reachable), with decoy classes for spoons and jars. Misnamed objects on test frames
   6.4% → 1.5%, held object right 28% → 42%; with contact 10/40 → 12/40 steps, false alarms 39 → 37. Knife and
   plate are found less often, and shakers are still called oil. A second round on mined hard examples (same
   page) stops "oil" being credited during the shaker steps (4 recordings → 1) and finds knives and plates in
   frames nearly twice as often, though still less often than the text prompts: 11/40 steps, 6 at the wrong time.
   It names held shakers worse, and a held-object validation set chose the first head again. A third head with
   more held shakers in training won on that set: 11/40 steps, 6 at the wrong time, 40 false
   alarms; whole-frame naming is worse (recipe objects found 55% → 48%). A fourth head brings that back (57%) and is
   the default; it recognises no more steps (11/40, 7 at the wrong time, 37 false alarms).
3. **View-independent facts**: "over" as the held object overlapping the target while tilting, not as "above it in
   the image".
   *Done for "over":* [VIEW_GEOMETRY.md](VIEW_GEOMETRY.md). Overlap counts as over while a hand is at the held
   object: larger detector 4/40 → 9/40 steps, with contact 7/40 → 10/40. False alarms rise (24 → 26, 35 → 39),
   mostly "can't see" alarms for the next step, and so do steps done at the wrong time (4 → 5, 7 → 11). Those are
   mostly a misnamed object in the hand. Tilt, motion and duration were measured on nine dev recordings and do not
   tell right from wrong. Transfers still use the palm's position.
4. **Missing evidence is not a mistake**: when a prerequisite was not seen, mark it "not seen" and keep going rather
   than flag every later step as out of order.
5. Recipes written from footage of real cooks (measuring spoons included).

Until then, ShowMe's cooking track should be described as working on simulated cooks and with a fixed phone in
controlled conditions, not on real-world video.

## Reproduce

```bash
git clone https://github.com/CaptainCook4D/annotations ../cc4d-annotations
# videos: CaptainCook4D downloader, GoPro 360p, recordings 12_2 12_16 12_17 12_26 12_41 12_43
python tools/cc4d_truth.py ../cc4d-annotations 12_41 --out samples/cc4d/12_41.json   # labels are already here
python tools/run_video.py 12_41_360p.mp4 --recipe salad --truth samples/cc4d/12_41.json --trace          # app default
python tools/run_video.py 12_41_360p.mp4 --recipe salad --truth samples/cc4d/12_41.json --trace \
    --prompts-only --weights yoloe-11m-seg.pt --conf 0.15                                              # larger detector
```

Credit: CaptainCook4D, Peddi et al., *CaptainCook4D: A Dataset for Understanding Errors in Procedural Activities*
(arXiv:2312.14556). Annotations MIT; videos are theirs and are not redistributed here.
