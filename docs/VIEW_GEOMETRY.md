# "Over" seen from above

The real-video test ([REAL_VIDEO.md](REAL_VIDEO.md), failure 3) found that ShowMe's spatial facts assumed a phone
propped up in front of the worktop. "Held over the platter" meant *above the platter in the image*. A head camera
looks straight down, so a bottle held over the platter is *in front of* it. Its box covers part of the platter's,
and it is not above it in the image. This page covers the change and measures it on the same five held-out videos.

## What changed (`server/showme/cooking/observe.py`)

`is_over(a, b)`, used by recipe conditions like `{"over": ["oil", "plate"]}`, now accepts either view:

- **Camera in front** (unchanged): a is held, its centre is within b's width and above b's centre, and its bottom
  is no lower than 60% of the way down b.
- **Camera looking down** (new): a is held and the two boxes overlap by at least 30% of the smaller box's area.

`is_on` (resting on), the bottom-centre test the role binder also uses, is unchanged.

The 30% threshold was set before looking at any result: about a third of a bottle's box over the platter. It was
not tuned. On the dev video (12_17) the change makes no difference, so the dev video could not have tuned it.

**A second change was tried and dropped.** Transfers (`{"transfer": ["board", "plate"]}`) need the hand to dwell
"over" the target, which also meant a palm near the target's top edge. Letting the palm be anywhere on the target's
box made no difference on the dev video. On the five test videos it added no steps with the larger detector (one
with contact) and lost a caught mistake in both. In 12_41 it credited "place the slices" at 116 s, as the hand passed
over the platter, so pepper no longer looked out of order. Seen from above, a hand crosses the platter all the time.
Recognising a transfer from a head camera needs more than where the palm is (what moves with the hand), so the old
test stays.

## How it was measured: replaying recorded scenes

Perception (detection, hands, tracking, roles, holds) takes 10–35 minutes per video on a 4-core CPU. The step
tracker takes seconds. So `tools/run_video.py --scenes` saves every scene as perception produced it
(`<out>.scenes.json.gz`: object boxes, roles and holds, hands; no pixels), and `tools/replay_scenes.py` re-runs
the step tracker on them. A change to the facts is then scored on all five videos in seconds, and before and
after see exactly the same perception.

The replay is checked against the live run. On every recording saved at full precision, the replayed events
match the live run's events exactly (kind, step, time). Rounding to 0.1 px was not enough. In 12_41 the rounded
scenes missed one transfer that the live run saw, and with it a caught mistake; saved unrounded, they reproduce it.
Replayed with the previous geometry, the recordings reproduce the published numbers: 4/40 steps, 1/9 mistakes and 24
false alarms for the larger detector, and 7/40, 2/9 and 35 with contact.

## Results (held-out: 5 cooks, 40 steps, 9 planted mistakes)

Detector: YOLOE-11m with text prompts, the better setting in REAL_VIDEO.md. "With contact" adds the hand-state
classifier, finger contact and zoomed detection ([CONTACT.md](CONTACT.md)).

| | Larger detector: before → after | With contact: before → after |
|---|---|---|
| Steps recognised | 4/40 → **10/40** | 7/40 → **10/40** |
| rinse / dry / cheese / oil (the "over" steps) | 1 / 0 / 0 / 0 → **3 / 1 / 2 / 1** | 2 / 0 / 1 / 0 → 2 / **3** / 1 / 0 |
| slice / place | 1 / 2 → 1 / 2 | 3 / 1 → 3 / 1 |
| salt / pepper / seasoning (transfers) | 0 / 0 / 0 → 0 / 0 / 0 | 0 / 0 / 0 → 0 / 0 / 0 |
| Planted mistakes caught | 1/9 → 1/9 | 2/9 → 3/9, but the extra one by accident (below) |
| False alarms | 24 → **31** | 35 → **39** |
| Steps marked done at the wrong time | 4 → 6 | 7 → **11** |

**Share of each "over" step's frames in which the fact holds** (larger detector, all five videos). *Judgeable* means the held object and the target are both in view and the object
counts as held. Geometry cannot do better than that. With contact the pattern is the same (rinse 15% → 19%, dry
0% → 13%, cheese 1% → 7%, oil 1% → 3%), but the fact also fires outside its step more often, up to 1% of frames.

| Step | Fact | Judgeable | Before | After | Fires outside the step |
|---|---|---|---|---|---|
| rinse | tomato over sink | 21% | 5% | **13%** | 0.0% → 0.0% |
| dry | towel over tomato | 11% | 0% | **3%** | 0.0% → 0.1% |
| cheese | cheese over platter | 17% | 0% | **10%** | 0.0% → 0.0% |
| oil | oil over platter | 6% | 0% | **3%** | 0.0% → 0.1% |

Before, the fact held in a quarter of the judgeable rinse frames and in none of the others. After, it holds in
27–62% of the judgeable frames of each "over" step (dry lowest: a towel wrapped round a tomato often hides it), and it
almost never fires outside its step.

**Why false alarms rise.** Most new alarms are "I can't see the towel / salt" (missing: 12 → 18; with contact
14 → 22, while "picked up too early" falls 15 → 11). Once rinse or cheese is recognised, the tracker moves to the next
step and waits for an object the detector never finds. Later steps then look out of order. These are cascades of
failure 5 in REAL_VIDEO.md (a missed step floods the cook with alarms).

**The cost: overlap is permissive.** Seen from above, anything held near the big platter overlaps it. With the larger
detector, two steps of 12_2 were marked done at the wrong time: "dry" at 213 s (during the cheese step) and "oil" at
358 s (15 s early). With contact, which marks more things as held, there are four: "cheese" in three videos, long
before the cook added it, and "rinse" in 12_41. One of them is the extra caught mistake: "cheese" done at 27 s in
12_41 counts as "cheese out of order", but the cook added the cheese at 256 s. So with contact the real count stays
2/9.

## What is left

The fix works where it can: the fact now holds in a quarter to two thirds of the frames where it can be judged. But
it can be judged in only 6–21% of these steps' frames, because the held bottle, towel or cheese is rarely detected, or
not counted as held. And overlap alone also accepts an object held near the target at the wrong time. Next:

- Ask for more than overlap when the camera looks down: the object tilted (pouring) or moving over the target, rather
  than only held next to it.
- A detector adapted to egocentric frames (REAL_VIDEO.md, fix 2): perception is still the bottleneck.
- A policy for missing evidence, so that a step not seen does not raise alarms for every later one (fix 4).

## Reproduce

```bash
python tools/run_video.py 12_41_360p.mp4 --recipe salad --truth samples/cc4d/12_41.json \
    --prompts-only --weights yoloe-11m-seg.pt --conf 0.15 --scenes --out out/m_12_41   # once per video, slow
python tools/replay_scenes.py out/m_12_*.scenes.json.gz          # steps, mistakes, false alarms: seconds
python tools/fact_rates.py out/m_12_*.scenes.json.gz             # per-step fact rates (table above)
```

Per-recording results: [VIEW_GEOMETRY.json](VIEW_GEOMETRY.json). The scene files are derived from CaptainCook4D
videos and are not in this repository.
