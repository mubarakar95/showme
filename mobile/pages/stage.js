// The 3D pictures of the app: it draws and keeps time; every button and word is native.
//   in   { type: "load", tutorial, step, auto, top, cover }, "go" { step }, "play", "pause", "auto" { on }, "picture" { step, p }
//        { type: "table", title, text }     what turns round while an answer is written; again with more text when there is more
//   out  { type: "up" }, "ready" { drawn }, "at" { step, p, playing, done }, "picture" { jpeg }, "on" { name }
import { paper } from "../../web/tut/papers.js";
import { turntable } from "../../web/tut/table.js";
import { TutorialPlayer } from "../../web/tutorial.js";
import { post } from "./post.js";

let player = null, told = "", at = 0, colour = null, tell = null;
const loops = (auto) => { TutorialPlayer.loops = auto ? 2 : Infinity; };      // without auto a step repeats until you say next

const commands = {
  async load({ tutorial, step = 0, auto, top = 0, cover }) {
    loops(auto); colour = paper(tutorial.title);
    player = TutorialPlayer.create(document.getElementById("tut"), tutorial, { paper: colour, bare: true, top });
    await player.ready;
    if (!player.stage) { player = null; post({ type: "ready", drawn: false }); return; }            // only words: the app has those itself
    if (!cover) player.go(step);
    post({ type: "ready", drawn: true });
    requestAnimationFrame(watch);
  },
  table({ title, text }) {
    tell ??= turntable(document.getElementById("table"), paper(title), { things: async () => JSON.parse(document.getElementById("things").textContent), here: () => true, calm: matchMedia("(prefers-reduced-motion: reduce)").matches, named: (name) => post({ type: "on", name }) });
    tell(text);
  },
  go({ step }) { player?.go(step); },
  play() { player?.play(); },
  pause() { player?.pause(); },
  picture({ step, p }) {                                                       // a small one, for the library, as tools/film/pictures.cjs makes them
    if (!player?.stage) return;
    const c = document.createElement("canvas"), x = c.getContext("2d"), s = player.stage, look = { ...s.look }; c.width = 560; c.height = 350;
    Object.assign(s.look, { yaw: 0, tilt: 0, zoom: 1, x: 0, y: -0.05 }); s.draw(step, p); const pic = s.render(560, 350, 1);
    x.fillStyle = colour.bg; x.fillRect(0, 0, 560, 350); x.drawImage(pic, 0, 0, 560, 350);
    const f = x.createLinearGradient(0, 0, 0, 60); f.addColorStop(0, colour.bg); f.addColorStop(1, `${colour.bg}00`); x.fillStyle = f; x.fillRect(0, 0, 560, 60);
    post({ type: "picture", jpeg: c.toDataURL("image/jpeg", 0.78) });
    Object.assign(s.look, look); player.draw();
  },
  auto({ on }) { loops(on); if (player) player.plays = 0; },
};

function watch(now) {
  requestAnimationFrame(watch);
  const { i, p, playing, done } = player, s = `${i} ${playing} ${!!done}`;
  if (player.shown || (s === told && (!playing || now - at < 100))) return;    // the cover has nothing to tell
  told = s; at = now;
  post({ type: "at", step: i, p, playing, done: !!done });
}

window.receive = (m) => commands[m.type]?.(m);
addEventListener("error", (e) => post({ type: "failed", why: String(e.message) }));
post({ type: "up" });
