// ShowMe chat: ask how to do something; the answer comes back as an animated tutorial (tutorial.js). The answer is always at the top, on a sheet
// as large as the window in the colour of the job, and the wall of jobs that are ready is always under it. What was asked before is one tap away.
import { chat, picture, things, titles } from "./api.js";
import { paper } from "./tut/papers.js";
import { turntable } from "./tut/table.js";
import { TutorialPlayer } from "./tutorial.js";

const $ = (s) => document.querySelector(s), top = $("#answer"), form = $("#ask"), input = $("#q"), begin = $(".begin"), wall = $("#starters"), earlier = $("#earlier"), none = $(".none"), more = $("#more");
const params = new URLSearchParams(location.search), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
if (params.get("loops")) TutorialPlayer.loops = Math.max(1, Number(params.get("loops")) || 2);
const make = (tag, cls = "", text = "") => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };

/** A job as a tile of its own colour, or only its name. */
function tile(title, small) {
  const li = make("li"), b = make("button", small ? "tile small" : "tile"); b.type = "button"; b.style.setProperty("--c", paper(title).bg); b.onclick = () => ask(title); b.append(make("span", "", title));
  if (!small) { const i = new Image(720, 450); i.loading = "lazy"; i.alt = ""; i.onerror = () => i.remove(); i.src = picture(title); b.append(i); }
  li.append(b); return li;
}
/** Turns the page: ``s`` is the sheet at the top from now on. */
function put(cls, colour) {
  const s = make("section", `sheet ${cls}`); s.style.setProperty("--bg", colour.bg); top.replaceChildren(s); more.hidden = false; $(".begin h1").textContent = "More to watch"; return s;
}
const up = () => scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });

/** Copies an address that opens this answer. On the website what was written is kept for two weeks, so it opens without waiting. */
function link(text) {
  const b = make("button", "share", "Copy link"); b.type = "button";
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(address(text)); b.textContent = "Link copied"; } catch { prompt("Copy this link:", address(text)); }
    setTimeout(() => { b.textContent = "Copy link"; }, 2500);
  };
  return b;
}
const address = (text) => { const url = Object.assign(new URL(location.href), { search: "", hash: "" }); if (text) url.searchParams.set("q", text); return url.href; };

// ------------------------------------------------------------ the wait
// The logo at work: the finger shows, then the other opening fills, which is your turn. Three lines say how far it is, the steps can be read as soon as they are written, and next to them the things
// that are spoken of turn round: the ready-made ones, or a paper plane when there are none.
const MARK = `<svg class="working" viewBox="0 0 60 60" aria-hidden="true"><defs><clipPath id="show"><path d="M60 12H18a6 6 0 0 0 0 12H60z"/></clipPath><clipPath id="do"><path d="M0 36H42a6 6 0 0 1 0 12H0z"/></clipPath></defs>
  <path fill="currentColor" d="M18 0H48a12 12 0 0 1 12 12H18a6 6 0 0 0 0 12H42a18 18 0 0 1 0 36H12A12 12 0 0 1 0 48H42a6 6 0 0 0 0-12H18A18 18 0 0 1 18 0z"/><g clip-path="url(#show)"><g class="show"><path d="M80 12H18a6 6 0 0 0 0 12H80z"/><path class="nail" d="M18 14.4h5.2v7.2H18a3.6 3.6 0 0 1 0-7.2z"/></g></g>
  <g clip-path="url(#do)"><path class="do" fill="currentColor" d="M-20 36H42a6 6 0 0 1 0 12H-20z"/></g></svg>`;
const PHASES = [["Writing the steps", "A language model does this. About a minute is usual."], ["Making the things", ""], ["Setting the scene", ""]];

