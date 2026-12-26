<img src="docs/img/logo.svg" alt="ShowMe" height="64" />

# ShowMe: AI that draws the next step

Most AI assistants tell you what to do. ShowMe **draws** it: ask how to fix, make or clean something, and a pair of hands acts the job
out in 3D, one step at a time.

[![Hands take a dripping tap apart with a spanner, then flip a pancake](docs/img/demo.webp)](https://showme-writer.mubarakar95.workers.dev/)

**[Try it in your browser](https://showme-writer.mubarakar95.workers.dev/)** · **[Watch the demo](docs/demo.mp4)** · **[Read the case study](docs/CASE_STUDY.md)** · [Guide](docs/GUIDE.md)

## What it does

- **Shows how to do a job.** Ask "my tap is dripping" and hands do it in 3D, one step at a time. 59 jobs play at once, from
  an AC that isn't cooling to a bow tie. For [anything else](docs/GUIDE.md#any-request) a language model writes the steps, in about a minute,
  and names what each one does; 367 ready-made things with parts that move act it out, and what is not among them is put together from the model's description.
- **Follows a cook** through a recipe and says when a step is skipped or early. This part works on simulated cooks and
  **not yet on real video**, see below.

It runs as a Python server, as a [website with no server](https://showme-writer.mubarakar95.workers.dev/) ([how](docs/GUIDE.md#the-website-no-server)), and as a
[React Native app](mobile/README.md), which can also be [put on a home screen from the browser](https://showme-writer.mubarakar95.workers.dev/app/) and plays without
the internet.

## How well it works

| | Result |
|---|---|
| Steps a language model wrote that could be acted out, 30 new questions | **211 of 216**; 11 of the 29 answers still had a mistake in a picture |
| The same for 13 more on 26 December 2026, picked for things ShowMe had never drawn | **85 of 91**; 11 of the 13 answers had a mistake in a picture ([what was wrong](docs/GUIDE.md#any-request)) |
| Steps recognised in simulated cooking | **100%** with no false alarms at normal noise, 91 to 93% at high noise |
| Steps recognised in **real cooking video** ([CaptainCook4D](docs/REAL_VIDEO.md), 5 recordings held out) | 1 → **11 of 40**, with 37 false alarms. Not solved |

Every number has a script that makes it and a page that explains it: [written answers](docs/GUIDE.md#how-the-written-tutorials-are-measured),
[cooking](docs/COOKING.md), [real video](docs/REAL_VIDEO.md), [head-camera detector](docs/EGO_DETECTOR.md).

## How it works

```
question ──► library: 59 jobs, played at once
        └──► language model: names each step, thing and part ──► Python: casts, moves, checks ──► hands act it out in 3D
```

- **The 3D scenes are code**, not video, and the model never draws a pixel. Laces, ties and ropes are followed as lines of fixed length, and the finished knot is
  identified by its Jones polynomial.
- **The language model is checked, not trusted.** It names the step, the thing and the part; Python works out the movement and says in
  words what it can't draw. Its [147 saved answers](docs/GUIDE.md#how-the-written-tutorials-are-measured) are drawn again to see what a change does to them.
- **It looks after itself.** [Every push](.github/workflows/checks.yml) runs the tests, draws every 3D scene in a browser and starts the server's container; the live
  site is opened once a day, and [says itself](https://showme-writer.mubarakar95.workers.dev/status.html) how the last two weeks went.

**Built with** Python, FastAPI, PyTorch, OpenCV, YOLOE and MediaPipe; three.js and Pyodide in the browser;
React Native, Expo and TypeScript on the phone; Cloudflare Workers, Durable Objects and Workers AI, Docker and GitHub Actions to run it.

## Run it

```bash
pip install -e ".[dev]"
cd server && uvicorn showme.app:app --port 8000      # http://localhost:8000
```

Or in a container: `docker build -t showme . && docker run -p 8000:8000 showme`.

The phone app: `cd mobile && npm install && npx expo start`. It has been checked in a browser at phone size, not yet on a real
phone. Cooking, training and everything else: [the guide](docs/GUIDE.md).

```bash
pytest -q                                            # 1,507 tests
```

## Where things are

| | |
|---|---|
| `server/showme/planner.py`, `things*.py`, `moves.py` | From a language model's answer to things, parts and movements |
| `server/showme/cooking/`, `scene/` | Recipes as step graphs, hands and objects, mistakes |
| `web/`, `web/tut/` | The browser client, and the 3D stage, hands and knots |
| `mobile/` | The phone app |
| `writer/` | The Cloudflare worker that serves the website and lets it ask a language model |
| `evals/` | Answers a language model gave, kept to measure what is made of them |
| `tools/`, `docs/` | Training, benchmarks and their results |
