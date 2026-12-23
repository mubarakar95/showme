# ShowMe: AI that draws the next step on your world

Live AI assistants can *see* through your camera now, but they can only **talk** back.
ShowMe **shows** you instead: it draws the next step onto your own camera view,
attached to the real objects, and keeps it attached while you and the camera move.

The first track is **homework**. Point a phone or webcam at a page of maths working and ShowMe:

- tracks the sheet of paper in real time and flattens it,
- reads the handwritten lines,
- checks every step symbolically (exact, not guessed by a language model),
- **circles the first wrong line** with a hand-drawn red ring, and
- **writes the correct or next line onto your page in "ghost ink"**, lined up with your handwriting.

You choose how much help to get: **Marks** (only where), **Nudge** (what to do) or **Show me** (the line itself).

The second track is **cooking** ([docs/COOKING.md](docs/COOKING.md)). Prop the phone up over the worktop and ShowMe
tracks your hands and the ingredients and tools, follows the recipe as a step graph, and draws each step onto the
real objects: a glow on what to pick up, an arrow to where it goes, a **ghost hand** acting out pour / chop / stir,
a countdown ring on the pan. It calls out mistakes as they happen (milk before the boil, a skipped step,
the wrong thing picked up). Repair comes next (see [docs/ROADMAP.md](docs/ROADMAP.md)).

