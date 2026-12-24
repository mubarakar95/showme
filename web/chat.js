// ShowMe chat: ask how to do something; the answer comes back as an animated tutorial (tutorial.js).
import { chat, titles } from "./api.js";
import { TutorialPlayer } from "./tutorial.js";

const log = document.getElementById("log"), form = document.getElementById("ask"), input = document.getElementById("q");
const params = new URLSearchParams(location.search);
if (params.get("loops")) TutorialPlayer.loops = Math.max(1, Number(params.get("loops")) || 2);

function add(who, text, cls = "") {
  const m = document.createElement("div");
  m.className = `msg ${who} ${cls}`.trim();
  const p = document.createElement("p"); p.textContent = text; m.appendChild(p);
  log.appendChild(m);
  return m;
}

function chips(host, titles) {
  if (!titles || !titles.length) return;
  const box = document.createElement("div"); box.className = "chips";
  for (const t of titles) {
    const b = document.createElement("button"); b.className = "chip"; b.type = "button"; b.textContent = t;
    b.onclick = () => ask(t); box.appendChild(b);
  }
  host.appendChild(box);
}

const NEW = "This one isn't in the library, so a language model is writing it";

/** The steps, to read while they are being drawn. */
function draft({ title, steps }) {
  const box = document.createElement("div"), h = document.createElement("h3"), ol = document.createElement("ol");
  box.className = "draft"; h.textContent = title;
  for (const s of steps) { const li = document.createElement("li"); li.textContent = s; ol.appendChild(li); }
  box.append(h, ol);
  return box;
}

/** Copies an address that opens this answer. On the website what was written is kept for two weeks, so it opens without waiting. */
function link(text) {
  const b = document.createElement("button"), url = Object.assign(new URL(location.href), { search: "", hash: "" });
  url.searchParams.set("q", text);
  b.className = "chip share"; b.type = "button"; b.textContent = "Copy link to this";
  b.onclick = async () => {
    try { await navigator.clipboard.writeText(url.href); b.textContent = "Link copied"; } catch { prompt("Copy this link:", url.href); }
    setTimeout(() => { b.textContent = "Copy link to this"; }, 2500);
  };
  return b;
}

async function ask(text) {
  text = text.trim();
  if (!text) return;
  input.value = "";
  add("user", text);
  const wait = add("bot", "Working out the steps", "thinking");
  const slow = setTimeout(() => { wait.firstChild.textContent = `${NEW}. That can take a few minutes`; }, 4000);
  const tell = (t) => {                                     // how far it is (the website says so, the server doesn't)
    clearTimeout(slow);
    wait.firstChild.textContent = t.of === undefined ? NEW : t.built < t.of ? `Drawing it, ${t.built} of ${t.of} ${t.of > 1 ? "things" : "thing"} done` : "Setting the scene";
    if (t.steps) wait.appendChild(draft(t));
  };
  wait.scrollIntoView({ behavior: "smooth", block: "end" });
  let r;
  try {
    r = await chat(text, tell);
  } catch (e) {
    r = { reply: "I couldn't reach the server. Is it still running?", suggestions: [] };
  }
  clearTimeout(slow); wait.remove();
  const m = add("bot", r.reply, r.refused ? "refused" : "");
  if (r.tutorial) {
    const host = document.createElement("div"); m.appendChild(host);
    TutorialPlayer.create(host, r.tutorial);
    m.appendChild(link(text));
  }
  chips(m, r.suggestions);
  m.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });

titles().then((all) => chips(document.getElementById("starters"), all)).catch(() => {});

if (params.get("q")) ask(params.get("q"));
