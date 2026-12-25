// ShowMe chat: ask how to do something; the answer comes back as an animated tutorial (tutorial.js). The answer is always at the top, on a sheet
// as large as the window in the colour of the job, and the wall of jobs that are ready is always under it. What was asked before is one tap away.
import { chat, picture, things, titles } from "./api.js";
import { spoken } from "./tut/find.js";
import { paper } from "./tut/papers.js";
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
// The hand of the logo counts, three lines say how far it is, the steps can be read as soon as they are written, and next to them the things
// that are spoken of turn round: the ready-made ones, or a paper plane when there are none.
const HAND = `<svg class="counting" viewBox="0 0 64 64" aria-hidden="true"><defs><clipPath id="palm"><path d="M-9-24H73V48H-9z"/></clipPath></defs><g fill="currentColor"><g clip-path="url(#palm)"><rect class="f2" x="27.3" y="0" width="11" height="80" rx="5.5"/><rect class="f3" x="39.6" y="3" width="11" height="80" rx="5.5"/><rect class="f4" x="51.9" y="11" width="10.1" height="80" rx="5"/></g><path d="M14 45.5h48c0 10-6.5 16.5-16.5 16.5H32c-6.2 0-10.8-2.2-14.6-7L3.6 40.6a5.7 5.7 0 0 1 8.6-7.5L14 35z"/></g><rect class="f1" x="14" y="2" width="12" height="48" rx="6"/></svg>`;
const PHASES = [["Writing the steps", "A language model does this. About a minute is usual."], ["Making the things", ""], ["Setting the scene", ""]];

function waiting(text) {
  const s = put("thinking", paper(text)), say = make("div", "say"), h = make("h2", "", text), list = make("ol", "phases"), bench = make("div", "bench"), canvas = make("canvas"), tag = make("p", "tag"), live = make("p", "unseen"); live.setAttribute("role", "status"); bench.setAttribute("aria-hidden", "true"); h.classList.toggle("long", text.length > 44);
  const lines = PHASES.map(([name, note]) => { const li = make("li"); li.append(make("b", "", name), make("span", "", note)); list.append(li); return li; });
  say.innerHTML = HAND; say.append(h, list, live); bench.append(canvas, tag); s.append(say, bench); let at = -1;
  const phase = (k, note) => { if (k !== at) { at = k; live.textContent = PHASES[k][0]; lines.forEach((li, j) => { li.className = j < k ? "done" : j === k ? "now" : ""; }); } if (note) lines[k].lastChild.textContent = note; };
  setTimeout(() => { if (at === 0) phase(0, "Still writing. A long job, or a busy hour, can take two."); }, 60000);
  phase(0); const show = turntable(s, canvas, tag, paper(text)); show(text);
  return {
    s, slow: () => phase(0, "It isn't in the library, so a language model writes it. That can take a few minutes."),
    tell(t) {                                               // how far it is (the website says so, the server doesn't)
      if (t.of !== undefined) { if (t.built < t.of) phase(1, `${t.built} of ${t.of} done`); else { phase(1, `${t.of} of ${t.of} done`); phase(2); } lines[1].style.setProperty("--k", t.of ? t.built / t.of : 1); }
      if (t.steps) { s.style.setProperty("--bg", paper(t.title).bg); h.textContent = t.title; h.classList.toggle("long", t.title.length > 44); const ol = make("ol", "draft"); t.steps.forEach((x, i) => { const li = make("li", "", x); li.style.setProperty("--i", i); ol.append(li); }); lines[0].after(ol); lines[0].lastChild.textContent = `${t.steps.length} steps`; s.classList.add("drafted"); show([t.title, ...t.steps].join(". ")); }
    },
  };
}

/** What stands on the table during the wait; it is given the words to take the things from. */
function turntable(s, canvas, tag, colour) {
  let list = [], show = null, plane = null, k = -1, since = 0, yaw = -30, was = performance.now(), all = null;
  const next = async () => { const { Show } = await import("./tut/show.js"); show ??= await Show.create(colour); k = (k + 1) % list.length; show.set(list[k].name, list[k].build); tag.textContent = list[k].name; tag.hidden = false; since = 0; };
  const draw = (now) => {
    if (!s.isConnected) { show?.clear(); return; } const dt = Math.min(0.1, (now - was) / 1000), w = canvas.clientWidth, h = canvas.clientHeight; was = now; requestAnimationFrame(draw); if (!w || document.hidden || scrollY > innerHeight) return;
    since += dt; if (!calm) yaw += dt * 34; if (list.length > 1 && since > 4.2) { since = -9; next(); }
    const dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(1.6e6 / (w * h))), pop = calm ? 1 : 1 - 0.3 * Math.pow(1 - Math.min(1, Math.max(0, since < 0 ? 1 : since) / 0.6), 3), pic = show?.g ? show.draw(w, h, dpr, { yaw, tilt: show.flat ? 40 : 17, zoom: 0.92 * pop, apart: calm ? 0 : 0.5 * Math.max(0, Math.sin((Math.min(4.2, Math.max(0, since)) / 4.2) * Math.PI)) }) : plane?.draw(calm ? 0 : dt, w, h, dpr);
    if (!pic) return; canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); canvas.getContext("2d").drawImage(pic, 0, 0, canvas.width, canvas.height);
  };
  tag.hidden = true; requestAnimationFrame(draw);
  return async (text) => {
    try {
      all ??= await things(); if (!s.isConnected) return; const said = spoken(all, text).slice(0, 8), fresh = said.filter((t) => !list.includes(t)); if (fresh.length) { const first = !list.length; list = said; if (first) await next(); else k = -1; }
      if (!list.length && !plane) plane = await (await import("./tut/round.js")).Round.create(colour, 1.5);
    } catch { /* no WebGL: the words are enough */ }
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
