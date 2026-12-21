# Hand–object contact on real head-camera video

The real-video test ([REAL_VIDEO.md](REAL_VIDEO.md)) found that the way ShowMe decides what a hand holds is a main
cause of failure. It uses finger curl to tell a grip, then takes the smallest box under the palm. This page covers the
replacement and measures it.

## What changed (`server/showme/scene/contact.py`)

1. **Holding or not, from the image.** A small classifier (YOLO11s-cls, ImageNet-pretrained, 128 px, 6 ms per hand
   on CPU) looks at a square crop round each hand and says *free*, *holding* or *touching a surface*. It replaces
   finger curl, which reads "gripping" for almost every hand seen from above.
2. **Which object: what the fingers touch.** A holding hand takes the box its fingertips and finger joints are in.
   A box much bigger than the hand that the whole hand lies inside (a platter, the board) is a surface the hand is
   over, and it counts only if the fingers reach its edge. If no box touches the fingers, the hand holds *something
   else*, such as a spoon, and no recipe object is held.
3. **Zoomed detection.** The detector also runs on a 320 px crop round each hand, where held things are larger.

`tools/run_video.py --contact models/hand-state.pt --zoom 320` turns all three on (`CookingSession(contact=Contact(...))`).
The app's default is unchanged.

## Data and labels

No pretrained contact model could be used: the 100 Days of Hands weights have been taken off Google Drive, and the
Hands23 model and data are served only from a host whose TLS certificate has expired. So the labels were made here.

- **Train:** 1,136 hand crops from 14 CaptainCook4D recordings of 11 recipes, 4 of them the salad, by 7 people. One crop every 4 s, from
  `tools/hand_crops.py` (MediaPipe hands at 6 fps). Labelled by eye on contact sheets (`tools/crop_grid.py`):
  837 holding, 90 free, 90 touching, 119 can't tell. Frames within 1 s of a labelled crop, with the same hand, inherit
  its label (`tools/contact_data.py`), giving 5,100 training crops. Three of the recordings (12_17, 7_32, 22_40) are
  used only for validation.
- **Test:** 611 crops from the five held-out salad recordings of the real-video test, one every 3 s, labelled by
  eye with *which* object is held: knife, tomato, platter, oil, salt, pepper, seasoning, cheese, towel, board, or
  "something else" (spoon, sponge, tablet...). 514 are scored; 97 can't be told. Where both hands are in a crop, the
  sheets were re-drawn with the target hand marked; 9 of 90 such labels changed.
- **Held-object validation** (added for [EGO_DETECTOR.md](EGO_DETECTOR.md), to choose a detector head): 555 crops
  from the validation salad recordings 12_5, 12_17 and 12_51, labelled the same way, denser inside the steps where
  shakers and the oil are held. 488 are scored.
- Labels and hand geometry are in `samples/contact/{train,val,test}.jsonl`. Rebuild the crops with
  `python tools/hand_crops.py --from samples/contact/test.jsonl <videos> <out>`. The video frames themselves are not in
  this repository.

Caveats: test recordings are held out, but some of their cooks also appear in training recordings. One annotator (the assistant, labelling by eye), crops of 360p frames, and few free and touching examples
(27 and 31 in test). The step labels were shown next to the test sheets, so the annotator knew which step was
happening.

The classifier peaks after one epoch of fine-tuning and then overfits, since the inherited frames are near
duplicates of the labelled ones. The epoch and the holding threshold (P(hold) ≥ 0.15, the highest giving at least 90%
hold recall) were both chosen on the validation recordings, not on test.

## Holding or not (514 test crops)

| | Holding hands caught | Free | Touching | Balanced accuracy | Free or touching caught |
|---|---|---|---|---|---|
| Finger curl (before) | 91% | 7% | 0% | 0.33 | 7% |
| **Hand-state classifier** | 87% | 37% | 32% | **0.52** | **47%** |

## Which object is held (514 test crops)

"Object right": the hand holds a recipe object, and the method names it. "None right": the hand holds nothing from
the recipe (free, touching, or something else), and the method says so.

| Method | All | Object right (352) | None right (162) |
|---|---|---|---|
| Smallest box under a gripping palm (before) | 0.32 | 0.08 | 0.83 |
| Finger contact | **0.38** | 0.23 | 0.71 |
| Finger contact + zoomed detection | 0.37 | **0.28** | 0.55 |
| Finger contact + zoomed detection + classifier | 0.36 | 0.26 | 0.58 |

Per object, finger contact with zoom: knife 6% → 39%, tomato 2% → 29%, oil 16% → 72%, platter 50% → 75%.
Pepper, salt and cheese stay near zero.

**The detector sets the ceiling.** In only 53% of the holding crops is the held object detected anywhere near the
hand, even with the zoomed crop. The pepper box is found 5% of the time, the cheese bag 11%, salt 14%. What contact
can do is pick the right one of the boxes that are there.

The trade-off is visible in "none right". Finger contact names an object more readily, so it is also wrong more
often when the hand holds a spoon next to the seasoning jar.

## End to end on the five test videos

Same five held-out recordings, 40 steps and 9 planted mistakes, same detector (YOLOE-11m, prompts only, the better
configuration in REAL_VIDEO.md), with and without contact:

| | Before | With contact |
|---|---|---|
| Steps recognised | 4/40 | **7/40** |
| rinse / dry / slice / place / cheese | 1 / 0 / 1 / 2 / 0 | 2 / 0 / **3** / 1 / 1 |
| salt / pepper / seasoning / oil | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Planted mistakes caught | 1/9 | 2/9 (adds the skipped oil in 12_26) |
| False alarms | 24 | **35** (most of the rise is "picked up too early") |
| Fast loop, per frame (clean CPU) | 27 ms | 42 ms (classifier on each hand) |
| Detection, background thread | 220 ms | 865 ms (two zoomed crops; 220 ms without zoom) |

Share of each step's frames in which its main object counted as held: tomato while rinsing 26% → 44%, towel
while drying 10% → 24%, knife while slicing 5% → 22%. The seasoning steps hardly change (0–12%), because their
containers are rarely detected at all.

So contact helps where the object is detected, mostly the knife and the tomato. It also creates more holds, so
more alerts: false alarms rise by half. Seven of 40 is still far from usable; the remaining causes are below.
Per-recording numbers are in [CONTACT_BENCHMARK.json](CONTACT_BENCHMARK.json) (`end_to_end`).

## What this does not fix

- Objects the detector never finds (the seasoning containers here) cannot be held, whoever decides holding.
- "Over" meant *above in the image*, wrong for a head camera looking straight down. Fixed since, in
  [VIEW_GEOMETRY.md](VIEW_GEOMETRY.md).
- The recipe expects the salt container to move to the platter; cooks use measuring spoons.
- A hand that took the platter keeps it while it stays "holding" (here, a spoon). Releasing a hold when the hand
  moves away was tried on the dev video and made sawing worse (the knife's box lags the hand), so it is not in.

Reproduce: `python tools/bench_contact.py <test crops> <videos> --state models/hand-state.pt`
(writes [CONTACT_BENCHMARK.json](CONTACT_BENCHMARK.json)).
