# Case study: drawing the next step

**The question.** Live AI assistants can see through a camera, but they answer in words. For work done with your hands, words
are slow: "loosen the brass nut under the handle" helps only if you know which nut. Can the answer be *drawn*, on the thing in
front of you, and be right?

**In short.** For jobs around the house it mostly works: asked 30 everyday questions it had never seen, ShowMe acted out 211 of 216 steps,
though 11 of the 29 answers had a mistake in a picture. On handwritten algebra it gives the right verdict on 99.5% of generated
pages, and does much worse on real photos. Following a real cook on video doesn't work yet: 11 of 40 steps. This page covers the
decisions, what the measurements changed, and where it stands.

## Four decisions

**1. The model writes, code draws.** A language model is good at knowing which screw comes out first and poor at knowing where it is. So it
fills in a fixed form: the step, the thing, the part, and what happens to it in one word. It never writes code, coordinates or pictures.

**2. Things with working parts.** 368 ready-made things have named parts that open, turn and come off. "Remove the battery cover" moves that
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
`tests/test_pictures.py`. All 148 saved answers are drawn again after every change, so a fix for one can't quietly break another.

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

## The maths checker

**Two loops instead of one.** Reading a full-size picture of a page takes about 90 ms, some 25 times longer than finding
the page, so a drawing that waits for the reader trails behind the paper. ShowMe finds the page in every frame (3 to 5 ms) and reads only when there is new ink. The drawing
is pinned to the page's corners, so it follows the paper while the slow part thinks. Predicting where the page is heading
cut the error during movement from 26 px to 14 px.

**The model reads; algebra decides.** A language model asked "is this step right?" can be confidently wrong, which is the worst
thing in a tutor. Here a network only turns ink into text. SymPy then checks that each line has the same
solutions as the one above. A misread can still cause a wrong verdict, but no step is ever judged by a guess.

**A small specialist instead of a large model.** The reader has 1.2 million parameters and trained on a 4-core CPU. It reads a line
in about 1.5 ms, runs on the visitor's own device, and costs nothing per page. The price is scope: on wider maths by unknown
writers it reads only 33% of lines exactly.

**One missing word.** The first reader got 94.5% of verdicts right. Nearly every failure was the same: `x = 6 or x = 7` read as
`x=60 or x=7`. The generated training text had dropped the word "or", so the model had never seen it. Twelve minutes of
further training took it to 98.5%, and a run with more varied handwriting styles to 99.5%.

**One real student.** Then came photos of real homework, and the reader got **7% of lines** exactly. Two separate faults:

- *Finding lines.* Long tails on the letter `y` joined three lines into one. Splitting bands of ink at their valleys fixed all 16
  photos, but moved correct verdicts only from 3 to 4.
- *Style.* This student writes `x` as two arcs back to back and `2` with a loop. Public data barely has either.

The fix was to cut the student's own letters out of 10 labelled photos and compose new practice lines from them. On the 6
photos kept aside, lines read exactly went from 9.5% to **57%**. That is 21 lines by one person: a sign that the method
works, not a promise about the next student.

**A better reader that raised more false alarms.** The next reader learned from 19 times as many human lines, and read 33% of lines by
unknown writers exactly, up from 27%. On the student's photos it got as many lines right as before, but the verdict was right on
fewer: 7 of 16 instead of 11, each photo read by a model that had never seen it. The old reader's mistakes were often nonsense, which
the checker skips. The new one's look like maths, and were reported as the student's error.

**Ask before blaming.** So a line that looks wrong is now checked against what else the reader could have seen. If it may be a misreading, the
student gets a question, "Did you write x=7 or x=4?", and the answer counts. On 300 generated pages in an unsteady hand, right working called wrong fell
from 23 of 142 to 2, and more real mistakes were found. Working on this also turned up a fault in the rules: two solutions written under
each other counted as a mistake. Three of the 16 real photos were affected, and the benchmark had never shown it, because its answer key used the same rule. The verdict
counts in the paragraph above were scored with that key, so they are rough.

## What is not proven

- The 98.6% on saved answers is a guard against making things worse: the code was improved on them. New questions will show mistakes of their own: 13 asked on 26 December 2026, about things it had never drawn, had 85 of 91 steps acted out and a mistake in a picture in 11 of the 13.
- The 200 homework pages are generated: real people's letters, simulated photos. The 57% comes from one student, and with it the verdict was right on 1 of 6 photos.
- Live camera use with shadows, curled paper and a hand in the way hasn't been measured.
- The steps are only as right as the language model that wrote them.
- The phone app has been checked in a browser at phone size, not yet on a real phone.
- Nobody has tested whether drawn guidance helps people more than spoken guidance. That is the study worth doing next: 10 to 15
  people, the same tasks, voice only against ShowMe, timing them and counting errors.

## Where to look

[Try it](https://showme-writer.mubarakar95.workers.dev/) · [How answers are measured](GUIDE.md#how-the-written-tutorials-are-measured) · [Real video, and why it failed](REAL_VIDEO.md) ·
[Handwriting reader](MODEL_CARD.md) · [Real handwriting](REAL_HANDWRITING.md) · [Head-camera detector](EGO_DETECTOR.md) · [How everything runs](GUIDE.md) · [Roadmap](ROADMAP.md)
