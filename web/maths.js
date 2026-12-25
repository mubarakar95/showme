// How to do maths: a typed problem worked out step by step, and the topics. The address says what is shown: ?q=… or #topic.
import { ask, library } from "./maths-api.js";
const $ = (id) => document.getElementById(id), LEVEL = { school: "School", college: "Upper school and college", university: "University" };
const make = (tag, props = {}, ...inside) => { const e = Object.assign(document.createElement(tag), props); e.append(...inside.filter(Boolean)); return e; };
// MathML and marked-up sentences come from our own code (maths/tex.py), which escapes what people type.
const maths = (html) => make("div", { className: "maths", innerHTML: html, tabIndex: -1 });

let lib, asked = 0;
const loaded = library().then((l) => { lib = Object.fromEntries(l.topics.map((t) => [t.id, t])); topics(l); return l; });

function steps(list) {
  return make("ol", { className: "steps" }, ...list.map((s) => make("li", {}, make("div", {}, make("p", { textContent: s.say }), s.maths && maths(s.maths)))));
}

function result(answer, check) {
  return make("div", { className: "result" }, make("b", { textContent: "Answer" }), maths(answer), check && make("small", { textContent: check }));
}

const link = (id) => make("a", { href: "#" + id, textContent: lib[id].title });

function links(ids, words) {
  const known = ids.filter((i) => lib[i]);
  if (!known.length) return null;
  const list = make("p", { className: "more" }, words + " ");
  known.forEach((i, n) => list.append(n ? ", " : "", link(i)));
  return list;
}

function topics(l) {
  $("topics").replaceChildren(make("h2", { textContent: `${l.topics.length} topics` }), ...l.areas.map((a) =>
    make("div", { className: "area" }, make("h3", { textContent: a }), make("ul", {}, ...l.topics.filter((t) => t.area === a).map((t) => make("li", {}, link(t.id)))))));
}

function topic(t) {
  const examples = [
    ...t.asks.map((q, i) => t.solved[i] && make("details", {}, make("summary", { textContent: q }), steps(t.solved[i].steps), result(t.solved[i].answer, t.solved[i].check))),
    ...t.examples.map((e) => make("details", {}, make("summary", { innerHTML: e.problem }), steps(e.steps), result(e.answer)))].filter(Boolean);
  examples[0].open = true;
  $("topic").replaceChildren(make("a", { className: "back", href: "#topics", textContent: "All topics" }), make("h2", { textContent: t.title }),
    make("p", { className: "level", textContent: `${t.area}. ${LEVEL[t.level]}.` }),
    make("p", { className: "watch" }, make("a", { href: `${$("to-lectures").getAttribute("href")}#${t.id}`, textContent: "Watch it on the board" })),
    make("h3", { textContent: "How to do it" }), steps(t.how.map((say) => ({ say }))),
    make("h3", { textContent: t.equations.length > 1 ? "Equations" : "Equation" }), make("ul", { className: "equations" }, ...t.equations.map((e) => make("li", {}, maths(e)))),
    make("h3", { textContent: examples.length > 1 ? "Worked examples" : "Worked example" }), ...examples);
}

async function answer(q) {
  const mine = ++asked, status = (text) => { $("status").hidden = !text; $("status").textContent = text; };
  $("q").value = q;
  $("answer").hidden = true;
  status("Working it out…");
  let r;
  try { await loaded; r = await ask(q, (text) => mine === asked && status(text)); } catch { r = { say: "I couldn't reach the solver. Check your connection and try again.", work: null, topics: [] }; }
  if (mine !== asked) return;
  status(r.work ? "" : r.say || "This is explained here:");
  $("answer").replaceChildren(...[r.work && make("div", { className: "work" }, make("h2", { textContent: r.work.title }), steps(r.work.steps), result(r.work.answer, r.work.check), links(r.topics, "How this works:")),
    !r.work && r.topics.length && make("div", { className: "work" }, links(r.topics, r.say ? "Perhaps one of these helps:" : ""))].filter(Boolean));
  $("answer").hidden = !$("answer").childNodes.length;
  if (!r.work && !r.say && r.topics.length) { $("topic").hidden = false; topic(lib[r.topics[0]]); $("status").hidden = true; }
}

async function show() {
  await loaded;
  const id = decodeURIComponent(location.hash.slice(1)), t = lib[id], q = new URLSearchParams(location.search).get("q");
  $("topic").hidden = !t;
  document.title = `ShowMe: ${t ? t.title : "how to do maths"}`;
  if (t) { $("answer").hidden = $("status").hidden = true; topic(t); $("topic").scrollIntoView(); }
  else if (id === "topics") { $("answer").hidden = $("status").hidden = true; $("topics").scrollIntoView(); }
  else if (q) answer(q);
}

function go(q) {
  if (!q.trim()) return $("q").focus();
  history.pushState(null, "", `${location.pathname}?q=${encodeURIComponent(q.trim())}`);
  show();
}

$("form").onsubmit = (e) => { e.preventDefault(); go($("q").value); };
$("tries").onclick = (e) => { if (e.target.tagName === "BUTTON") go(e.target.textContent); };
addEventListener("hashchange", show);
addEventListener("popstate", show);
show().catch(() => { $("status").hidden = false; $("status").textContent = "The topics couldn't be loaded. Reload the page to try again."; });
