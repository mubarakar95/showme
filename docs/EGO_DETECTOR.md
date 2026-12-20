# An object head for head-camera frames

The real-video test ([REAL_VIDEO.md](REAL_VIDEO.md)) and the stricter "over" test ([VIEW_GEOMETRY.md](VIEW_GEOMETRY.md))
ended in the same place: most steps done at the wrong time come from an object with the wrong name. A measuring
spoon is called "cheese", a jar of spices "oil", the board "sink". The detector names things with text prompts
("shredded cheese bag", "olive oil bottle") and was never shown a kitchen from a head camera. This page trains a
class head on head-camera frames, with names for the things that get mistaken for recipe objects, and measures it
three ways on the same five held-out cooks.

## Data: labelled by eye, from proposals

EPIC-KITCHENS and Ego4D have egocentric object boxes but are not reachable from this build machine (Ego4D also
needs a licence). The labels were therefore made here, on the other CaptainCook4D salad recordings:

| Split | Recordings | Frames | Boxes |
|---|---|---|---|
| train | 12_9, 12_10, 12_12, 12_13, 12_15, 12_19, 12_38, 12_48, 12_119 | 256 whole frames + 176 hand regions | 1,206 + 192 |
| validation (choices made here) | 12_5, 12_17, 12_51 | 32 | 140 |
| test (labelled before any detector was scored on it) | 12_2, 12_16, 12_26, 12_41, 12_43, the REAL_VIDEO test set | 88 | 384 |

1. **Proposals** (`tools/ego_proposals.py`): a third model, YOLOE-11m with 24 broad kitchen prompts at a low
   threshold, boxes each sampled frame and a 320 px crop around each hand (MediaPipe). Boxes from all prompts are
   merged, and the prompt is kept only as a hint.
2. **Contact sheets** (`tools/ego_sheets.py sheets`): 48 numbered crops per sheet, each captioned with the step
   being done at that moment. 4,000 train boxes on 84 sheets, plus a second pass, only boxes on a hand inside
   the dry/salt/pepper/garnish/cheese/oil steps every 4 s (807 boxes, 17 sheets): that is where names go wrong.
3. **One letter per box**: the 11 recipe objects, three things often mistaken for them (`spoon`, measuring spoons
   included; `bowl`; `container`, any other bottle, jar, tub or can), `-` for nothing or a loose box, `?` for
   cannot tell (dropped). The codes are in `samples/ego/codes-*.txt`; `ego_sheets.py labels` turns them into
   `samples/ego/labels-*.jsonl`. When which bottle is the oil could not be told (12_41 has a dozen), the box is `?`.

Only boxes the proposer found can be labelled. Objects it missed are absent from all three splits; on the test set
a detection on no labelled box is not counted either way (it may be a real object or a false alarm).

The splits share kitchens and cooks: CaptainCook4D has 8 participants, and most appear in both train and test. The
test measures new recordings, not new kitchens.

## Model

The class branch (`cv3`) of YOLOE-11m, trained on those labels; backbone, neck and box branch frozen
(`tools/make_ego_set.py`, `tools/train_kitchen.py --base models/yoloe-11m-seg.pt`, 25 epochs, CPU, about 80
minutes). Because the features are the base detector's, `merge_tuned` runs both branches on one backbone pass and
picks rows from either. The head's classes are the salad recipe's role ids, so it names roles directly
(`by_id`), and the three extra classes are kept as **decoys**: no role binds to them, they only compete. A spoon
scored as "spoon" is no longer the best match for "cheese".

`models/ego-yoloe-11m.pt` (40 MB). Validation mAP50 0.55 (from 0.28 after one epoch).

Three ways to use it were compared on validation:

