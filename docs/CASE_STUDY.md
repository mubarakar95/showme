# Case study: drawing the next step

**The question.** Live AI assistants can see through a camera, but they answer in words. For work done with your hands, words
are slow: "loosen the brass nut under the handle" helps only if you know which nut. Can the answer be *drawn*, on the thing in
front of you, and be right?

**In short.** For jobs around the house it mostly works: asked 30 everyday questions it had never seen, ShowMe acted out 211 of 216 steps,
though 11 of the 29 answers had a mistake in a picture. Following a real cook on video doesn't work yet: 11 of 40 steps. This page covers the
decisions, what the measurements changed, and where it stands.

## Four decisions

**1. The model writes, code draws.** A language model is good at knowing which screw comes out first and poor at knowing where it is. So it
fills in a fixed form: the step, the thing, the part, and what happens to it in one word. It never writes code, coordinates or pictures.

**2. Things with working parts.** 367 ready-made things have named parts that open, turn and come off. "Remove the battery cover" moves that
cover, on its own hinge or screws. What isn't among them is put together from the model's description, out of 29 body shapes and 69 kinds of part.

**3. Any moment can be drawn by itself.** A pure function gives the scene for any step at any time. So a step can be repeated, jumped to or
checked: every change draws about 243,000 moments and looks for a hand in the wrong place or a thing that vanished.

**4. Say so when it can't be shown.** A step that can't be acted out truthfully is given in words. Work on gas, mains and brakes is refused
before a model is asked.

## What the numbers changed

**Acted out isn't the same as right.** The first eight new questions scored 59 of 61 steps, and five of the eight had a wrong picture: a drain tool
drawn as the drain, a keyboard that lost all its keys instead of one. So answers are now also looked at, step by step, and each kind of mistake
became a rule with a test.

**Everyday jobs were harder than repairs.** 24 more questions, such as cutting an onion or changing a duvet cover, came out worse: 166 of 181
steps, and about half with a wrong picture. An onion never got cut, a bowl stood on the microwave instead of in it. That added 21 things and the rules in
`tests/test_pictures.py`. All 147 saved answers are drawn again after every change, so a fix for one can't quietly break another.

**A simulator that was too kind.** The cooking tracker recognised every step of 100 simulated cooks. On real head-camera video
from CaptainCook4D it recognised **1 of 40**. The logic was sound; what reached it wasn't. Each cause was measured, then
worked on separately:

| Change | Steps recognised (of 40) |
|---|---|
| The app's default detector, tuned on web photos | 1 |
| A larger detector without that tuning | 4 |
| \+ what the hand holds, judged from the picture instead of from boxes | 7 |
| \+ "over" redefined for a camera looking down | 10 |
| \+ a detector head trained on head-camera frames | 12 |
| Later heads, trained on more labels and chosen on separate recordings | 11 |

The last row went down, and it is the one in use. By then the same five test recordings had been scored many times, so keeping
whichever head did best on them would have flattered the result. The last two were chosen on other recordings, by a rule written
down first, and the honest score is 11.

**What is still wrong there:** 37 false alarms over five cooks, steps credited because of a misnamed object, and only 2
of the 9 mistakes caught. The test shares cooks and kitchens with the training data, so a new kitchen would do
worse. That is why the cooking coach isn't on the website or in the phone app.

## The 3D tutorials

Video of a job shows someone else's tap. Here each job is a short list of steps in a JSON file, and code acts it out: a rigged hand
closes round 83 modelled objects and the camera moves in on the part that matters. A pure function draws any moment of any step, so
tests can check them all.

Everything stands on something: a worktop, a table, a wall, a road. The colours, the camera and the surface are worked out too.

Knots needed more. A lace drawn by eye looks right and can be the wrong knot. So each lace, tie or rope is a line of fixed
length that may not stretch or pass through itself, and the finished knot is identified by its Jones polynomial, a value
that tells a reef knot from the granny that comes undone.

## What is not proven

- The 98.6% on saved answers is a guard against making things worse: the code was improved on them. New questions will show mistakes of their own: 13 asked on 26 December 2026, about things it had never drawn, had 85 of 91 steps acted out and a mistake in a picture in 11 of the 13.
- The steps are only as right as the language model that wrote them.
- The phone app has been checked in a browser at phone size, not yet on a real phone.
- Nobody has tested whether drawn guidance helps people more than spoken guidance. That is the study worth doing next: 10 to 15
  people, the same tasks, voice only against ShowMe, timing them and counting errors.

## Where to look

[Try it](https://showme-writer.mubarakar95.workers.dev/) · [How answers are measured](GUIDE.md#how-the-written-tutorials-are-measured) · [Real video, and why it failed](REAL_VIDEO.md) ·
[Head-camera detector](EGO_DETECTOR.md) · [How everything runs](GUIDE.md) · [Roadmap](ROADMAP.md)
