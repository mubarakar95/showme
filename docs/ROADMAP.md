# Roadmap

The goal is a portfolio piece that proves applied ML depth: our own models,
measured against baselines, in a real-time product, plus a user study.

## Phase 1: homework track ✅ (this commit)
- Two-speed engine: per-frame page tracking plus a reasoning loop triggered by new ink
- Symbolic step checker, hint levels, ghost-ink rendering pinned in perspective
- Synthetic scene generator, fake-camera demo, 46 tests

## Phase 2: real-world homework
- [ ] Run with live Gemini on real phone footage; collect 50+ real pages (with consent)
- [ ] Recognition benchmark: line-level exact match and character error rate on real and synthetic pages
- [ ] **Our own recogniser, distilled from Gemini.** Train on MathWriting (Google, 230k handwritten
      expressions) plus synthetic pages, using Gemini labels on unlabelled real pages. Report the
      accuracy, latency and cost of the teacher versus the student.
- [ ] Optical-flow corner tracking between detections, plus motion prediction to remove lag
- [ ] Hand occlusion: mask the writing hand, so reads wait for it and ink detection ignores it
- [ ] More maths: fractions, simultaneous equations, inequalities, chained equalities

## Phase 3: physical tasks (cooking, repair)
- [ ] Object-anchored instructions: SAM 2 masks and tracking; space `object:<id>`
- [ ] Hand pose (MediaPipe) and **ghost hands** showing grip and motion
- [ ] Task graphs from recipes and iFixit guides (open API); step tracking
- [ ] Mistake detection fine-tuned on EgoPER, CaptainCook4D, HoloAssist, Assembly101
- [ ] Next-active-object and action anticipation (Ego4D short-term anticipation benchmark)
- [ ] Goal-state preview: an image edit of the current frame showing "after this step"

## Phase 4: evidence
- [ ] User study (10–15 people): voice-only guidance vs ShowMe, measuring time and errors per task
- [ ] Release the visual-instruction benchmark and models on Hugging Face
- [ ] Paper-style write-up, a 2-minute demo video, a live link

## Infra notes
- Hugging Face is not reachable from the current build container. It's needed in Phase 2 and 3 for model weights.
- Free Colab/Kaggle GPUs are enough for the recogniser and LoRA fine-tunes.
