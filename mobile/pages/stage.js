// The 3D scene of one tutorial, driven by the app: it draws and keeps time; every button and word is native.
//   in   { type: "load", tutorial, step, auto }, "go" { step }, "play", "pause", "auto" { on }, "picture" { step, p }
//   out  { type: "up" }, "ready" { drawn }, "at" { step, p, playing, done }, "picture" { jpeg }
import { TutorialPlayer } from "../../web/tutorial.js";
import { post } from "./post.js";

let player = null, told = "", at = 0;
const loops = (auto) => { TutorialPlayer.loops = auto ? 2 : Infinity; };      // without auto a step repeats until you say next

const commands = {
  async load({ tutorial, step = 0, auto }) {
    loops(auto);
    player = TutorialPlayer.create(document.getElementById("tut"), tutorial);
    player.pause();
    await player.ready;
    if (!player.stage) { player = null; post({ type: "ready", drawn: false }); return; }            // only words: the app has those itself
    player.go(step);
    post({ type: "ready", drawn: true });
    requestAnimationFrame(watch);
  },
  go({ step }) { player?.go(step); },
  play() { player?.play(); },
  pause() { player?.pause(); },
  picture({ step, p }) {                                                       // a small one, for the library
    if (!player?.stage) return;
    const c = document.createElement("canvas"); c.width = 480; c.height = 300;
    player.stage.draw(step, p); c.getContext("2d").drawImage(player.stage.render(480, 300, 1), 0, 0, 480, 300);
    post({ type: "picture", jpeg: c.toDataURL("image/jpeg", 0.72) });
    player.draw();
  },
  moment({ p }) { player.p = p; player.draw(); },                              // one still picture (scripts/posters.cjs)
  auto({ on }) { loops(on); if (player) player.plays = 0; },
};

function watch(now) {
  requestAnimationFrame(watch);
  const { i, p, playing, done } = player, s = `${i} ${playing} ${!!done}`;
  if (s === told && (!playing || now - at < 100)) return;
  told = s; at = now;
  post({ type: "at", step: i, p, playing, done: !!done });
}

window.receive = (m) => commands[m.type]?.(m);
addEventListener("error", (e) => post({ type: "failed", why: String(e.message) }));
post({ type: "up" });
