# An object head for head-camera frames

The real-video test ([REAL_VIDEO.md](REAL_VIDEO.md)) and the stricter "over" test ([VIEW_GEOMETRY.md](VIEW_GEOMETRY.md))
ended in the same place: most steps done at the wrong time come from an object with the wrong name. A measuring
spoon is called "cheese", a jar of spices "oil", the board "sink". The detector names things with text prompts
("shredded cheese bag", "olive oil bottle") and was never shown a kitchen from a head camera. This page trains a
class head on head-camera frames, with names for the things that get mistaken for recipe objects, and measures it
three ways on the same five held-out cooks. A second round
([Second head](#second-head-hard-examples-for-the-knife-plate-and-oil), after result 3) mines and labels the cases
the first head still got wrong: the knife, the plate, and shakers called oil. A held-object validation set then
chose between the two heads ([Choosing on held objects](#choosing-on-held-objects)): the first head stayed. A third
head, trained with a dense pass of held shakers and chosen on that set
([Third head](#third-head-more-held-shakers-chosen-on-held-objects)), found fewer objects in whole frames. A fourth
([Fourth head](#fourth-head-whole-frame-naming-back)) gets those back and is the default now.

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

`models/ego-yoloe-11m.pt` (40 MB). Validation mAP50 0.55 on the 32 validation frames (from 0.28 after one epoch).
Results 1 to 3 are for this head (commit 0b9a4a2). A second head trained with mined hard examples (below) was the
default for one commit (3ac898e), then the first head again. The default now is a third head, chosen on a
held-object validation set (the last sections).

Three ways to use it were compared on validation:

| On the 32 validation frames | Found (right name on a labelled recipe object) | Misnamed recipe object | Decoy given a recipe name |
|---|---|---|---|
| Text prompts (REAL_VIDEO.md's better setting) | 43% | 7.8% | 56% |
| **Ego head, with decoys** | 59% | **2.6%** | **4%** |
| Both (prompts and head rows side by side) | **70%** | 7.0% | 28% |

The point was to stop misnaming, so the head alone was chosen. Keeping both finds more, but brings most of the
misnaming back.

## Result 1: naming objects in test frames (first head)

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

## Result 2: what is in the hand (first head)

The 514 hand crops from the five test videos labelled by eye for [CONTACT.md](CONTACT.md) (352 holding a recipe
object, 162 free, touching, or holding something else), scored with `tools/bench_contact.py`. Only the detector
changes; contact rules and the hand-state classifier are the same:

| Held object named right | Text prompts | **Ego head** |
|---|---|---|
| Fingers' box | 23% | **43%** |
| Fingers' box + zoomed crop (holding decided by finger curl) | 28% | **42%** |
| "Nothing held" right, same setting (n = 162) | 55% | **72%** |
| Something else in the hand (spoon, sponge, tablet) not given a recipe name | 42% | **64%** |
| Palm's box (no contact rules) | 8% | 14% |

Per held object, fingers' box + crop: board 13% → 69%, cheese 8% → 57%, tomato 29% → 51%, seasoning 13% → 37%,
pepper 0% → 23%, salt 14% → 29%, oil 72% → 88%, plate 75% → 75%, towel 21% → 21%, knife 39% → **9%**.

The held-object pass in training was aimed at exactly this, and it shows: more than half the held cheese bags and
boards are now named, and an empty hand, or one holding a spoon or a sponge, reads as "nothing" far more often.
The knife is the exception, as in the frame test: 19 knife boxes in training were not enough, and the text prompt names knives better.

## Result 3: end to end (first head)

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
(knife, plate) and the one that did not get better (oil against shakers) are each in several steps. The next gains
are in those three (the second head, below), and in a policy for steps that were not seen.

## Second head: hard examples for the knife, plate and oil

The first head fixed misnaming but found knives and plates less often than the text prompts, and in the hand still
called a pepper or seasoning shaker held over the plate "oil". The second round mines the cases where that happens
and labels them.

**Mining** (`tools/ego_mine.py`). On the nine training recordings, every 10 s inside the slice, place, cheese, salt,
pepper, garnish and oil steps, both detectors (first head and text prompts) run the way the live path does: on the
frame and on the zoomed crop round each hand. A region is kept when

- a detection in a hand's zoom square is a knife, plate, oil, salt, pepper or seasoning (any detector), or
- only one of the two detectors names a knife, plate or oil somewhere in the frame (they disagree).

Every candidate box inside a region is offered for labelling (at most 12, highest score first), so the region is
labelled whole and training uses that region alone. 229 regions on the training cooks (1,539 boxes, 33 sheets) and
28 on the validation cooks (208 boxes, 5 sheets) were labelled the same way as before (`samples/ego/codes-mine*.txt`).
They added 22 knives, 26 plates, 22 oil bottles, 29 shakers and 176 other bottles and jars ("container"), the
negatives for oil. 35 regions turned out to hold nothing worth a label.

**Training**: the same recipe (cv3 only, 25 epochs, CPU, about 2 hours) on 661 images. Validation is now the
32 frames plus the 28 mined validation regions: mAP50 0.46, against 0.44 for the first head on the same set.

**A calibration fix for oil.** With five times as many other bottles as oil bottles in training, the second head
stopped calling oil bottles oil at the usual threshold (on the validation regions, oil found 62% → 0%). Of the
13 validation oil bottles, 6 became "container", 2 another class, and the rest scored at most 0.13 as oil, or
nothing. Which bottle is the oil is a role, not a look (a vegetable-oil jug in one kitchen is just a bottle in the
next), so a head trained on looks alone shifts its oil score down. A per-class threshold
(`ObjectDetector(class_conf={"oil": 0.10})`) was chosen on validation: the highest value that reaches the best oil
recall there, with no container named oil.

**Choices on validation** (32 frames / 28 mined regions):

| | Found | Misnamed | Decoys named as recipe | Knife | Plate | Oil |
|---|---|---|---|---|---|---|
| First head, frames | 59% | 2.6% | 4% | 33% | 26% | 40% |
| **Second head + oil 0.10**, frames | 64% | 4.3% | **0%** | 61% | 42% | 20% |
| Second head + oil + prompts for knife, frames | 65% | 4.3% | 0% | 72% | 42% | 20% |
| First head, hand regions | 38% | 1.3% | 16% | 22% | 25% | 62% |
| **Second head + oil 0.10**, hand regions | 51% | 1.3% | **5%** | 44% | 50% | 25% |
| Second head + oil + prompts for knife, hand regions | 53% | 3.7% | 16% | 56% | 50% | 25% |

The second head with the oil threshold was chosen here: it finds more and misnames fewer decoys on both (a later
choice on held objects reversed this, in the next section). Keeping the
text prompt for the knife finds more knives but names two of the three spoons in the hand regions "knife", the
error this work set out to remove, so it is reported as a variant only (`run_video.py --prompt-too knife`). Keeping
the plate prompt as well brings back plate-for-bowl and salt misnames on frames.

**Test frames** (88 frames, as in result 1):

| | Prompts | First head | **Second head** |
|---|---|---|---|
| Recipe objects found | 48% | 55% | **58%** |
| Misnamed | 6.4% | **1.5%** | 2.2% |
| Decoys given a recipe name | 31% | 4.3% | **3.4%** |
| Knife / plate found | **75% / 68%** | 25% / 27% | 44% / 49% |
| Oil found (n = 4) | 75% | 75% | 50% |
| Board / towel / tomato found | 26% / 50% / 38% | 70% / 58% / 95% | 52% / 42% / 86% |
| Detections on no labelled box | 324 | 140 | 97 |

Knife and plate nearly double and stay below the text prompts. Board, towel and tomato lose some of what the first
head gained. The variant with the knife prompt behaves on test as on validation: knife 69%, but misnamed 4.1% and
decoys 5.1% (spoons called knife 13%).

**Held objects** (the 514 test hand crops, as in result 2) got **worse**:

| Fingers' box + zoomed crop | Prompts | First head | Second head |
|---|---|---|---|
| Held object named right | 28% | **42%** | 35% |
| "Nothing held" right | 55% | **72%** | 67% |
| Held oil / seasoning / pepper | 72% / 13% / 0% | **88% / 37% / 23%** | 56% / 13% / 9% |
| Held knife (n = 66, the largest group) | **39%** | 9% | 11% |

In the hand, the second head often does not detect the shaker at all: a box named after the held shaker touches
the fingers in 38 of 66 held salt, pepper and seasoning crops with the first head and 23 with the second. Then the
plate under the hand, or nothing, is chosen. (An earlier version of this page blamed the new "container" boxes;
counted, "container" is chosen for only 8 of the 91 held shakers and oil bottles.) And the held knife, the most common held object in these videos, is found in the zoomed hand crop in
10 of 66 crops by the second head, 0 by the first, and 29 by the text prompts. The validation regions predicted the
gain on knives and plates but not this loss: their 8 oil bottles and 5 shakers were too few to show it.

**End to end** (the five test videos, as in result 3, replayed with the same code):

| | Prompts | First head | Second head | Prompts + contact | First head + contact | **Second head + contact** | Second head + contact + knife prompt |
|---|---|---|---|---|---|---|---|
| Steps recognised | 9/40 | 10/40 | 8/40 | 10/40 | **12/40** | 11/40 | **12/40** |
| Steps credited at the wrong time | **5** | 6 | 6 | 11 | 9 | 6 | **5** |
| False alarms | 26 | 29 | **22** | 39 | 37 | 31 | 38 |
| Mistakes caught | 1/9 | 3/9 | 0/9 | 3/9 | 2/9 | 1/9 | 1/9 |

With contact (ShowMe's setting), from the first head to the second, step by step:

- **Oil against shakers: fixed where it showed.** "Oil" credited during the pepper or garnish step went from 4
  recordings to 1, and in 12_41 oil is recognised at its own time for the first time with an ego head. The one left
  (12_2, 347 s, during garnish) is at the same moment for both heads; the text prompts credit oil early in 12_2 too.
- **The shaker error moved.** In 12_16 the salt shaker is now called pepper: "pepper" is credited during the salt
  step, and salt, recognised there by the first head, is not.
- **The towel.** "Dry" in 12_2 is lost (towel found 58% → 42% on the test frames).
- **The knife.** "Slice" is recognised in the same two recordings (12_2, 12_26). Keeping the text prompt for the
  knife adds "slice" in 12_16, which brings back the first head's 12/40 with the fewest wrong-time completions of any
  setting (5), but adds 7 false alarms in that recording.
- **Still wrong:** "place" 6 s and 43 s outside its span (12_16, 12_43) and "cheese" 12 s early (12_26) or credited
  in 12_43, where the cook skipped it. That wrong credit raises an out-of-order alert, so the skipped cheese counts as
  caught, by accident, as with most catches here.

## Choosing on held objects

The mined validation regions held 13 shakers and oil bottles, too few to show the second head's loss in the hand.
So a held-object validation set was cut from the three validation recordings (12_5, 12_17, 12_51) the way
[CONTACT.md](CONTACT.md)'s test crops were (`tools/hand_crops.py`), but denser where the small things are held: a
crop every second inside the cheese, garnish, pepper, salt and oil steps, every 2 s inside dry, slice and place,
every 4 s elsewhere. 555 crops were labelled by eye with the same letters (`samples/contact/val.jsonl`). 488 are
scored: 309 holding a recipe object (87 tomato, 47 cheese, 42 pepper, 32 oil, 27 seasoning, 23 knife, 20 salt,
16 plate, 9 towel, 6 board) and 179 not (103 holding something else, mostly a measuring spoon or a sponge; 42 free;
34 touching).

The rule was written down before any detector was scored on these crops. Pick the setting with the most crops right
(holding or not) in ShowMe's contact setting (fingers' box + zoomed crop + hand-state classifier), among settings
with at most 5% misnamed and 10% decoys given a recipe name on the validation frames. If the current default is
within one point of the best, keep it.

| Held-object validation (fingers' box + zoomed crop + state) | Prompts | **First head** | Second head + oil 0.10 | Second head, oil 0.05 (best threshold) | Second head + knife prompt |
|---|---|---|---|---|---|
| Crops right, holding or not (n = 488) | 32% | **55%** | 53% | 54% | 51% |
| Held object named right (n = 309) | 17% | **44%** | 41% | 41% | 41% |
| "Nothing held" right (n = 179) | 59% | 73% | **75%** | **75%** | 69% |
| Mean over the 10 held objects | 19% | **41%** | 32% | 33% | 34% |
| Held oil / salt / pepper / seasoning (n = 32 / 20 / 42 / 27) | 28 / 0 / 0 / 7% | **63 / 65 / 29 / 37%** | 53 / 35 / 14 / 11% | 56 / 35 / 14 / 11% | 53 / 35 / 14 / 11% |
| Held knife (n = 23) | 22% | 9% | 17% | 17% | **35%** |
| Something else in the hand not given a recipe name (n = 103) | 41% | 63% | **68%** | **68%** | 60% |

**The first head is chosen** and was the default again (until the third head, below; with no per-class thresholds).
The second head is in commit 3ac898e and runs with `--kitchen <file> --class-conf oil=0.1`. The lead is small over all
crops (1.6 points, about 8 of 488) but large per object (41% against 32%), and it comes from the held shakers: salt
65% against 35%, seasoning 37% against 11%, pepper 29% against 14%. This set shows the same pattern as the test
crops (result 2, repeated above), which the mined regions did not. No oil or shaker threshold closes the gap: oil
from 0.05 to 0.20 moves the total by under a point, and lowering salt, pepper and seasoning to 0.05–0.10 does not
help. The knife prompt doubles the held knife (17% → 35%) but calls more spoons a knife ("something else" right
68% → 60%).

What this costs on test, with contact: the first head's 12/40 steps, 9 at the wrong time and 37 false alarms, with
"oil" credited during the shaker steps in 4 recordings. The second head did better on those (6 at the wrong time, oil in
1 recording), but no validation set predicted it. Switching to it now would be choosing on the test set. The mined
regions, the tools and the held-object validation set stay. The next head should be judged on this set (it was:
the third head, next).

## Third head: more held shakers, chosen on held objects

Counted on the cached detections, the second head's loss in the hand is detection, not misnaming. A box named after
the held shaker touches the fingers in 47 of 89 held salt, pepper and seasoning validation crops with the first
head, and in 23 with the second. When the shaker is not found, the plate under the hand, a tomato, or nothing is
chosen. "Container" is chosen for 3 of 121 held shakers and oil bottles (8 of 91 on test).

**Data.** A dense held pass on the nine training cooks (`tools/ego_proposals.py --held`, inside the salt, pepper,
garnish and oil steps every 1.5 s). To keep the labelling to 18 sheets, every other hand region was kept, with at most
six boxes each, small things before plates, boards and sinks (`tools/ego_thin.py`). 191 regions, labelled as before
(`samples/ego/*-held2*`): 33 salt, 30 seasoning, 27 oil, 19 pepper, 67 spoons, 57 tomato and a few others. Held
pepper and seasoning in training go from 35 and 38 boxes to 54 and 68.

**Training and choice.** The same recipe on 852 images (train, held, mine, held2), with a checkpoint kept every
5 epochs; a container restart at epoch 6 was resumed from the last checkpoint (`--resume`). The rule was written before head 3 existed, in the same form as before: most held validation crops
right, under the validation-frame limits, and it replaces the first head only if more than one point ahead.

| Held-object validation (fingers' box + zoomed crop + state) | Crops right | Held object right | "Nothing held" right | Mean over objects |
|---|---|---|---|---|
| First head | 54.9% | 44.3% | 73.2% | 41% |
| Second head + oil 0.10 | 53.3% | 40.5% | 75.4% | 32% |
| Third head, epoch 4 (best validation mAP, 0.475) | 56.1% | 39.8% | **84.4%** | 39% |
| **Third head, epoch 11** | 57.0% | 46.3% | 75.4% | 42% |
| Third head, epoch 16 / 21 / 25 | 54.5 / 56.1 / 56.8% | 44.3 / 45.0 / **47.2%** | 72.1 / 75.4 / 73.2% | 40 / 40 / 42% |
| **Third head, epoch 11 + oil 0.10** | **57.4%** | 46.9% | 75.4% | **43%** |

Epoch 11 is chosen, and its held oil (59%) was below the first head's (63%), so an oil threshold was swept as the rule
said: 0.10 gives 57.4%, with held oil at 66%. On the validation frames it misnames 2.6% and gives a decoy a recipe name
in 4%, the same as the first head, so it passes. It is 2.5 points ahead of the first head and became the default
(until the fourth head, below; commit 529b830, `EGO_CLASS_CONF = {"oil": 0.10}`). The checkpoints differ by up to 2.5 points among
themselves, so taking the best of five on this set flatters the winner; the test numbers below are the honest ones.
On the held validation crops it brings back held salt (70%) and pepper (31%), keeps the second head's tomato and
"something else" gains, but not seasoning (15% against 37%) or the plate (13% against 19%).

**On test** (hand crops scored with the hand-state classifier deciding holding, as in the validation choice and the
live app; result 2 above used finger curl, hence slightly different numbers for the first two columns):

| | Prompts | First head | Second head | **Third head** |
|---|---|---|---|---|
| Frames: recipe objects found | 48% | 55% | **58%** | 48% |
| Frames: misnamed / decoys given a recipe name | 6.4% / 31% | **1.5%** / 4.3% | 2.2% / **3.4%** | 3.0% / 6.8% |
| Frames: knife / plate found | **75% / 68%** | 25% / 27% | 44% / 49% | 19% / 31% |
| Hand crops: crops right (n = 514) | 36% | 51.8% | 44.7% | **52.5%** |
| Hand crops: held object right | 26% | **42%** | 35% | **42%** |
| Hand crops: "nothing held" right | 58% | 72.8% | 66.7% | **75.3%** |
| Held oil / salt / pepper / seasoning | 68 / 7 / 5 / 13% | **88** / 29 / **50 / 40%** | 56 / 29 / 32 / 13% | 84 / 29 / **50** / 33% |
| Held knife / plate | **30%** / **67%** | 6 / **67%** | 8 / **67%** | 17 / 42% |
| Hand crops: mean over held objects | 26% | **47%** | 36% | 43% |

| End to end, with contact (five test videos) | First head | Second head | **Third head** |
|---|---|---|---|
| Steps recognised | **12/40** | 11/40 | 11/40 |
| Steps credited at the wrong time | 9 | **6** | **6** |
| False alarms | 37 | **31** | 40 |
| Mistakes caught | **2/9** | 1/9 | 1/9 |
| Recordings with "oil" credited at the wrong time | 4 | **1** | 2 |

In the hand, test agrees with validation, narrowly: 52.5% of crops right against the first head's 51.8%, the same
42% of held objects, more "nothing held" (75% against 73%) and more held knives (17% against 6%), but fewer
plates (5 of 12 against 8) and the same salt. On whole frames it is worse than both earlier heads: 48% of recipe
objects found against 55% and 58%, tomato 76% against 95% and 86%, board 56% against 70%, knife 19%. The
validation frames showed only a small drop (57% against 59%), inside the limit the rule set.

End to end it lands between the two earlier heads. The wrong-time count drops from 9 to 6 as with the second head:
12_26 has no wrong-time step for the first time with any head (the first head credited cheese, oil and place
there). "Oil" at the wrong time is left in 12_2 (the same moment for every detector) and 12_41. Lost against the
first head: "dry" in 12_2 (as with the second head) and "salt" in 12_16, where "pepper" is credited during the
salt step instead. False alarms rise (40), mostly in 12_16 (16 against 9). The one catch is the skipped cheese in
12_41, reached through an out-of-order alert, by accident as before.

What it means: more held shakers in training brought back salt and pepper in the hand and kept the second head's
"nothing held" gains, which is what the held validation set rewards, and the choice follows its rule. The cost is
on whole frames, which held examples do not cover, and the gain end to end is in wrong-time steps, not in steps
recognised. Seasoning in the hand stays weak (15% on validation, 33% on test), and 109 labelled shakers in a
kitchen-specific role are still few.

## Fourth head: whole-frame naming back

The third head's cost was on whole frames (48% of recipe objects found on test, from 55%). Two things could fix it:
lower thresholds for the classes it had become shy about, or training that looks at whole frames more.

**First try, rejected.** The second head on whole frames and the third on hand crops. The second head's frame boxes
also feed the choice of what the fingers touch, and held validation fell to 55.3%, below the limit set beforehand.

**Validation and rule.** 63 more frames from the three validation cooks were labelled (`samples/ego/*-val2*`), so
there are 95 validation frames instead of 32. The rule was written before the fourth head was trained: most recipe
objects found on those frames, with at most 5% misnamed, 10% decoys given a recipe name, and held-object validation no
more than a point below the third head's 57.4%; the default changes only for a gain of 2 points or more. Thresholds for
tomato, plate, board and knife come from 0.05, 0.07 and 0.10, one class at a time, on the same frames.

**Training.** The third head's data with each of the 256 whole training frames written three times
(`make_ego_set.py --repeat-frames 3`), 15 epochs, a checkpoint every five.

| Validation | Found, oil 0.10 only | Found, own thresholds | Misnamed / decoys | Held crops right | Passes |
|---|---|---|---|---|---|
| Third head, the default until now | 60.9% | | 2.1 / 3.3% | 57.4% | |
| Third head, own thresholds | | 66.0% | 2.9 / 4.3% | 56.6% | yes |
| Fourth head, epoch 1 | | 65.7% | 5.1 / 5.4% | 47.5% | no |
| Fourth head, epoch 6 | 61.2% | 64.9% | 2.9 / 3.3% | 56.1% | no |
| **Fourth head, epoch 11** | 62.0% | **66.2%** | 3.2 / 5.4% | **57.4%** | **yes, chosen** |
| Fourth head, epoch 15 (last) | 61.2% | 67.3% | 2.9 / 7.6% | 54.7% | no |
| Fourth head, best validation mAP | 64.9% | **68.9%** | 2.7 / 6.5% | 51.2% | no |

(Misnamed, decoys and held crops are with the head's own thresholds, except in the first row.)

Epoch 11 is chosen, by one object out of 376 over the third head with new thresholds. So most of the gain on
validation comes from the thresholds, not the training. The later checkpoints find more in frames and lose the hand:
the two goals still pull against each other.

One part of the rule was loosely worded: it allowed the fourth head its own thresholds "if its held oil or frame tomato
needs them". They were used because its held oil is lower (56% against 66%). Read strictly, with oil 0.10 only, it finds
62.0% and the third head with new thresholds would have been chosen. Test does not favour that reading.

**On test**, both, though only validation decided:

| | Third head | Third head, own thresholds | **Fourth head (default)** |
|---|---|---|---|
| Frames: recipe objects found | 48% | 55% | **57%** |
| Frames: misnamed / decoys given a recipe name | 3.0 / **6.8%** | 3.7 / 9.4% | **1.9** / 7.7% |
| Frames: tomato / board / cheese found | 76 / 56 / 45% | 92 / **70** / 45% | **96 / 70 / 64%** |
| Frames: plate / knife found | 31 / 19% | **37** / 19% | **37** / 19% |
| Hand crops: crops right (n = 514) | **52.5%** | 52.1% | 51.0% |
| Hand crops: held object right | 42.0% | **44.6%** | 42.9% |
| Hand crops: "nothing held" right | **75.3%** | 68.5% | 68.5% |
| End to end with contact: steps recognised | 11/40 | 11/40 | 11/40 |
| Steps credited at the wrong time | **6** | 11 | 7 |
| False alarms | 40 | 44 | **37** |
| Mistakes caught | 1/9 | **2/9** | **2/9** |

Whole-frame naming is back above the first head (55%) and close to the second (58%), with fewer wrong names than the
third. The training does add something the thresholds do not: fewer misnamed objects, more cheese, and end to end fewer steps at the wrong time (7 against 11) and
fewer false alarms (37 against 44). The hand
pays a little: an empty hand, or one holding something else, is given a recipe object more often (68.5% right, from
75.3%).

**It does not make the coach follow more steps.** 11 of 40 are recognised, as before; one more mistake is caught and
there are three fewer false alarms, which is within what these five videos can show. Naming objects in the frame was
not what held the steps back.

## Limits

- **Same kitchens.** Train and test share cooks and kitchens; a new kitchen would do worse, most of all for the
  objects that already transfer badly (plate, knife, shakers).
- **Labels follow a third model's boxes.** What YOLOE-11m with broad prompts missed is not labelled, so "found" is
  out of what was proposed, not out of everything in view. The same proposer is not one of the detectors compared.
- **One labeller, by eye**, on small crops. Bottles that could not be told apart are left out (`?`), which removes
  the hardest cases from both training and test.
- **Few examples of the small things**: 54 pepper, 41 cheese, 68 seasoning boxes for training (all four passes).
  Validation mAP50 for spoon and pepper is near zero.
- **Oil is a role, not a look.** Which bottle is the oil changes from kitchen to kitchen. The second head, trained
  with many other bottles as negatives, needed its own oil threshold (0.10), chosen on 13 validation oil bottles; the
  third head too, chosen on 32 held ones.
- **Choosing among checkpoints.** The third head was picked from five checkpoints and six oil thresholds on the
  same held set, and the checkpoints differ by up to 2.5 points among themselves: its 2.5-point lead on validation
  is partly selection. On test hand crops the lead is 0.7 points.
- **The same five test cooks, four times.** Every round is scored on them. None was chosen on them, but what to try
  next came from reading those results.
- **Small validation sets.** The mined validation regions predicted the second head's gain on knives and plates but
  not its loss on held shakers. The held-object validation set has 121 held shakers and oil bottles, but only 23
  knives and 16 plates, from 3 recordings, and crops a second apart are not independent. Its 12_51 crops were also
  in the hand-state classifier's training (holding or not only), which flatters "nothing held" equally for every
  detector.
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

# dataset and training of the first head (cv3 only, CPU)
python tools/make_ego_set.py --train samples/ego/labels-train.jsonl samples/ego/labels-held.jsonl \
    --val samples/ego/labels-val.jsonl --frames /data/ego/frames --out /data/ego/set
python tools/train_kitchen.py /data/ego/set/data.yaml --base models/yoloe-11m-seg.pt --open cv3 --epochs 25 \
    --name ego-cv3 --out /data/ego/ego-v1.pt

# second head: mine hard regions with the first head, label them, train on all three passes
python tools/ego_mine.py /data/cc4d/video --recordings 12_9 12_10 12_12 12_13 12_15 12_19 12_38 12_48 12_119 \
    --every 10 --steps slice place cheese salt pepper garnish oil --frames /data/ego/frames \
    --out samples/ego/proposals-mine.jsonl     # validation: --recordings 12_5 12_17 12_51 --every 15
python tools/ego_sheets.py sheets samples/ego/proposals-mine.jsonl /data/ego/frames /data/ego/sheets-mine
python tools/ego_sheets.py labels samples/ego/proposals-mine.jsonl samples/ego/codes-mine.txt \
    --out samples/ego/labels-mine.jsonl
python tools/make_ego_set.py --train samples/ego/labels-{train,held,mine}.jsonl \
    --val samples/ego/labels-{val,mine-val}.jsonl --frames /data/ego/frames --out /data/ego/set2
python tools/train_kitchen.py /data/ego/set2/data.yaml --base models/yoloe-11m-seg.pt --open cv3 --epochs 25 \
    --name ego-v2 --out /data/ego/ego-v2.pt
python tools/bench_ego.py samples/ego/labels-mine-val.jsonl /data/ego/frames --head <second head> \
    --class-conf oil=0.1 --prompt-too knife                         # the first choice, on frames and regions

# held-object validation set: rebuild the crops, then score each head (the choice)
python tools/hand_crops.py --from samples/contact/val.jsonl /data/cc4d/video /data/contact/val
python tools/bench_contact.py /data/contact/val /data/cc4d/video --kitchen /data/ego/ego-v1.pt \
    --decoys --by-id --state models/hand-state.pt
# (second head: --kitchen /data/ego/ego-v2.pt --class-conf oil=0.1 [--prompt-too knife])

# third head: a dense held pass, thinned, labelled; trained with checkpoints; each checkpoint scored as above
python tools/ego_proposals.py /data/cc4d/video --recordings 12_9 12_10 12_12 12_13 12_15 12_19 12_38 12_48 12_119 \
    --every 1.5 --steps salt pepper garnish oil --held --frames /data/ego/frames --out samples/ego/proposals-held2.jsonl
python tools/ego_thin.py samples/ego/proposals-held2.jsonl
python tools/ego_sheets.py sheets samples/ego/proposals-held2.jsonl /data/ego/frames /data/ego/sheets-held2
python tools/ego_sheets.py labels samples/ego/proposals-held2.jsonl samples/ego/codes-held2.txt --held \
    --out samples/ego/labels-held2.jsonl
python tools/make_ego_set.py --train samples/ego/labels-{train,held,mine,held2}.jsonl \
    --val samples/ego/labels-{val,mine-val}.jsonl --frames /data/ego/frames --out /data/ego/set3
python tools/train_kitchen.py /data/ego/set3/data.yaml --base models/yoloe-11m-seg.pt --open cv3 --epochs 25 \
    --save-period 5 --name ego-v3 --out /data/ego/ego-v3.pt         # after a restart: same command + --resume
# runs/ego-v3/weights/epoch10.pt (after epoch 11) is the chosen one, stripped of its optimizer state. Oil threshold: --conf 0.05 once, then each --class-conf oil=... is read from that cache

# fourth head: whole frames written three times; epoch10.pt (after epoch 11), stripped, is models/ego-yoloe-11m.pt
python tools/make_ego_set.py --train samples/ego/labels-{train,held,mine,held2}.jsonl --repeat-frames 3 \
    --val samples/ego/labels-{val,mine-val}.jsonl --frames /data/ego/frames --out /data/ego/set4
python tools/train_kitchen.py /data/ego/set4/data.yaml --base models/yoloe-11m-seg.pt --open cv3 --epochs 15 \
    --save-period 5 --name ego-v4 --out /data/ego/ego-v4.pt

# result 1: naming on test frames (default: the fourth head and EGO_CLASS_CONF; others: --head <file> --class-conf ...,
# with no values for the first head)
python tools/bench_ego.py samples/ego/labels-test.jsonl /data/ego/frames
# result 2: held objects (crops from CONTACT.md); the first head: --kitchen /data/ego/ego-v1.pt, no --class-conf
python tools/bench_contact.py /data/contact/all_test /data/cc4d/video --kitchen models/ego-yoloe-11m.pt \
    --class-conf board=.1 knife=.05 oil=.1 plate=.05 tomato=.07 --decoys --by-id --state models/hand-state.pt
# result 3: end to end, then replay
python tools/run_video.py 12_41_360p.mp4 --recipe salad --truth samples/cc4d/12_41.json --prompts-only \
    --conf 0.15 --scenes --ego [--contact models/hand-state.pt --zoom 320] --out out/ec_12_41
    # first head: --kitchen /data/ego/ego-v1.pt --class-conf; second: --kitchen /data/ego/ego-v2.pt [--prompt-too knife]
python tools/replay_scenes.py out/ec_12_*.scenes.json.gz
```

The codes, proposals and labels are in `samples/ego/`; the frames and scene files are derived from CaptainCook4D
videos and are not in this repository. All numbers: [EGO_DETECTOR.json](EGO_DETECTOR.json).
