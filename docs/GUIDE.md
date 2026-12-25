# ShowMe: the guide

Everything there is to run, and how each part works. For what the project is and how well it does, start with the
[README](../README.md); for the story and the decisions, the [case study](CASE_STUDY.md).

- [The homework checker](#run-it) · [Cooking](#cooking) · [Ask how: the 3D tutorials](#ask-how-chat-tutorials) · [Any request](#any-request)
- [The website, without a server](#the-website-no-server) · [The phone app](#the-phone-app) · [The demo film](#the-demo-film)
- [Training the reader](#train-and-benchmark-the-reader) · [What is verified](#status)

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

# Reads handwriting with the bundled local model (models/ocr.onnx).
export GEMINI_API_KEY=...            # optional: fallback for lines the local model is unsure about
# export SHOWME_RECOGNIZER=gemini    # optional: Gemini only
# export SHOWME_GEMINI_MODEL=...     # optional; defaults to the gemini-flash-latest alias
cd server && uvicorn showme.app:app --port 8000
```

Open http://localhost:8000 and write an equation on the screen, open a photo of your working, or allow the camera and hold
a page under it.
On a phone the camera needs HTTPS: run uvicorn with `--ssl-keyfile/--ssl-certfile`, or use a tunnel.

`SHOWME_RECOGNIZER=oracle` switches to a test stand-in that returns a fixed script (`SHOWME_ORACLE="2x + 3 = 11|2x = 14|x = 7"`).
It never reads the pixels.

## How it works: two speeds

```
camera ──frames──► FAST LOOP (every frame, ~3-5 ms)
                   find the page → page↔camera homography → keeps drawings glued to the paper
                   SLOW LOOP (only when the page is still AND new ink appeared)
                   flatten page → read lines → check steps (SymPy) → plan visual instructions
                                                                   │
browser ◄──────── corners every frame + visual instructions ───────┘
                   SVG in page coordinates, pinned with a CSS matrix3d perspective transform
```

Reading the page with a vision model takes about a second. Tracking the page takes milliseconds.
Splitting the two means the guidance never lags the paper, even though the reasoning behind it is slow.

**Visual instructions** are a small format (`server/showme/instructions.py`): `circle`, `check`, `ghost_ink`, `note`,
`arrow`, `highlight`, each anchored in a coordinate space. Homework uses the flattened page. Cooking and repair will
anchor to tracked objects.

| Part | Where | Notes |
|---|---|---|
| Page detection and tracking | `server/showme/vision/page.py` | OpenCV: brightness and edge contours, a paper-likeness check, smoothing, hold through dropouts, a "steady" signal |
| Handwriting lines, new-ink detection | `server/showme/vision/lines.py` | Ruling removal, projection profiles, max-pooled ink fingerprint |
| Safe maths parsing | `server/showme/reasoning/mathparse.py` | Character whitelist, explicit implicit multiplication, no `eval` of arbitrary text |
| Step checking and next step | `server/showme/reasoning/steps.py` | Linear (expand, collect, isolate, divide), quadratics (rearrange, factor, roots), expressions |
| **Our handwriting reader** | `server/showme/ocr/`, `models/ocr.onnx` | 1.2M-parameter CRNN + CTC trained on CPU, about 1.5 ms per line. See the [model card](MODEL_CARD.md). |
| Recognisers | `server/showme/recognize/` | Local model first. Gemini only when a line is unsure or doesn't parse (routing). An oracle stand-in for tests. |
| Guidance planner | `server/showme/homework.py` | Hint levels, placement that never covers the student's later lines |
| Web client | `web/` | Camera, frame streaming with backpressure, perspective pinning, write-on animation, optional voice |
| Synthetic scenes | `server/showme/synth.py`, `tools/make_demo_video.py` | Handwriting-style pages photographed on a desk, with ground truth |

## Cooking track

![Picking up the milk too early: ShowMe says not yet, and shows the current step instead](img/cooking-not-yet.png)

| Result | |
|---|---|
| Simulated cooks, standard perception noise (100 cooks, 2 recipes) | **every step recognised, 0 false alarms; 100% of planted mistakes caught** |
| Same, high noise (detections missed 25%, hand missed 20%) | 91–93% of steps, 0.3–0.8 false alarms per cook |
| Detector on 350 real kitchen photos, off the shelf → kitchen-tuned | right name 33% → **41%**, AP50 0.33 → **0.46**, kettles 0% → 22% |
| Whole live path on rendered video of simulated cooks (flow, detection, tracking, roles, holds) | steps 73–89% → **100%**, false alarms 2–4 → **0** per cook, mistakes 20/27 → **27/27** |
| Detector naming look-alikes wrong 35% of the time (pan/jug/cup, ...) | names right 66–67% → **97.5–99%** with role binding; steps 98–99% |
| **Real cooking video** (CaptainCook4D, head-mounted camera, 5 held-out cooks, 40 steps) | steps **1/40** (app default) → **4/40** (larger detector) → **7/40** (+ hand–object contact) → **10/40** (+ "over" seen from above) → **12/40** (+ egocentric detector head) → 11/40, with steps at the wrong time 9 → **6** (third head, more held shakers in training, chosen on a held-object validation set), and still 11/40 with the fourth head, which finds 57% of recipe objects in whole frames instead of 48%; mistakes 0–3 of 9, mostly by accident; 19–40 false alarms. **Not working yet** |
| Hand–object contact on 514 hand crops from those videos, labelled by eye | right held object 8% → **28%**; free or touching hands caught 7% → **47%** (hand-state classifier, 6 ms per hand) |
| Fast loop (hands + object tracking + step tracking), CPU | ~23 ms per frame; detection in the background ~100 ms |

The simulator results test the reasoning layer, not perception. On real footage perception is the problem: the detector,
tuned on web photos, rarely finds the knife or bottle in a 360p head-camera view, holding is guessed from what is under
the palm, and "over" assumed a phone in front of the worktop. What fails and what would fix it: [docs/REAL_VIDEO.md](REAL_VIDEO.md). Fixes so far:
hand–object contact from the image ([docs/CONTACT.md](CONTACT.md)), "over" seen from above
([docs/VIEW_GEOMETRY.md](VIEW_GEOMETRY.md)), and a class head trained on head-camera frames labelled by eye, which
stops spoons and jars being named as recipe objects ([docs/EGO_DETECTOR.md](EGO_DETECTOR.md); four rounds, the
last two chosen by rules fixed beforehand on validation cooks), measured by
replaying recorded scenes through the step tracker.

Off the shelf, the detector found kitchen things but confused similar vessels (kettle → jug / cup / teapot). So its class
branch was retrained on 3,276 Open Images kitchen photos (train split, so none are in the benchmark), with the backbone
frozen, on a 4-core CPU. Recipe objects outside the tuned set (tea tin, milk carton) keep open-vocabulary text prompts, in the
same forward pass. Detections then become recipe *roles*: names voted over time, one object per role, and context
("whatever rests on the stove is the pan"). Running the whole live path on rendered video also showed hands "holding"
everything under the palm, which is now one object per hand. Details: [docs/COOKING.md](COOKING.md).

### Cooking

```bash
pip install -e ".[kitchen]" && python tools/get_models.py     # detector + hand model (~36 MB)
cd server && uvicorn showme.app:app --port 8000                # then open http://localhost:8000/cook
```

**On a video instead of the camera.** "Play a video…" on the start screen plays a file through the same live
path: each frame is sent with its time in the video, and the step tracker runs on that clock, so a slow machine
changes how smooth it looks, not what it decides. For a head-mounted recording (such as CaptainCook4D's), pick
"Head-mounted camera": the egocentric detector head with hand–object contact, the setting measured in
[docs/EGO_DETECTOR.md](EGO_DETECTOR.md) (`python tools/get_models.py --head` first). Videos can also be served
from a folder and opened by URL: `SHOWME_MEDIA=/path/to/videos uvicorn ...`, then
`/cook?recipe=salad&view=head&video=/media/<file>&autostart=1`. With `&step=1` every frame is analysed before
the video moves on (slower than real time); `tools/record_demo.js` uses that to record the page at full speed.
Chromium plays WebM (VP9), not H.264 MP4: `ffmpeg -i in.mp4 -an -c:v libvpx-vp9 -crf 18 -b:v 0 out.webm`.

Without a kitchen: `SHOWME_COOK=sim SHOWME_SIM_PLAN=early:milk` runs a simulated cook; make its video with
`python tools/make_cooking_video.py chai cook.mjpeg --plan early:milk` and feed it to Chromium's fake camera.
Recipes are JSON in `recipes/`; after adding one, `python tools/get_models.py --text && python tools/embed_prompts.py`.

### Ask how (chat tutorials)

Open http://localhost:8000/chat. Answers come from a library first: the cooking recipes in `recipes/` and the
24 written for the chat in `tutorials/`:
- repairs: dripping tap, running toilet, blocked sink, bike puncture, flat car tyre, loose door hinge, squeaking door,
  light bulb, remote batteries, hanging a picture, filling a hole in a wall;
- cooking: boiled egg, fried egg, pancakes, pasta, French press;
- other: sewing on a button, growing basil from seed, repotting a plant, tying a tie (four-in-hand or Windsor),
  tying a bow tie, tying shoelaces, tying a bowline.

A request the library doesn't cover goes to a language model, if one is connected: see [Any request](#any-request).

Work on gas, mains electricity, brakes and the like gets a refusal and a pointer to a professional. That check
runs before the library or the model is asked, and the model is told to refuse such work too. Without a model
the chat offers the library. `&loops=1` plays each step once instead of twice.

The drawings are a live 3D scene (three.js), not video, so a new tutorial needs only a JSON file:
- `web/tut/models.js`, `models-more.js` and `knot-models.js` build 83 objects in code, some with parts that come off (a tap's cap, screw, handle, headgear
  and washer), and marks where each is gripped and worked on;
- `web/tut/knots.js` and the files it loads work out where a lace, a tie or a rope runs while it is tied;
- `web/tut/custom.js` builds everything else from parts, for open requests;
- `web/tut/hand.js` poses a rigged hand round whatever it holds;
- `web/tut/timeline.js` works out what every step leaves behind, so any step can be shown on its own;
- `web/tut/stage.js` lays out the scene and acts out 25 actions; `web/tutorial.js` is the player and its labels.

A browser without WebGL gets the steps as a list. In a tutorial's JSON, `at` says which part a step works on and
`after` what it changes, for example `"at": "cap", "after": {"tap.cap": "off"}`. With the server running,
`node tools/check_tutorials.js` checks those names and tries every object with every action. Third-party files and
their licences are listed in `web/vendor/README.md`.

**The knots are exact, not animated by eye.** Each lace, tie or rope is a line of fixed length that is swung, threaded and
pulled from one stage to the next. `node tools/check_knots.mjs 200` looks at 200 moments of every stage (the ones here
were checked at 1,000) and checks that:
- nothing stretches by more than 0.5%, and no lace, cloth or rope passes through itself or the other one (where cords press
  together they flatten by up to an eighth of their thickness);
- what comes out is the knot it is called. The ends are joined and the knot is read off its Jones polynomial: the shoelace bow is a
  slipped reef knot, not the granny that comes undone, and so is the bow tie. The ties match the published
  four-in-hand, Li Ro Li Co T, and Windsor, Li Co Ri Lo Ci Ro Li Co T, and the bowline matches its textbook braid, which a wrongly made
  first loop does not. The same code first has to name textbook knots correctly, a granny and a reef among them.

The laces and ties are laid out by hand and by search. The bowline's rope is a small physics simulation, run once by
`node tools/tie_rope.mjs` and saved.

![Tying shoelaces, a tie, a Windsor, a bow tie and a bowline, step by step](img/knots.jpg)

### Any request

Connect a language model and the chat answers requests that aren't in the library. Either works:

```bash
# a free model on your own computer, no key: Ollama, LM Studio, llama.cpp or anything else with an OpenAI-style API
export SHOWME_LLM_URL=http://localhost:11434/v1 SHOWME_LLM_MODEL=<a model you have pulled>
# or Gemini (takes priority when both are set)
export GEMINI_API_KEY=...
```

The model is good at knowing which screw comes out first and poor at knowing where it is. So it is asked only for the first:
1. **Plan.** The model writes the steps. For each it names the thing, the part ("hinge pin") and what happens to it in one word:
   `off`, `on`, `open`, `turned`, `over`...
2. **Cast.** `server/showme/things.py` (with the `things_*.py` next to it) has 335 ready-made things, from an air conditioner to a guitar, with named parts that come off, open and turn:
   a watch has a back cover with a battery behind it. The library's own models are used where they fit. For anything else the model describes
   what it looks like, by picking from 29 body shapes and 69 kinds of part (`server/showme/kinds.py`): "a box on a wall, with a grille on the
   front and a dial at the top right". A name we have no drawing for is never given to something that merely sounds like it.
3. **Move.** `server/showme/moves.py` works out where the part goes: which way a door swings, where a screw that came out is
   laid down, that a laptop is shut before it is laid on its face, and that whatever was turned over or taken off comes back the right way. Paper and
   cloth are folded exactly (`server/showme/folding.py`): the model says which corner goes where, and the crease and the layers follow.
4. **Check.** Slips are put right where the words of the step settle them (the plan says "press", the step says "twist"). A step that still
   can't be acted out truthfully is marked "Not drawn" and shown as words. If that is more than half of them, the answer is a plain list.

![Six steps from answers a language model wrote, with ready-made things](img/open-requests.jpg)

`node tools/check_tutorials.js` also takes every ready-made thing apart and puts it back (`tools/ready_things.py`), and checks each drawn moment.

What to expect, from the website's own model (Gemma 4 26B, free plan):

| Asked | Steps acted out | Time per answer |
|---|---|---|
| Before the ready-made things: seven answers to six repairs, 23 December 2026 | 41 of 47 | 19 to 40 s |
| After: eight questions it had never been tried on, 24 December 2026 | 59 of 61 | 14 to 29 s |
| With 335 things: twelve new questions, the same day | 82 of 83 in eleven answers, one wrongly refused | 13 to 30 s |
| After fixing what those showed: ten more, the same day | 70 of 72 | 14 to 25 s |

The eight were a printer jam, a watch battery, a keyboard, a blocked drain, a cold radiator, leather shoes, ironing a shirt and a torn page.
**Acted out doesn't mean right.** Five of those eight had a wrong picture in them: a drain tool drawn as the drain, an iron that came
apart when it was put away, a cloth that rubbed the roll of tape instead of the page, a watch checked face down, and a keyboard that lost all its keys
instead of one. The twelve were two about an air conditioner, an espresso machine, a guitar string, a gas hob, a shower head, a watch battery, a sewing machine, a cactus, a
running toilet, a breathing mask and a ukulele. Four of the eleven answers had something wrong in the picture: the outdoor unit instead of the
one in the room, a second toilet for a spare flapper, a towel in the pot instead of the cactus, and a mask that was a white box. In the ten after that
no object was taken for another, but a computer mouse was hollow from below and the vinegar for an iron never appeared. All of these are
fixed and tested now, but the next questions will have slips of their own. Known gaps:
- paper folded into something hollow: a paper boat was 2 of 8 steps drawn, the rest in words;
- knots and anything threaded over and under, apart from the five in the library;
- an arm can cover the work for a moment, and a thing the model has to describe itself looks plain and can be wrong in size or shape;
- the steps are only as right as the model.

With a small free model on a 4-core CPU of your own, an answer takes 1 to 4 minutes. Gemini is supported but has not been run live yet.

`SHOWME_LLM_KEY` is sent if your server needs one, and `SHOWME_LLM_TIMEOUT` (seconds, default 900) limits each call.

**On the website** the same `planner.py` runs in the visitor's browser (Pyodide), and only the language model is elsewhere: a small
Cloudflare worker, [`writer/`](../writer/README.md), on a free plan with no key and no bill. It holds the prompts itself and fills in the
blanks, so it can't be used as a general chatbot. The steps can be read as soon as they are planned, while the things in them are still
being drawn. It is switched on by its address, `WRITER` in `tools/build_site.py`; without one, the website plays the library.

The free plan's daily allowance is enough for very roughly 100 to 200 answers for all visitors together; after that the page says so
until midnight UTC.

### How the written tutorials are measured

`evals/answers/` has 109 answers the website's model gave, word for word. `python tools/bench_writer.py` plans and casts them again with
today's code and compares with [WRITER_BENCHMARK.json](WRITER_BENCHMARK.json): 788 of 801 steps acted out (98.4%). The code was improved on these answers, so
that number is a guard against making things worse, not a measure of new questions. For those, see the table above.

32 of the answers (`evals/ready.json`) were looked at step by step and are in the library, so common questions need no model at all: with the
27 made by hand, 59 jobs play at once. They are matched more strictly than the others, because a wrong tutorial is worse than waiting for the right one.

### How to do maths

Open http://localhost:8000/maths and type a problem, such as `integrate x cos(x^2)`, `inverse of [[1, 2], [3, 4]]` or
`share 60 in the ratio 2:3`. Every step gets a sentence and a line of maths. Words such as "how do I add fractions" open a topic
instead: the method, the equations and worked examples. There are 179 topics in 22 areas, from the order of operations to
category theory. In a terminal: `cd server && python -m showme.maths "2x + 3 = 11"`.

This part isn't a trained model, and it can't guess. `server/showme/maths` reads the problem with its own small parser (what people type is
never run as Python), works it out exactly with SymPy and writes down the steps:

| It works out | Examples |
|---|---|
| Numbers | order of operations, fractions, percentages, ratio, rounding, standard form, surds, primes, HCF and LCM, bases, remainders |
| Algebra | linear, quadratic, polynomial, fractional, root, modulus, exponential, logarithmic and trigonometric equations, inequalities, simultaneous equations, rearranging, factorising, partial fractions, polynomial division |
| Calculus | derivatives (partial and implicit too), integrals, limits, turning points, tangents, Taylor series, sums, Laplace transforms, first- and second-order differential equations |
| Linear algebra | determinants, inverses, products, row reduction, eigenvalues, dot and cross products |
| The rest | complex numbers, sequences, triangles, areas and volumes, averages, standard deviation, regression, counting, binomial and normal probabilities |

**What keeps it honest.** Solutions are put back into the equation, and compared with what a plain search for sign changes finds, so a root the
rules lose isn't called "no solution". An antiderivative is differentiated again. A definite integral is added up in strips two ways, and every
gap in the function is tested first: SymPy's own numerical answer for cos(x)/ln(x) from 1 to 2 is 128, and in truth it has none.
`tests/test_maths.py` works every example out again.

**What it can't do.** No program covers all of mathematics. Proofs, groups, topology and the like have a topic with an example written by hand,
and a check of its result, but a question of your own about them only finds the topic. Word problems aren't read. Some equations are only solved
between -20 and 20, and the page says so. A question that takes more than 10 seconds on the server (20 in the browser) is stopped.

A topic is a few lines in `topics_school.py`, `topics_more.py` or `topics_advanced.py`; after a change, `python -m showme.maths` writes `library.json`,
which the page loads. The phone app doesn't have this part yet.

### Lectures at the board

Open http://localhost:8000/lectures, or "Watch it on the board" on a topic. Every topic has a lecture of 2 to 7 minutes, eight hours in all, in the order a teacher
would take it: the idea, why it works, how to do it, an example, the usual mistake, a problem for you, and what to remember. The board is written
line by line, with drawings, while a voice says the sentence and reads the formula out. You can pause, go back a step, jump to a part, change the
speed or switch the voice off. At your problem it stops until you ask for the answer. "Read the whole lecture" has it all in writing, for paper too.
Space plays and pauses, the arrow keys go one step. Which lectures you have watched is only kept in your browser.

The words are fixed text, not a language model's. The idea, the reasons and the mistakes are written by hand in `server/showme/maths/lectures/*.txt`,
and `lectures.py` says how; the methods, examples and answers come from the topic, so they are the ones the solver or a check has worked out.
The hand-written explanations have been checked by reading, and by comparing the equations SymPy can read with their numbers, not by a mathematician.
If you find a mistake in one, it is one line to change.

**What to expect.** The voice is your browser's own: how good it is depends on your device, and where there is no English voice the words appear
under the board at reading speed. Lectures at university level are an introduction to the subject, not a course: they give the main idea and one
example, and proofs are sketched. The phone app doesn't have them.

### Demo without a camera

```bash
python tools/make_demo_video.py demo.mjpeg
chromium --use-fake-device-for-media-stream --use-file-for-fake-video-capture=demo.mjpeg http://localhost:8000
```

### The website: no server

```bash
python tools/build_site.py site
python -m http.server -d site 8080
# with the phone app in it, at /app/
(cd mobile && npm install && SHOWME_BASE=/app npm run site) && python tools/build_site.py site --app mobile/dist
```

The same app as plain files for any static host: the 59 ready tutorials, the homework checker running in the visitor's
browser, and [the phone app](https://showme-writer.mubarakar95.workers.dev/app/) to try out. The checker is the server's own Python (Pyodide), with the handwriting reader in ONNX Runtime Web, so what people
write and what their camera sees stays on their device. The first visit downloads about 25 MB from a public CDN and took
about 11 seconds to be ready here, with a fast connection. Open requests need [the writer](#any-request), and the cooking coach needs the server.

On the 200 benchmark pages, sent as photos ([docs/SITE_BENCHMARK.json](SITE_BENCHMARK.json), `tools/bench_site.py`):

| | Correct verdict | Lines exact | Median time per photo |
|---|---|---|---|
| Server | 99.0% | 99.2% | 62 ms |
| **In the browser** | **99.0%** | 99.2% | 193 ms |

All 200 pages were read the same. Two wrong verdicts here against one in [the benchmark](BENCHMARK.md), because these photos are compressed.

[`writer/`](../writer/README.md) puts the site on Cloudflare: every push to `main` builds it there and publishes it in about two minutes. The
repository can be private. `CODE_IS_PUBLIC` in `tools/build_site.py` says whether the front page links to the code.

### Checks, container and the live site

- **On every push** ([checks.yml](../.github/workflows/checks.yml)): the Python tests in five parts side by side, the linter, the phone app's types and
  tests and its build into the website, every 3D scene drawn in Chromium (`tools/check_tutorials.js`, 242,134 moments), and the server's container.
- **The container** (`Dockerfile`): the maths checker and the tutorials, as a user without rights, with a health check. `tools/check_container.sh` starts it and asks it
  something. The live cooking coach isn't in it: it needs PyTorch and a large detector.
- **The Android app** ([android.yml](../.github/workflows/android.yml)) is built when the app or the 3D stage changes. The `.apk` is signed with a debug key: for trying out, not for a store.
- **The live site** ([live.yml](../.github/workflows/live.yml)) is opened once a day by `tools/check_live.js`: a question from the front page to its tutorial, the maths example
  checked in the browser, the phone app, the writer's status.

### The phone app

```bash
cd mobile && npm install && npx expo start
```

A React Native app (Expo, TypeScript) for iPhone and Android: the tutorials with native controls, timers and speech, any other question
written by [the same planner and writer](#any-request) as on the website, and the
maths checker with a writing pad, camera and photos. It works without a server of your own. See [mobile/README.md](../mobile/README.md); it
has been checked in a browser at phone size, not yet on a real phone.

The copy on the website can be put on a home screen and opens without the internet: a service worker (`mobile/scripts/sw.js`) keeps the app and its
59 ready tutorials. The maths checker works offline too once it has been opened.

![The phone app: a question that isn't in the library, its steps, the tutorial, the writing pad, a photo](img/mobile-app.jpg)

### The demo film

`docs/demo.mp4` is the app itself, recorded by `tools/film/record.cjs` one frame at a time, so it plays at the app's own
speed however slow the computer that records it. The sheet of paper in it is a rendered one (`tools/film/desk.js`), and
its page is found, read and checked by the same server as any camera picture.

## Train and benchmark the reader

```bash
curl -O https://storage.googleapis.com/mathwriting_data/mathwriting-2024.tgz && tar xzf mathwriting-2024.tgz
python tools/build_ocr_cache.py mathwriting-2024 data/ocr_cache.pkl     # about 1 minute, 4 cores
python tools/train_ocr.py data/ocr_cache.pkl data/wide --wide --minutes 100                  # every human line; a CPU is enough
python tools/train_ocr.py data/ocr_cache.pkl models --init data/wide/wide.pt --minutes 40 --lr 8e-4 --p-human 0.6 \
       --p-style 0.22 --style samples/real-handwriting --resume                               # the reader's own format
python tools/benchmark.py data/ocr_cache.pkl --pages 200                # writes docs/BENCHMARK.md
```

## Status

Built and verified:
- Page tracking within 8 px on synthetic scenes at several angles. The overlay stays pinned while the page slides and rotates, checked in Chromium with a fake camera.
- About 3–5 ms tracking per frame and about 50 ms round trip, measured on CPU in a local browser.
- Our own handwriting reader and the benchmark numbers above.
- Small frames for tracking, plus full-resolution keyframes for reading.
- Step checking and hints for linear equations, quadratics and expressions.

Not yet verified:
- **Gemini.** The code and response parsing are tested, but it hasn't been run against the live API. The benchmark's Gemini and routed rows need a key; so do open chat requests with Gemini, which are tested with a stand-in and with a small free model.
- **Live phone footage** with shadows, curled pages and hands in the way. Still photos from one student are tested so far.
- **Cooking on real footage.** Scored on CaptainCook4D head-camera videos: 12 of 40 steps recognised at best, with 37 false alarms ([docs/REAL_VIDEO.md](REAL_VIDEO.md), [docs/EGO_DETECTOR.md](EGO_DETECTOR.md)). Not yet tried with a fixed phone in a real kitchen, the setup the app is designed for.
