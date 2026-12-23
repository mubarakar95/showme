// ShowMe chat: ask how to do something; the answer comes back as an animated tutorial (tutorial.js).
import { TutorialPlayer } from "/static/tutorial.js";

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

async function ask(text) {
  text = text.trim();
  if (!text) return;
  input.value = "";
  add("user", text);
  const wait = add("bot", "Working out the steps", "thinking");
  const slow = setTimeout(() => { wait.firstChild.textContent = "This one isn't in the library, so a language model is writing it. That can take a few minutes"; }, 4000);
  wait.scrollIntoView({ behavior: "smooth", block: "end" });
  let r;
  try {
    const res = await fetch("/api/chat", { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ message: text }) });
    r = await res.json();
  } catch (e) {
    r = { reply: "I couldn't reach the server. Is it still running?", suggestions: [] };
  }
  clearTimeout(slow); wait.remove();
  const m = add("bot", r.reply, r.refused ? "refused" : "");
  if (r.tutorial) {
    const host = document.createElement("div"); m.appendChild(host);
    TutorialPlayer.create(host, r.tutorial);
  }
  chips(m, r.suggestions);
  m.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });

fetch("/api/tutorials").then((r) => r.json()).then((items) => {
  chips(document.getElementById("starters"), items.map((t) => t.title));
}).catch(() => {});

if (params.get("q")) ask(params.get("q"));
