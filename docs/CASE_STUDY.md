# Case study: drawing the next step

**The question.** Live AI assistants can see through a camera, but they answer in words. For work done with your hands, words
are slow: "loosen the brass nut under the handle" helps only if you know which nut. Can the answer be *drawn*, on the thing in
front of you, and be right?

**In short.** On handwritten algebra it works: 99.5% correct verdicts on generated test pages, and it fits in a browser tab. On
real cooking video it doesn't yet: 11 of 40 steps. This page covers the decisions, what the measurements changed, and where
it stands.

## Four decisions

**1. Two loops instead of one.** Reading a full-size picture of a page takes about 90 ms, some 25 times longer than finding
the page, so a drawing that waits for the reader trails behind the paper. ShowMe finds the page in every frame (3 to 5 ms) and reads only when there is new ink. The drawing
is pinned to the page's corners, so it follows the paper while the slow part thinks. Predicting where the page is heading
cut the error during movement from 26 px to 14 px.

**2. The model reads; algebra decides.** A language model asked "is this step right?" can be confidently wrong, which is the worst
thing in a tutor. Here a network only turns ink into text. SymPy then checks that each line has the same
solutions as the one above. A misread can still cause a wrong verdict, but no step is ever judged by a guess.

**3. A small specialist instead of a large model.** The reader has 1.2 million parameters and trained on a 4-core CPU. It reads a line
in about 1.5 ms, runs on the visitor's own device, and costs nothing per page. The price is scope: on wider maths by unknown
writers it reads only 33% of lines exactly.

**4. Drawings are data.** The planner outputs a few primitives (circle, arrow, note, ghost ink) in page coordinates. The server,
the website and the phone app share them, and tests can check them: "does this note cover any writing?" is an assertion.

## What the numbers changed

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
the checker skips. The new one's look like maths, and are reported as the student's error.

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

Knots needed more. A lace drawn by eye looks right and can be the wrong knot. So each lace, tie or rope is a line of fixed
length that may not stretch or pass through itself, and the finished knot is identified by its Jones polynomial, a value
that tells a reef knot from the granny that comes undone.

## What is not proven

- The 200 homework pages are generated: real people's letters, simulated photos. The 57% comes from one student.
- Live camera use with shadows, curled paper and a hand in the way hasn't been measured.
- The phone app has been checked in a browser at phone size, not yet on a real phone.
- Nobody has tested whether drawn guidance helps people more than spoken guidance. That is the study worth doing next: 10 to 15
  people, the same tasks, voice only against ShowMe, timing them and counting errors.

## Where to look

[Try it](https://showme-writer.mubarakar95.workers.dev/) · [Model card](MODEL_CARD.md) · [Real handwriting](REAL_HANDWRITING.md) · [Real video, and why it failed](REAL_VIDEO.md) ·
[Head-camera detector](EGO_DETECTOR.md) · [How everything runs](GUIDE.md) · [Roadmap](ROADMAP.md)
