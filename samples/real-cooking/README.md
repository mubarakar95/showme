# Real cooking footage

ShowMe's cooking track was built and tuned on simulated cooks. These videos are a real test of its intended setup:
the same pipeline the app runs (detector, hands, tracking, roles, holds, step tracker), on a phone video of a
real kitchen.

Public head-camera footage (CaptainCook4D) has already been run: 4 of 40 steps recognised, see
[docs/REAL_VIDEO.md](../../docs/REAL_VIDEO.md). A fixed phone, the setup the app is built for, is still untested.

## What to film: the sandwich (no stove needed)

You need: **2 slices of bread, a plate, a cutting board, a knife, a tomato, a slice of cheese.**

| Take | File name | What you do |
|---|---|---|
| 1 | `sandwich-1.mp4` | the recipe as written, in order (below) |
| 2 | `sandwich-2.mp4` | a planted mistake: at the start, pick up the **cheese**, hold it 2 s, put it back; then do the recipe |
| 3 (optional) | `sandwich-3.mp4` | a skipped step: do everything but **don't slice the tomato** (put it on the board, then go straight to laying it on the bread) |

The recipe (`recipes/sandwich.json`):
1. Put the two slices of bread on the plate.
2. Put the tomato on the board.
3. Slice the tomato (several back-and-forth knife strokes).
4. Lay the tomato slices on the bread (pick them up with your fingers, hold them over the plate a moment).
5. Add the cheese on top (hold it above the plate for about a second, then lay it down).
6. Close the sandwich and cut it in half.

Chai works too if you are comfortable filming at the stove (`recipes/chai.json`: saucepan, water jug, board +
knife + ginger, tea, milk, sugar, cup).

## How to film

- **Phone propped up and still** (on books or a stand), landscape, about 1 m from the worktop, looking down at
  roughly 45°. No zooming or moving the phone during a take.
- **Everything in view from the first second**: all six items and the space where you work. Start recording,
  then wait 2 seconds before touching anything.
- **Light from the front or above**, not a bright window behind the worktop.
- **One cook, hands visible.** Sleeves rolled up helps the hand tracker. Faces are not needed; frame the worktop.
- **Move like a normal person, a little deliberately**: reach, grab, move, pause a second where you put things.
- 720p or 1080p at 30 fps is plenty. Each take is about 1–2 minutes.

## How to send them

Phone videos are large (a 2-minute 1080p clip is often 100–200 MB). Either:
- put them in **Google Drive** and tell me the file names (I can read them from there), or
- upload to this folder on GitHub (**Add file → Upload files**; the browser limit is 25 MB per file, so record at
  720p or trim). Only do this if you are happy for the videos to be public with the repo.

You don't need to write down times. I will label when each step happened by watching the video (the labels go in
`<take>.json`, format in `tools/run_video.py`), and you can correct them.

## Running it

```bash
python tools/run_video.py samples/real-cooking/sandwich-1.mp4 --recipe sandwich \
    --truth samples/real-cooking/sandwich-1.json --out samples/real-cooking/out/sandwich-1
```
writes `out/sandwich-1.mp4` (what ShowMe saw: boxes named by role, held objects, hands, the current step,
alerts) and `out/sandwich-1.json` (every event with its time, and the score against the labels).
