// Lectures at the board: the list of them, and one of them written up step by step while the browser's own voice says it.
// The lectures come from maths/lectures.py, which also does the drawings. The address says which one is open: #topic.
import { lecture, lectures } from "./maths-api.js";
const $ = (id) => document.getElementById(id), LEVEL = { school: "School", college: "Upper school and college", university: "University" };
const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside.filter(Boolean)); return e; };
const SVG = "http://www.w3.org/2000/svg";
const draw = (tag, attrs) => { const e = document.createElementNS(SVG, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); return e; };
const kept = { get(k, or) { try { return JSON.parse(localStorage.getItem(k)) ?? or; } catch { return or; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window */ } } };
const PACE = 2.4;                                                    // words a second, when nobody speaks

let all = [], open = null, steps = [], at = -1, playing = false, waiting = false, turn = 0;
const done = new Set(kept.get("showme-lectures", []));
const loaded = lectures().then((l) => { all = l.courses; list(""); });

/* ---------- the library */
function list(find) {
  const words = find.toLowerCase().split(/\s+/).filter(Boolean), count = all.reduce((n, c) => n + c.lectures.length, 0);
  const courses = all.map((c) => ({ ...c, shown: c.lectures.filter((l) => words.every((w) => `${l.title} ${c.title}`.toLowerCase().includes(w))) })).filter((c) => c.shown.length);
  $("courses").replaceChildren(make("h2", { textContent: find ? (courses.length ? "Found" : `No lecture is called “${find}”`) : `${count} lectures` }), ...courses.map((c) => {
    const heard = c.lectures.filter((l) => done.has(l.id)).length;
    return make("div", { className: "area" }, make("h3", {}, c.title, heard > 0 && make("small", { textContent: `${heard} of ${c.lectures.length} watched` })),
      make("ul", {}, ...c.shown.map((l) => make("li", { className: done.has(l.id) ? "done" : "" }, make("a", { href: "#" + l.id, textContent: l.title }), make("small", { textContent: `${l.minutes} min${done.has(l.id) ? ", watched" : ""}` })))));
  }));
}

/* ---------- writing on the board */
function picture(step, svg, wet) {
  let clock = 0;
  const g = draw("g", {});
  for (const m of step.draw.marks) {
    const type = `c-${m.c} k-${m.k ?? "line"}`, put = (e, seconds) => { if (wet) { e.style.animationDelay = `${clock}s`; e.style.animationDuration = `${seconds}s`; } g.append(e); clock += seconds * 0.7; };
    if (m.d) {
      const e = draw("path", { d: m.d, class: type, pathLength: 1 });
      put(e, ["fill", "bar"].includes(m.k) ? 0.25 : Math.min(1.6, 0.25 + m.d.length / 900));
    } else if (m.k === "dot") put(draw("circle", { cx: m.x, cy: m.y, r: 5, class: type }), 0.15);
    if (m.t) {
      const e = draw("text", { x: m.x + m.dx, y: m.y + m.dy, "text-anchor": m.a, class: `c-${m.c}` });
      e.textContent = m.t;
      put(e, 0.2);
    }
  }
  svg.append(g);
  return clock;
}

/* Puts one step on the board. Returns how many seconds the chalk needs. */
function write(step, wet) {
  const board = $("chalk"), line = make("div", { className: `line${wet ? " wet" : ""}${step.mark ? " " + step.mark : ""}${step.answer ? " answer" : ""}` });
  if (step.draw) {
    let svg = [...board.querySelectorAll("svg")].at(-1);
    if (step.draw.w || !svg) {
      svg = draw("svg", { viewBox: `0 0 ${step.draw.w} ${step.draw.h}`, role: "img", "aria-label": step.say });
      svg.style.maxWidth = `${step.draw.w}px`;
      line.classList.add("sketch");
      line.append(svg);
      board.append(line);
    }
    const holder = svg.parentNode;
    if (!wet) holder.classList.remove("wet"); else if (holder !== line) holder.classList.add("wet");
    return picture(step, svg, wet);
  }
  // MathML and marked-up problems come from our own code (maths/tex.py), which escapes what people type.
  const text = step.maths ?? step.problem, words = step.words ?? (step.mark ? step.say : "");
  if (!text && !words) return 0;
  if (step.mark) line.append(make("b", { textContent: step.mark === "right" ? "✓" : "✗", ariaLabel: step.mark === "right" ? "Right" : "Wrong" }));
  line.append(text ? make("div", { className: "chalked", innerHTML: text }) : make("p", { className: "chalked", textContent: words }));
  board.append(line);
  const seconds = Math.min(2.6, 0.5 + line.textContent.length / 26);
  line.style.setProperty("--write", `${seconds}s`);
  return seconds;
}