function waiting(text) {
  const s = put("thinking", paper(text)), say = make("div", "say"), h = make("h2", "", text), list = make("ol", "phases"), bench = make("div", "bench"), canvas = make("canvas"), tag = make("p", "tag"), live = make("p", "unseen"); live.setAttribute("role", "status"); bench.setAttribute("aria-hidden", "true"); h.classList.toggle("long", text.length > 44);
  const lines = PHASES.map(([name, note]) => { const li = make("li"); li.append(make("b", "", name), make("span", "", note)); list.append(li); return li; });
  say.innerHTML = MARK; say.append(h, list, live); bench.append(canvas, tag); s.append(say, bench); let at = -1;
  const phase = (k, note) => { if (k !== at) { at = k; live.textContent = PHASES[k][0]; lines.forEach((li, j) => { li.className = j < k ? "done" : j === k ? "now" : ""; }); } if (note) lines[k].lastChild.textContent = note; };
  setTimeout(() => { if (at === 0) phase(0, "Still writing. A long job, or a busy hour, can take two."); }, 60000);
  phase(0); tag.hidden = true;
  const show = turntable(canvas, paper(text), { things, calm, here: () => s.isConnected, named: (name) => { tag.textContent = name; tag.hidden = false; } }); show(text);
  return {
    s, slow: () => phase(0, "It isn't in the library, so a language model writes it. That can take a few minutes."),
    tell(t) {                                               // how far it is (the website says so, the server doesn't)
      if (t.of !== undefined) { if (t.built < t.of) phase(1, `${t.built} of ${t.of} done`); else { phase(1, `${t.of} of ${t.of} done`); phase(2); } lines[1].style.setProperty("--k", t.of ? t.built / t.of : 1); }
      if (t.steps) { s.style.setProperty("--bg", paper(t.title).bg); h.textContent = t.title; h.classList.toggle("long", t.title.length > 44); const ol = make("ol", "draft"); t.steps.forEach((x, i) => { const li = make("li", "", x); li.style.setProperty("--i", i); ol.append(li); }); lines[0].after(ol); lines[0].lastChild.textContent = `${t.steps.length} steps`; s.classList.add("drafted"); show([t.title, ...t.steps].join(". ")); }
    },
  };
}

// ------------------------------------------------------------ asking
const kept = new Map(); let turn = 0;                        // the answers of this visit

async function ask(text, back = false) {
  text = text.trim(); if (!text) return;
  input.value = ""; input.blur(); filter(); const me = ++turn; if (!back) history.pushState({ q: text }, "", address(text)); up();
  let r = kept.get(text), w = null;
  if (!r) {
    const soon = setTimeout(() => { w = waiting(text); }, 180), slow = setTimeout(() => w?.slow(), 5000);          // what is in the library is there before that
    try {
      r = await chat(text, (t) => { clearTimeout(slow); if (me === turn) { clearTimeout(soon); w ??= waiting(text); w.tell(t); } });
      if (r.tutorial) kept.set(text, r);
    } catch (e) {
      r = { reply: "I couldn't reach the server. Is it still running?", suggestions: [] };
    }
    clearTimeout(soon); clearTimeout(slow);
  }
  before(); if (me !== turn) return;                         // something else has been asked meanwhile
  if (r.tutorial) {
    const c = paper(r.tutorial.title), s = put("answer", c), host = make("div"); s.append(host);
    TutorialPlayer.create(host, r.tutorial, { paper: c }); host.querySelector(".tut-foot").append(link(text));
  } else {
    const s = put(`sorry${r.refused ? " refused" : ""}`, paper(text)), say = make("div", "say"); s.append(say); say.append(make("p", "asked", text), make("p", "reply", r.reply));
    if (r.suggestions?.length) { const ul = make("ul", "others"); ul.append(...r.suggestions.slice(0, 9).map((t) => tile(t, true))); say.append(ul); }
  }
  before(text);
}
/** The row of what was asked before, without what is on now. */
function before(now) { const list = [...kept].filter(([q]) => q !== now).slice(-6).reverse(); earlier.hidden = !list.length; earlier.replaceChildren(...list.map(([q, r]) => { const li = tile(r.tutorial.title, true); li.firstChild.onclick = () => ask(q); return li; })); }
function home() { turn++; top.replaceChildren(); more.hidden = true; $(".begin h1").textContent = "What needs doing?"; before(); }

form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
more.onclick = () => begin.scrollIntoView({ behavior: calm ? "auto" : "smooth" });
addEventListener("popstate", () => { const q = new URLSearchParams(location.search).get("q"); if (q) ask(q, true); else home(); });

// what is typed picks from the wall
const SMALL = new Set("a an the my to is it in on of how do i can you me and for with from that isnt not wont".split(" "));
function filter() {
  const words = input.value.toLowerCase().replace(/[^a-z0-9 ]/g, "").split(/\s+/).filter((w) => w.length > 1 && !SMALL.has(w)); let n = 0;
  for (const li of wall.children) { const t = li.textContent.toLowerCase().replace(/[^a-z0-9 ]/g, ""), on = words.every((w) => ` ${t} `.includes(w.length < 4 ? ` ${w} ` : ` ${w}`)); li.hidden = !on; n += on; }
  none.hidden = n > 0 || !wall.children.length; none.textContent = n ? "" : "Not one of the ready ones. Press Show me and ShowMe will work it out.";
}
let later = 0; input.addEventListener("input", () => { clearTimeout(later); later = setTimeout(filter, 120); });

titles().then((all) => { wall.append(...all.map((t) => tile(t))); filter(); }).catch(() => {});

if (params.get("q")) ask(params.get("q"), true);
