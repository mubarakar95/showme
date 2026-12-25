// ShowMe chat: ask how to do something; the answer comes back as an animated tutorial (tutorial.js). Every question gets a sheet of paper of
// its own, as large as the window, in the colour of the job; the first sheet is a wall of the jobs that are ready.
import { chat, picture, titles } from "./api.js";
import { paper } from "./tut/papers.js";
import { TutorialPlayer } from "./tutorial.js";

const $ = (s) => document.querySelector(s), log = $("#log"), form = $("#ask"), input = $("#q"), wall = $("#starters"), none = $(".none"), again = $("#again");
const params = new URLSearchParams(location.search), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
if (params.get("loops")) TutorialPlayer.loops = Math.max(1, Number(params.get("loops")) || 2);
const make = (tag, cls = "", text = "") => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };

/** A job as a tile of its own colour, or only its name. */
function tile(title, small) {
  const li = make("li"), b = make("button", small ? "tile small" : "tile"), c = paper(title), s = make("span", "", title); b.type = "button"; b.style.setProperty("--c", c.bg); b.style.setProperty("--t", c.ink); b.onclick = () => ask(title); b.append(s);
  if (!small) { const i = new Image(720, 450); i.loading = "lazy"; i.alt = ""; i.onerror = () => i.remove(); i.src = picture(title); b.append(i); }
  li.append(b); return li;
}
/** One more sheet of paper. */
function sheet(cls, colour) {
  const s = make("section", `sheet ${cls}`); s.dataset.sheet = ""; dress(s, colour); log.append(s); looks.observe(s); return s;
}
const dress = (s, c) => { s.style.setProperty("--bg", c.bg); s.style.setProperty("--fg", c.ink); s.dataset.ink = c.ink === "#ffffff" ? "light" : ""; };
const show = (s, how = "smooth") => s.scrollIntoView({ behavior: calm ? "auto" : how, block: "start" });
// the top line takes the ink of the sheet it is on
const looks = new IntersectionObserver((all) => { for (const e of all) if (e.isIntersecting) { document.body.dataset.top = e.target.dataset.ink || ""; again.hidden = e.target.classList.contains("begin"); } }, { rootMargin: "-40px 0px -95% 0px" });

const NEW = "A language model is writing the steps";

/** The steps, to read while they are being drawn. */
function draft({ steps }) { const ol = make("ol", "draft"); steps.forEach((t, i) => { const li = make("li", "", t); li.style.setProperty("--i", i); ol.append(li); }); return ol; }

/** Copies an address that opens this answer. On the website what was written is kept for two weeks, so it opens without waiting. */
function link(text) {
  const b = make("button", "share", "Copy link"), url = Object.assign(new URL(location.href), { search: "", hash: "" });
  url.searchParams.set("q", text); b.type = "button";
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(url.href); b.textContent = "Link copied"; } catch { prompt("Copy this link:", url.href); }
    setTimeout(() => { b.textContent = "Copy link"; }, 2500);
  };
  return b;
}

/** The paper plane goes round while you wait. */
async function plane(s, canvas, colour) {
  const { Round } = await import("./tut/round.js"), r = await Round.create(colour); let was = performance.now();
  const step = (now) => {
    if (!s.isConnected) return; const w = canvas.clientWidth, h = canvas.clientHeight, dpr = Math.min(devicePixelRatio || 1, Math.sqrt(1.6e6 / (w * h || 1))), pic = r.draw(calm ? 0 : Math.min(0.1, (now - was) / 1000), w, h, dpr); was = now;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); canvas.getContext("2d").drawImage(pic, 0, 0, canvas.width, canvas.height); if (!calm) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

let turn = 0;
async function ask(text) {
  text = text.trim();
  if (!text) return;
  input.value = ""; input.blur(); filter(); const me = ++turn;
  const colour = paper(text), wait = sheet("thinking", colour), canvas = make("canvas"), h = make("h2", "", text), state = make("p", "state", "Looking for it"), bar = make("div", "bar"); state.setAttribute("role", "status"); bar.hidden = true; h.style.setProperty("--n", Math.max(12, text.length)); wait.append(canvas, h, state, bar); show(wait);
  let quick = false; setTimeout(() => { if (!quick) plane(wait, canvas, colour).catch(() => {}); }, 700);
  const slow = setTimeout(() => { state.textContent = `${NEW}. That can take a few minutes`; }, 4000);
  const tell = (t) => {                                     // how far it is (the website says so, the server doesn't)
    clearTimeout(slow);
    state.textContent = t.of === undefined ? NEW : t.built < t.of ? `Drawing it, ${t.built} of ${t.of} ${t.of > 1 ? "things" : "thing"} done` : "Setting the scene";
    if (t.of) { bar.hidden = false; bar.replaceChildren(...Array.from({ length: t.of }, (_, i) => make("i", i < t.built ? "on" : ""))); }
    if (t.steps) { h.textContent = t.title; h.style.setProperty("--n", Math.max(12, t.title.length)); wait.append(draft(t)); wait.classList.add("drafted"); }
  };
  let r;
  try {
    r = await chat(text, tell);
  } catch (e) {
    r = { reply: "I couldn't reach the server. Is it still running?", suggestions: [] };
  }
  clearTimeout(slow); quick = true;
  const here = wait.getBoundingClientRect().top, near = Math.abs(here) < innerHeight || me === turn;
  if (r.tutorial) {
    const c = paper(r.tutorial.title), s = sheet("answer", c), host = make("div"); wait.replaceWith(s); if (near) show(s, "auto"); s.append(host);
    TutorialPlayer.create(host, r.tutorial, { paper: c }); host.querySelector(".tut-foot").append(link(text));
    if (!calm) s.classList.add("turning");
  } else {
    const s = sheet(`sorry${r.refused ? " refused" : ""}`, colour); wait.replaceWith(s); s.append(make("p", "reply", r.reply)); if (near) show(s, "auto");
    if (r.suggestions?.length) { const ul = make("ul", "others"); ul.append(...r.suggestions.slice(0, 12).map((t) => tile(t, true))); s.append(ul); }
  }
}

form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
again.onclick = () => show($(".begin"));

// what is typed picks from the wall, as long as the wall is what you are looking at
const SMALL = new Set("a an the my to is it in on of how do i can you me and for with from that isnt not wont".split(" "));
function filter() {
  const words = input.value.toLowerCase().replace(/[^a-z0-9 ]/g, "").split(/\s+/).filter((w) => w.length > 1 && !SMALL.has(w)); let n = 0;
  for (const li of wall.children) { const t = li.textContent.toLowerCase().replace(/[^a-z0-9 ]/g, ""), on = words.every((w) => ` ${t} `.includes(w.length < 4 ? ` ${w} ` : ` ${w}`)); li.hidden = !on; n += on; }
  none.hidden = n > 0; none.textContent = n ? "" : "Not one of the ready ones. Press Show me and ShowMe will work it out.";
}
let later = 0; input.addEventListener("input", () => { clearTimeout(later); later = setTimeout(filter, 120); });

looks.observe($(".begin"));
titles().then((all) => { wall.append(...all.map((t) => tile(t))); filter(); }).catch(() => {});

if (params.get("q")) ask(params.get("q"));