**Ask how** (`/chat`, early access) works without a camera. Ask in plain words, for example "my tap is dripping" or
"how do I make masala chai", and the answer is acted out in 3D, one step at a time: a pair of hands picks up the
screwdriver, undoes the hidden screw and lifts the handle off, while the camera moves in on the part that matters and
labels name it. Whatever a step does stays done: the cap lies on the worktop, the slices sit on the plate, the tea
turns the pan brown. There are 27 in the library: 11 repairs, 8 recipes and 8 other jobs (sewing on a
button, growing basil, repotting a plant, and tying shoelaces, a tie two ways, a bow tie and a bowline). Three of the recipes can also be followed live on the camera.
Connect a language model, a free one on your own computer or Gemini, and it takes [any request](#any-request).

![One step from each of the 27 tutorials](docs/img/chat-tutorial.png)

![Ghost ink correcting a wrong step](docs/img/homework-show-me.png)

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
| **Our handwriting reader** | `server/showme/ocr/`, `models/ocr.onnx` | 1.2M-parameter CRNN + CTC trained on CPU, about 1.5 ms per line. See the [model card](docs/MODEL_CARD.md). |
| Recognisers | `server/showme/recognize/` | Local model first. Gemini only when a line is unsure or doesn't parse (routing). An oracle stand-in for tests. |
| Guidance planner | `server/showme/homework.py` | Hint levels, placement that never covers the student's later lines |
| Web client | `web/` | Camera, frame streaming with backpressure, perspective pinning, write-on animation, optional voice |
| Synthetic scenes | `server/showme/synth.py`, `tools/make_demo_video.py` | Handwriting-style pages photographed on a desk, with ground truth |

## Results

Full details are in [docs/BENCHMARK.md](docs/BENCHMARK.md) and [docs/MODEL_CARD.md](docs/MODEL_CARD.md).

| | |
|---|---|
| Homework pages through the full camera pipeline: **correct verdict** | **99.5%** (200 pages) |
| Homework lines read exactly | 99.7% |
| MathWriting test lines, writers never seen: CER / exact | 0.200 / 28.0% |
| Read time per page (CPU, local model) | ~30 ms |
| Overlay error while the page moves, with motion prediction | 14 px median (26 px without) |

The pages are synthetic photographs written with real handwritten glyphs.

**Real handwriting:** on a student's own photos, the reader went from 9.5% to 57% of lines read exactly on problems it never trained on, after adapting it to their style from 10 labelled photos (characters cut out automatically and recomposed into new lines). Details in [docs/REAL_HANDWRITING.md](docs/REAL_HANDWRITING.md).

## Cooking track

![Picking up the milk too early: ShowMe says not yet, and shows the current step instead](docs/img/cooking-not-yet.png)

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
the palm, and "over" assumed a phone in front of the worktop. What fails and what would fix it: [docs/REAL_VIDEO.md](docs/REAL_VIDEO.md). Fixes so far:
hand–object contact from the image ([docs/CONTACT.md](docs/CONTACT.md)), "over" seen from above
([docs/VIEW_GEOMETRY.md](docs/VIEW_GEOMETRY.md)), and a class head trained on head-camera frames labelled by eye, which
stops spoons and jars being named as recipe objects ([docs/EGO_DETECTOR.md](docs/EGO_DETECTOR.md); four rounds, the
last two chosen by rules fixed beforehand on validation cooks), measured by
replaying recorded scenes through the step tracker.

Off the shelf, the detector found kitchen things but confused similar vessels (kettle → jug / cup / teapot). So its class
branch was retrained on 3,276 Open Images kitchen photos (train split, so none are in the benchmark), with the backbone
frozen, on a 4-core CPU. Recipe objects outside the tuned set (tea tin, milk carton) keep open-vocabulary text prompts, in the
same forward pass. Detections then become recipe *roles*: names voted over time, one object per role, and context
("whatever rests on the stove is the pan"). Running the whole live path on rendered video also showed hands "holding"
everything under the palm, which is now one object per hand. Details: [docs/COOKING.md](docs/COOKING.md).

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

### Cooking

```bash
pip install -e ".[kitchen]" && python tools/get_models.py     # detector + hand model (~36 MB)
cd server && uvicorn showme.app:app --port 8000                # then open http://localhost:8000/cook
```

**On a video instead of the camera.** "Play a video…" on the start screen plays a file through the same live
path: each frame is sent with its time in the video, and the step tracker runs on that clock, so a slow machine
changes how smooth it looks, not what it decides. For a head-mounted recording (such as CaptainCook4D's), pick
"Head-mounted camera": the egocentric detector head with hand–object contact, the setting measured in
[docs/EGO_DETECTOR.md](docs/EGO_DETECTOR.md) (`python tools/get_models.py --head` first). Videos can also be served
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

![Tying shoelaces, a tie, a Windsor, a bow tie and a bowline, step by step](docs/img/knots.jpg)

### Any request

Connect a language model and the chat answers requests that aren't in the library. Either works:

```bash
# a free model on your own computer, no key: Ollama, LM Studio, llama.cpp or anything else with an OpenAI-style API
export SHOWME_LLM_URL=http://localhost:11434/v1 SHOWME_LLM_MODEL=<a model you have pulled>
# or Gemini (takes priority when both are set)
export GEMINI_API_KEY=...
```

`server/showme/planner.py` makes a tutorial in three passes:
1. **Plan.** The model writes the steps and names the things in them. A thing the library has a model for uses it, if the
   name fits: a "shirt collar" can't pass as a box.
2. **Build.** Anything else is built from simple parts (boxes, balls, rings, cups, cords, ribbons, sheets) with sizes in
   cm, and then changed one step at a time, so that a lid lifts or a flap opens. Paper and cloth are
   folded exactly (`server/showme/folding.py`): the model only says which corner goes where, and the crease and the
   layers are worked out from that.
3. **Check.** A step that can't be acted out truthfully (pouring from something that doesn't pour, a change nobody
   described) is marked "Not drawn" and shown as words. If that is more than half of them, the answer is a plain list.

What to expect: the drawings are simple sketches, less detailed than the library's, and only as right as the model.
Knots and anything threaded over and under are left to words, apart from the five in the library: a language model can't work out where
a rope runs.

![Six steps from answers a small free model wrote, after the fixes below](docs/img/open-requests.jpg)

A small free model on a 4-core CPU takes 1 to 4 minutes per answer. Six requests it had never been tried on, sent through the running app:

| Request | Result |
|---|---|
| Fold a towel | 4 of 4 steps drawn, correctly |
| Make a fruit salad | 6 of 7 drawn; the banana is a yellow block, and the wrong fruit went in the bowl (fixed since) |
| Make a paper envelope | 3 of 3 drawn as written, but the model's folds don't make a usable envelope |
| Clean my glasses | words only: the model couldn't build glasses |
| Hang a picture | answered from the library |
| Make a grilled cheese sandwich | wrongly answered with the library's cheese sandwich; since fixed, the model writes it and 7 of 8 steps are drawn |

So folding and simple cooking work with a small model; for shapes and know-how a larger one should do better. Gemini is
supported but has not been run live yet.

`SHOWME_LLM_KEY` is sent if your server needs one, and `SHOWME_LLM_TIMEOUT` (seconds, default 900) limits each call.

### Demo without a camera

```bash
python tools/make_demo_video.py demo.mjpeg
chromium --use-fake-device-for-media-stream --use-file-for-fake-video-capture=demo.mjpeg http://localhost:8000
```

### The website: no server

```bash
python tools/build_site.py site
python -m http.server -d site 8080
```

The same app as plain files for any static host: the 27 tutorials, and the homework checker running in the visitor's
browser. The checker is the server's own Python (Pyodide), with the handwriting reader in ONNX Runtime Web, so what people
write and what their camera sees stays on their device. The first visit downloads about 25 MB from a public CDN and took
about 11 seconds to be ready here, with a fast connection. Open requests and the cooking coach need the server.

On the 200 benchmark pages, sent as photos ([docs/SITE_BENCHMARK.json](docs/SITE_BENCHMARK.json), `tools/bench_site.py`):

| | Correct verdict | Lines exact | Median time per photo |
|---|---|---|---|
| Server | 99.5% | 99.7% | 92 ms |
| **In the browser** | **99.0%** | 99.5% | 296 ms |

199 of the 200 pages were read the same. `.github/workflows/pages.yml` publishes the site to GitHub Pages when started by hand.

### The phone app

```bash
cd mobile && npm install && npx expo start
```

A React Native app (Expo, TypeScript) for iPhone and Android: the tutorials with native controls, timers and speech, and the
maths checker with a writing pad, camera and photos. It works without a server. See [mobile/README.md](mobile/README.md); it
has been checked in a browser at phone size, not yet on a real phone.

![The phone app: library, tutorial, writing pad, photo](docs/img/mobile-app.jpg)

## Train and benchmark the reader

```bash
curl -O https://storage.googleapis.com/mathwriting_data/mathwriting-2024.tgz && tar xzf mathwriting-2024.tgz
python tools/build_ocr_cache.py mathwriting-2024 data/ocr_cache.pkl     # about 1 minute, 4 cores
python tools/train_ocr.py data/ocr_cache.pkl models/ --minutes 90       # CPU is enough
python tools/benchmark.py data/ocr_cache.pkl --pages 200                # writes docs/BENCHMARK.md
```

## Tests

```bash
pytest -q        # 187 tests: the website, chat tutorials, open requests, folding and knots, homework (parsing, steps, page tracking, lines, reader, WebSocket) and cooking (step graph, every planted mistake, motion, tracking, roles, contact, planner, WebSocket)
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
- **Cooking on real footage.** Scored on CaptainCook4D head-camera videos: 12 of 40 steps recognised at best, with 37 false alarms ([docs/REAL_VIDEO.md](docs/REAL_VIDEO.md), [docs/EGO_DETECTOR.md](docs/EGO_DETECTOR.md)). Not yet tried with a fixed phone in a real kitchen, the setup the app is designed for.
