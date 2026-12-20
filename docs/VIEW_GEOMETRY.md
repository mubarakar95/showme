# "Over" seen from above

The real-video test ([REAL_VIDEO.md](REAL_VIDEO.md), failure 3) found that ShowMe's spatial facts assumed a phone
propped up in front of the worktop. "Held over the platter" meant *above the platter in the image*. A head camera
looks straight down, so a bottle held over the platter is *in front of* it. Its box covers part of the platter's,
and it is not above it in the image. This page covers the change and measures it on the same five held-out videos.

## What changed (`server/showme/cooking/observe.py`)

`is_over(a, b)`, used by recipe conditions like `{"over": ["oil", "plate"]}`, now accepts either view:

- **Camera in front** (unchanged): a is held, its centre is within b's width and above b's centre, and its bottom
  is no lower than 60% of the way down b.
- **Camera looking down** (new): a is held, the two boxes overlap by at least 30% of the smaller box's area, and a
  palm is within one hand size of a's box (the thing is in a hand now; see "Stricter" below).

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

## Results of the first version (held-out: 5 cooks, 40 steps, 9 planted mistakes)

Overlap alone, before the hand test described further down (commit c988acb).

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

## Stricter: the held thing must be in a hand

Overlap alone marked steps done at the wrong time. The stricter test was designed on **dev recordings only**: the
nine other CaptainCook4D salad recordings with full step labels (12_10, 12_12, 12_13, 12_15, 12_19, 12_38, 12_48,
12_119, 12_9; no planted mistakes), recorded with contact. Labels: `samples/cc4d/`. The hand-state classifier saw
crops from 12_38 and 12_48 in training, so contact is slightly flattered on those two. The five test videos were
scored once, at the end.

**What the wrong runs are.** `tools/over_episodes.py` lists every run where "over" holds only by overlap, inside or
outside its labelled step: 52 runs on dev, 13 inside the step. Looking at frames of the wrong ones:

- *A remembered hold on a stale box.* The hand keeps "holding" an object whose box no longer moves with it, so the
  cheese or oil box sits on the platter while both hands are elsewhere.
- *A misnamed object in a real gesture.* In 12_10 the cook seasons with a measuring spoon over the platter, and the
  spoon is named "cheese". In 12_13 seasoning bottles over the platter are named "oil", seven times.
- *A wrong role.* In 12_48 the white cutting board is bound to "sink", so slices carried over it read as rinsing.

Only the first is a geometry problem. Seen from above, a thing held is in the hand, so the overlap branch now also
needs a palm within one hand size of the held object's box, in that frame. The limit was first set at half a hand
size; on dev a real pour (12_119) had the palm 0.7 hand sizes off the bottle's box, because the hand grips the
bottle from outside it, so it was widened to one hand size. Between 0 and 1 hand size the dev results are the same.

**Cues that do not help.** The obvious stricter tests are tilt (pouring), motion over the target, and a longer
hold. On the 52 dev runs none separates right from wrong (medians, in step vs outside):

| Cue | In the step (13 runs) | Outside (39 runs) |
|---|---|---|
| Palm to object, hand sizes | 0.17 (0–0.77) | 0.29 (IQR 0–0.58) |
| Object speed, hand sizes/s | 1.1 (0.3–6.8) | 1.5 (IQR 0.8–3.0) |
| Hand roll range (tilt) | 0.32 (0.05–0.69) | 0.53 (IQR 0.30–0.85) |
| Box shape change (log aspect) | 0.02 (0–1.12) | 0.00 (IQR 0–0.17) |
| Duration, s | 1.1 (0.5–2.2) | 1.4 (IQR 0.8–2.0) |

Wrong runs tilt and move as much as right ones, and they last longer. They are mostly real gestures over the platter
with the wrong name on the object. A threshold on any of these would remove right runs as fast as wrong ones.

Also tried and dropped: accept overlap-only evidence only for a step whose prerequisites are done. On dev it saved
one wrong-time completion (22 → 21) and added a false alarm. It would also stop ShowMe flagging an "over" step done
out of order when seen from above.

**Results.** Front only = before this page; overlap = the first version above; + in hand = now.

| | Front only | Overlap | Overlap + in hand |
|---|---|---|---|
| **Dev, with contact** (9 videos, 81 steps): steps / wrong-time / false alarms | 14 / 20 / 114 | 16 / 24 / 115 | 16 / **22** / **112** |
| Dev, larger detector (7 videos with 12_17, 63 steps) | 9 / 8 / 79 | 10 / 10 / 84 | 10 / 10 / 84 |
| **Test, larger detector** (5 videos, 40 steps) | 4 / 4 / 24 | 10 / 6 / 31 | 9 / **5** / **26** |
| **Test, with contact** | 7 / 7 / 35 | 10 / 11 / 39 | 10 / 11 / 39 |

Planted mistakes caught on test are unchanged: 1/9 with the larger detector, and with contact 2/9 for the right
reason (the scorer's third is the early "cheese" described above).

The in-hand test removes the stale-hold cases: two wrong-time completions on dev, one on test. It costs one real
step on test (rinse in 12_26), where the hand moves fast (11 hand sizes per second) and the tomato's box lags it
for a few frames of a 1-second run. With contact it changes nothing on test: the four wrong cheese and rinse runs
there all have the object in a hand. So the stricter geometry is now about as strict as geometry can be. The
remaining wrong-time completions are about *which* object is in the hand, and fixing them needs a better detector,
not a better "over".

## What is left

The fix works where it can: the fact now holds in a quarter to two thirds of the frames where it can be judged. But
it can be judged in only 6–21% of these steps' frames, because the held bottle, towel or cheese is rarely detected, or
not counted as held. And when it is judged wrongly, the object in the hand usually has the wrong name. Next:

- A detector adapted to egocentric frames (REAL_VIDEO.md, fix 2): names right for what is in the hand, and held
  objects found at all. Perception is the bottleneck. *Done:* [EGO_DETECTOR.md](EGO_DETECTOR.md), 12/40 steps with contact.
- A policy for missing evidence, so that a step not seen does not raise alarms for every later one (fix 4).

## Reproduce

```bash
python tools/run_video.py 12_41_360p.mp4 --recipe salad --truth samples/cc4d/12_41.json \
    --prompts-only --weights yoloe-11m-seg.pt --conf 0.15 --scenes --out out/m_12_41   # once per video, slow
python tools/replay_scenes.py out/m_12_*.scenes.json.gz          # steps, mistakes, false alarms: seconds
python tools/fact_rates.py out/m_12_*.scenes.json.gz             # per-step fact rates (table above)
python tools/over_episodes.py out/c_12_*.scenes.json.gz          # overlap-only runs and candidate cues
```

Per-recording results: [VIEW_GEOMETRY.json](VIEW_GEOMETRY.json). The scene files are derived from CaptainCook4D
videos and are not in this repository.