| On the 32 validation frames | Found (right name on a labelled recipe object) | Misnamed recipe object | Decoy given a recipe name |
|---|---|---|---|
| Text prompts (REAL_VIDEO.md's better setting) | 43% | 7.8% | 56% |
| **Ego head, with decoys** | 59% | **2.6%** | **4%** |
| Both (prompts and head rows side by side) | **70%** | 7.0% | 28% |

The point was to stop misnaming, so the head alone was chosen. Keeping both finds more, but brings most of the
misnaming back.

## Result 1: naming objects in test frames

88 frames from the five test videos, 384 labelled boxes (`tools/bench_ego.py`, threshold 0.15 for all):

| | Text prompts | **Ego head** | Both |
|---|---|---|---|
| Recipe objects found (n = 267) | 48% | 55% | 67% |
| Recipe objects misnamed | 6.4% | **1.5%** | 6.0% |
| Spoons, bowls, containers given a recipe name (n = 117) | 31% | **4.3%** | 17% |
| Detections on no labelled box | 324 | 140 | 339 |

Per object (found / misnamed):

| | n | Text prompts | Ego head |
|---|---|---|---|
| tomato | 74 | 0.38 / 0.00 | **0.95** / 0.00 |
| plate | 75 | **0.68** / 0.09 | 0.27 / 0.00 |
| board | 27 | 0.26 / 0.33 | **0.70 / 0.07** |
| sink | 27 | 0.56 / 0.00 | 0.48 / 0.00 |
| knife | 16 | **0.75** / 0.00 | 0.25 / 0.00 |
| towel | 12 | 0.50 / 0.08 | 0.58 / 0.08 |
| cheese | 11 | 0.00 / 0.00 | **0.64** / 0.00 |
| salt | 8 | 0.38 / 0.00 | 0.12 / 0.00 |
| seasoning | 7 | 0.43 / 0.00 | 0.14 / 0.14 |
| pepper | 6 | 0.00 / 0.00 | 0.17 / 0.00 |
| oil | 4 | 0.75 / 0.00 | 0.75 / 0.00 |
| spoon (decoy) | 23 | – / **0.52** | – / 0.09 |
| container (decoy) | 83 | – / 0.24 | – / 0.04 |
| bowl (decoy) | 11 | – / 0.36 | – / 0.00 |

Half the spoons were a recipe object to the text prompts (mostly "cheese"); with the head, one in eleven. Tomatoes,
the board and the cheese bag are found far more often. The cost is the plate, the knife and the shakers: the
platters, knives and salt containers of the test kitchens differ from the nine training kitchens', and 1,400 boxes
do not cover them. The text prompts, trained on the web, generalise better there.

## Result 2: what is in the hand

The 514 hand crops from the five test videos labelled by eye for [CONTACT.md](CONTACT.md) (352 holding a recipe
object, 162 free, touching, or holding something else), scored with `tools/bench_contact.py`. Only the detector
changes; contact rules and the hand-state classifier are the same:

| Held object named right | Text prompts | **Ego head** |
|---|---|---|
| Fingers' box | 23% | **43%** |
| Fingers' box + zoomed crop (ShowMe's contact setting) | 28% | **42%** |
| "Nothing held" right, same setting (n = 162) | 55% | **72%** |
| Something else in the hand (spoon, sponge, tablet) not given a recipe name | 42% | **64%** |
| Palm's box (no contact rules) | 8% | 14% |

Per held object, fingers' box + crop: board 13% → 69%, cheese 8% → 57%, tomato 29% → 51%, seasoning 13% → 37%,
pepper 0% → 23%, salt 14% → 29%, oil 72% → 88%, plate 75% → 75%, towel 21% → 21%, knife 39% → **9%**.

The held-object pass in training was aimed at exactly this, and it shows: more than half the held cheese bags and
boards are now named, and an empty hand, or one holding a spoon or a sponge, reads as "nothing" far more often.
The knife is the exception, as in the frame test: 19 knife boxes in training were not enough, and the text prompt names knives better.

## Result 3: end to end

The five test videos through the live pipeline (`run_video.py --ego`, scenes recorded once, then replayed through
the step tracker with `tools/replay_scenes.py`), next to the two settings of [VIEW_GEOMETRY.md](VIEW_GEOMETRY.md)
replayed with the same code. 40 labelled steps, 9 planted mistakes:

| | Text prompts | **Ego head** | Prompts + contact | **Ego head + contact** |
|---|---|---|---|---|
| Steps recognised | 9/40 | 10/40 | 10/40 | **12/40** |
| Steps credited at the wrong time | 5 | 6 | 11 | 9 |
| False alarms | 26 | 29 | 39 | 37 |
| Mistakes caught | 1/9 | 3/9 | 3/9 | 2/9 |
| of which at the right moment | 0 | 1 | 1 | 0 |

Frames and hands improved a lot; whole runs improved a little. With contact, the ego head recognises two more
steps with two fewer wrong-time completions and two fewer false alarms; without contact it trades steps about
evenly. What moved, step by step:

- **Gained where the frame test improved.** Without contact, "dry" (the towel) in 12_2, 12_26 and 12_41 (lost in
  12_43). Garnish and salt recognised for the first time in any setting: garnish in 12_41 without contact, garnish
  and salt in 12_16 with it.