function show(n, wet) {
  const s = steps[n], first = n === at + 1 && s.part === steps[at]?.part;
  if (!first) {                                                       // a new part starts on a clean board; going back writes it up again
    $("chalk").replaceChildren(make("h2", { textContent: open.parts[s.part].title }));
    for (let i = n - 1; i >= 0 && steps[i].part === s.part; i--) if (i === 0 || steps[i - 1].part !== s.part) { for (let j = i; j < n; j++) write(steps[j], false); break; }
  }
  at = n;
  const seconds = write(s, wet), board = $("board");
  board.scrollTo({ top: board.scrollHeight, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  $("start").hidden = true;
  $("caption").textContent = s.say;
  $("bar").firstElementChild.style.width = `${((n + 1) / steps.length) * 100}%`;
  $("parts").querySelectorAll("button").forEach((b, i) => { b.ariaCurrent = i === s.part ? "step" : null; b.classList.toggle("past", i < s.part); if (i === s.part && $("parts").scrollWidth > $("parts").clientWidth) $("parts").scrollTo({ left: b.offsetLeft - 20, behavior: "smooth" }); });
  controls();
  return seconds;
}

/* ---------- speaking */
let mouth = "speechSynthesis" in window, saying;                      // `saying` is held on to: some browsers drop an utterance nobody refers to
const sleep = (seconds) => new Promise((r) => setTimeout(r, seconds * 1000));
const speed = () => Number($("speed").value);

function dumb() {
  mouth = false;
  $("mute").hidden = false;
  $("mute").textContent = "This browser has no English voice, so the words appear under the board instead.";
}

async function speak(text) {
  const reading = (text.split(/\s+/).length / PACE + 0.7) / speed();
  if (!mouth || !$("voice").checked) return sleep(reading);
  let begun = false;
  const said = await new Promise((r) => {
    saying = new SpeechSynthesisUtterance(text);
    const voices = speechSynthesis.getVoices().filter((v) => v.lang.toLowerCase().startsWith("en"));
    saying.voice = voices.find((v) => v.default) ?? voices.find((v) => v.lang === navigator.language) ?? voices[0] ?? null;
    saying.lang = saying.voice?.lang ?? "en";
    saying.rate = speed();
    saying.onstart = () => { begun = true; };
    saying.onend = () => r(true);
    saying.onerror = (e) => r(["canceled", "interrupted"].includes(e.error));
    speechSynthesis.speak(saying);
    setTimeout(() => { if (!begun) r(false); }, 4000);                // no voice installed: some browsers say nothing at all about it
    setTimeout(() => r(true), reading * 3000 + 6000);                 // or never say that they have finished
  });
  if (!said) { dumb(); speechSynthesis.cancel(); return sleep(reading); }
}

/* ---------- the lesson */
function hush() {
  turn++;
  playing = false;
  if ("speechSynthesis" in window) speechSynthesis.cancel();
}

async function play() {
  hush();
  const mine = turn;
  playing = true;
  let fresh = at < 0 || waiting;
  waiting = false;
  await sleep(0.05);                                                  // Chrome loses what is said in the same breath as cancel()
  while (mine === turn) {
    const writing = fresh ? show(at + 1, true) : 0, s = steps[at];
    fresh = true;
    controls();
    await Promise.all([speak(s.voice ?? s.say), sleep(writing)]);
    if (mine !== turn) return;
    if (s.wait) { waiting = true; playing = false; return controls(); }
    if (at === steps.length - 1) { playing = false; finished(); return controls(); }
    await sleep(0.45 / speed());
  }
}

function go(n) {
  if (n < 0 || n >= steps.length) return;
  const was = playing;
  hush();
  waiting = !was && !!steps[n].wait;
  show(n, true);
  if (n === steps.length - 1) finished();
  if (was) play();
}

function controls() {
  $("play").textContent = waiting ? "Show me the answer" : playing ? "Pause" : at < 0 ? "Start" : at === steps.length - 1 ? "Again" : "Play";
  $("back").disabled = at < 1;
  $("next").disabled = at === steps.length - 1;
}

function finished() {
  done.add(open.id);
  kept.set("showme-lectures", [...done]);
}

function sheet(k) {                                                   // the lecture on paper: for reading, printing, and for whoever can't use the board
  return k.parts.flatMap((p) => [make("h3", { textContent: p.title }), ...p.steps.map((s) => make("div", { className: s.mark ?? "" },
    make("p", { textContent: (s.mark ? (s.mark === "right" ? "Right. " : "Wrong. ") : "") + s.say }), s.words && s.words !== s.say && !s.problem && make("p", { className: "words", textContent: s.words }),
    (s.maths || s.problem) && make("div", { className: "maths", innerHTML: s.maths ?? s.problem })))]);
}

function enter(k) {
  hush();
  open = k;
  steps = k.parts.flatMap((p, part) => p.steps.map((s) => ({ ...s, part })));
  at = -1;
  waiting = false;
  const flat = all.flatMap((c) => c.lectures), after = flat[flat.findIndex((l) => l.id === k.id) + 1], maths = $("to-maths").getAttribute("href") + "#" + k.id;
  $("title").textContent = k.title;
  $("about").textContent = `${k.area}. ${LEVEL[k.level]}. About ${k.minutes} minutes.`;
  $("chalk").replaceChildren(make("p", { className: "welcome", textContent: k.title }));
  $("start").hidden = false;
  $("caption").textContent = "";
  $("bar").firstElementChild.style.width = 0;
  $("parts").replaceChildren(make("ol", {}, ...k.parts.map((p, i) => make("li", {}, make("button", { type: "button", textContent: p.title, onclick: () => { const was = playing; go(steps.findIndex((s) => s.part === i)); if (!was) play(); } })))));
  $("after").replaceChildren(make("p", {}, make("a", { href: maths, textContent: "The method, formulas and more examples" })), after && make("p", {}, "Next lecture: ", make("a", { href: "#" + after.id, textContent: after.title })));
  $("notes").open = false;
  $("notes").lastElementChild.replaceChildren(...sheet(k));
  controls();
}

async function route() {
  const id = decodeURIComponent(location.hash.slice(1)), mine = ++turn;
  hush();
  await loaded;
  const known = all.some((c) => c.lectures.some((l) => l.id === id));
  if (known) {
    const k = open?.id === id ? open : await lecture(id);
    if (location.hash.slice(1) !== encodeURIComponent(id) && mine) return;            // another one was picked meanwhile
    enter(k);
  } else list($("q").value.trim());
  $("lecture").hidden = !known;
  $("courses").hidden = $("hall").hidden = known;
  document.body.classList.toggle("in", known);
  document.title = `ShowMe: ${known ? open.title : "maths lectures at the board"}`;
  scrollTo(0, 0);
  if (known) $("title").focus({ preventScroll: true });
}

$("play").onclick = $("start").onclick = () => {
  if (playing) { hush(); return controls(); }
  if (at === steps.length - 1) at = -1;
  play();
};
$("next").onclick = () => go(at + 1);
$("back").onclick = () => go(at - 1);
$("speed").value = kept.get("showme-speed", "1");
$("speed").onchange = () => { kept.set("showme-speed", $("speed").value); if (playing) play(); };
$("voice").checked = kept.get("showme-voice", true);
const captions = () => { $("caption").ariaLive = $("voice").checked ? "off" : "polite"; };       // a screen reader reads them out when the voice doesn't
captions();
$("voice").onchange = () => { kept.set("showme-voice", $("voice").checked); captions(); if ($("voice").checked) { mouth = "speechSynthesis" in window; $("mute").hidden = mouth; if (!mouth) dumb(); } if (playing) play(); };
$("form").onsubmit = (e) => { e.preventDefault(); $("courses").querySelector("li a")?.click(); };
$("q").oninput = () => list($("q").value.trim());
document.addEventListener("keydown", (e) => {
  if (!open || $("lecture").hidden || e.ctrlKey || e.metaKey || e.altKey || e.target.closest("input, select, textarea, summary")) return;
  if (e.key === " " && !e.target.closest("button, a")) { e.preventDefault(); $("play").click(); }
  else if (e.key === "ArrowRight") go(at + 1);
  else if (e.key === "ArrowLeft") go(at - 1);
});
addEventListener("hashchange", () => route().catch(lost));
addEventListener("pagehide", hush);
const lost = () => { $("status").hidden = false; $("status").textContent = "The lecture couldn't be loaded. Reload the page to try again."; };
if ("speechSynthesis" in window) speechSynthesis.getVoices();         // asks for them: they arrive later
route().catch(lost);
