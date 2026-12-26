# Roadmap

The goal is a portfolio piece that proves applied ML depth: our own models,
measured against baselines, in a real-time product, plus a user study.

The project began with a checker for handwritten maths (its own reader, exact algebra). That part has moved out of ShowMe; it is in the
history of this repository up to 25 December 2026.

## Phase 1: physical tasks: cooking ✅ (first slice), then repair
- [x] Recipes as step graphs (parallel steps, timers) with conditions written as spatial and motion facts
- [x] Step tracker with mistake detection: out of order, skipped, picked up too early, missing, left too long
- [x] Open-vocabulary detection (YOLOE, prompts embedded once per recipe) + optical-flow tracking between detections
- [x] Hand landmarks (MediaPipe, ~20 ms CPU) → palm, size, grip; sticky holds; stir vs saw from the palm path
- [x] Object-anchored instructions (`{obj, u, v}` anchors) and **ghost hands** (carry, pour, transfer, saw, stir), timers
- [x] Simulated cook + benchmark (`docs/COOKING_BENCHMARK.md`); real-photo perception benchmark (`docs/KITCHEN_VISION.md`)
- [x] **Kitchen-tuned detector**: class branch retrained on 3.3k Open Images train photos (CPU, backbone frozen):
      right name 33% → 41%, AP50 0.33 → 0.46; merged with the prompt branch so recipes stay open-vocabulary
- [x] Role binding: names voted per track, re-identification after fast moves, exclusive roles, "found_on" context;
      one object per hand. Live path on rendered video: steps 73–89% → 100%, false alarms → 0, mistakes 20/27 → 27/27
- [ ] Per-class thresholds for tuned classes; role evidence from completed steps (what was poured from is the jug)
- [x] Real footage scored: CaptainCook4D salad, 5 held-out head-camera cooks: steps 1/40 → 4/40, mistakes 1/9
      (`docs/REAL_VIDEO.md`). Perception is the bottleneck
- [x] Hand-object contact from the image (`docs/CONTACT.md`): hand-state classifier trained on 1.1k crops labelled
      by eye, finger contact, zoomed detection. Right held object 8% → 28% on 514 test crops; real video 4/40 → 7/40
      steps, but false alarms 24 → 35
- [ ] Contact: release a hold when the object stops moving with the hand; more free/touching examples; a
      held-object box from the crop itself, for objects the detector misses
- [x] Egocentric class head (`docs/EGO_DETECTOR.md`): trained on CaptainCook4D frames labelled by eye from a third
      model's proposals, decoy classes (spoon, bowl, container). Misnamed 6.4% → 1.5%, decoys named 31% → 4%,
      held object 28% → 42%; real video with contact 10/40 → 12/40 steps, false alarms 39 → 37
- [x] Ego head, second round: 229 mined hand and disagreement regions, a per-class oil threshold. Knife / plate in
      test frames 25% / 27% → 44% / 49%; "oil" during the shaker steps 4 recordings → 1; held objects 42% → 35%;
      with contact 11/40 steps, wrong-time 9 → 6, false alarms 37 → 31
- [x] Held-object validation set (555 crops, `samples/contact/val.jsonl`), rule fixed before scoring: the first head
      is chosen again (55% vs 53% of crops right, 41% vs 32% per object; held shakers decide it)
- [x] Ego head, third round: 191 held regions from the shaker and oil steps (109 shakers and oil bottles), chosen on
      the held-object validation set (57.4% vs 54.9%). Test hand crops 51.8% → 52.5%; with contact 11/40 steps,
      wrong-time 9 → 6, false alarms 37 → 40; whole-frame recipe objects 55% → 48%
- [x] Ego head, fourth round: whole-frame naming back. 95 validation frames, whole training frames repeated, per-class
      thresholds. Recipe objects in test frames 48% → 57% (tomato 76% → 96%, board 56% → 70%); hand crops 52.5% →
      51.0%; with contact still 11/40 steps, wrong-time 6 → 7, false alarms 40 → 37
- [ ] Ego head: more held knives and seasoning, "nothing held" back; new kitchens in the test set; picked by camera type in the app
- [x] "Over" seen from above (`docs/VIEW_GEOMETRY.md`): overlap counts as over while a hand is at the object;
      scenes recorded once and replayed through the step tracker in seconds. Real video 4/40 → 9/40 steps
      (7/40 → 10/40 with contact); false alarms 24 → 26 (35 → 39)
- [x] Stricter "over", designed on 9 dev recordings: in-hand test kept; tilt, motion and duration measured and
      rejected (they do not separate right from wrong runs). Remaining wrong-time steps are misnamed objects
- [ ] Transfers from a head camera (what moves with the hand, not where the palm is); unseen prerequisites marked
      "not seen" instead of raising order alarms for every later step
- [ ] Fixed-phone footage of a real kitchen (filming guide `samples/real-cooking/README.md`)
- [ ] Recipe import: free-text recipe → step graph with a language model, checked against the schema
- [ ] Repair: task graphs from iFixit guides (open API)
- [ ] Mistake detection fine-tuned on EgoPER, CaptainCook4D, HoloAssist, Assembly101
- [ ] Goal-state preview: an image edit of the current frame showing "after this step"

## Phase 2: evidence
- [ ] User study (10–15 people): voice-only guidance vs ShowMe, measuring time and errors per task
- [ ] Release the visual-instruction benchmark and models on Hugging Face
- [x] A website that needs no server (`tools/build_site.py`)
- [x] Put it online: [showme-writer.mubarakar95.workers.dev](https://showme-writer.mubarakar95.workers.dev/) (`writer/`), with the phone app to try in the browser
- [x] Any question on the website: the planner runs in the browser, and a small worker on a free plan (`writer/`) asks the
  language model
- [x] Put the writer online and set its address
- [x] The same in the phone app, where what was written is kept and plays again without the internet
- [x] Better drawings for written tutorials: 368 ready-made things with named parts, a kit of shapes for anything else, and movements that are worked out exactly
- [x] 32 of the model's own answers, checked step by step, play at once; all 134 kept answers are a regression test (`evals/`, `tools/bench_writer.py`)
- [x] Automatic checks on every push, a container for the server, an Android build, a daily look at the live site, a status page
- [x] The app on the website can be put on a home screen and plays without the internet
- [ ] Paper folded into something hollow (a boat, a box), which is still left to words
- [x] A phone app in React Native (`mobile/`), without a server
- [ ] Try it on real phones, then a store build
- [x] A case study (`docs/CASE_STUDY.md`) and a demo film (`docs/demo.mp4`, `tools/film/`)

## Infra notes
- Hugging Face is not reachable from the current build container. It's needed for model weights.
- Free Colab/Kaggle GPUs are enough for LoRA fine-tunes.