- **Lost where it got worse.** "Slice" in 12_2 and "place" in 12_16 without contact: the knife and plate, the two
  objects the head names less often than the prompts. With contact the zoomed hand crop finds the knife again:
  "slice" in 12_2 and 12_26 (prompts + contact also had 12_16).
- **Oil is still misnamed.** All four wrong-time completions of "oil" with contact (12_2, 12_16, 12_26, 12_41)
  happen during the pepper or garnish step: the shaker held over the plate is called oil. The decoy class
  "container" was meant to catch this and does not, in the zoomed hand crop. The other wrong-time completions are
  "place" 2 to 18 s outside its labelled span (3) and "cheese", once during the salt step and once 3 s early.
- **Catches are mostly accidental.** Four of the five mistakes caught with the ego head come from a step credited at
  the wrong time that happens to be the one the cook did out of order. Only "garnish out of order" in 12_41
  (ego head, no contact) is raised at the moment it happened.

So the head fixes the error it was built for, on frames and in the hand, and end to end it recognises the most
steps so far (12/40), though with contact's cost in false alarms (37, against 26 for prompts alone). But a step
needs every one of its objects named right, in the hand, for its whole duration, and the two objects that got worse
(knife, plate) and the one that did not get better (oil against shakers) are each in several steps. The next gains are in those three, and in a policy for steps that were not seen.

## Limits

- **Same kitchens.** Train and test share cooks and kitchens; a new kitchen would do worse, most of all for the
  objects that already transfer badly (plate, knife, shakers).
- **Labels follow a third model's boxes.** What YOLOE-11m with broad prompts missed is not labelled, so "found" is
  out of what was proposed, not out of everything in view. The same proposer is not one of the detectors compared.
- **One labeller, by eye**, on small crops. Bottles that could not be told apart are left out (`?`), which removes
  the hardest cases from both training and test.
- **Few examples of the small things**: 27 pepper, 32 cheese, 32 seasoning boxes for training (both passes). Validation mAP50 for
  spoon and pepper is near zero.
- **The head is fixed to this recipe's objects.** A new recipe still needs the text prompts (or both, `union`).

## Reproduce

```bash
# proposals and contact sheets (frames are saved under /data/ego/frames, not in this repository)
python tools/ego_proposals.py /data/cc4d/video --recordings 12_9 12_10 12_12 12_13 12_15 12_19 12_38 12_48 12_119 \
    --every 15 --frames /data/ego/frames --out samples/ego/proposals-train.jsonl   # val: --every 30, test: --every 20
python tools/ego_proposals.py /data/cc4d/video --recordings 12_9 12_10 12_12 12_13 12_15 12_19 12_38 12_48 12_119 \
    --every 4 --steps dry salt pepper garnish cheese oil --held --frames /data/ego/frames \
    --out samples/ego/proposals-held.jsonl
python tools/ego_sheets.py sheets samples/ego/proposals-train.jsonl /data/ego/frames /data/ego/sheets-train
python tools/ego_sheets.py labels samples/ego/proposals-train.jsonl samples/ego/codes-train.txt \
    --out samples/ego/labels-train.jsonl          # --held for the held pass; same for val and test

# dataset and training (cv3 only, CPU)
python tools/make_ego_set.py --train samples/ego/labels-train.jsonl samples/ego/labels-held.jsonl \
    --val samples/ego/labels-val.jsonl --frames /data/ego/frames --out /data/ego/set
python tools/train_kitchen.py /data/ego/set/data.yaml --base models/yoloe-11m-seg.pt --open cv3 --epochs 25 \
    --name ego-cv3 --out models/ego-yoloe-11m.pt

# result 1: naming on test frames
python tools/bench_ego.py samples/ego/labels-test.jsonl /data/ego/frames
# result 2: held objects (crops from CONTACT.md)
python tools/bench_contact.py /data/contact/all_test /data/cc4d/video --kitchen models/ego-yoloe-11m.pt \
    --decoys --by-id --state models/hand-state.pt
# result 3: end to end, then replay
python tools/run_video.py 12_41_360p.mp4 --recipe salad --truth samples/cc4d/12_41.json --prompts-only \
    --conf 0.15 --scenes --ego [--contact models/hand-state.pt --zoom 320] --out out/ec_12_41
python tools/replay_scenes.py out/ec_12_*.scenes.json.gz
```

The codes, proposals and labels are in `samples/ego/`; the frames and scene files are derived from CaptainCook4D
videos and are not in this repository. All numbers: [EGO_DETECTOR.json](EGO_DETECTOR.json).
