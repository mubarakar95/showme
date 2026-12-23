// The film, scene by scene. Each scene has a length in seconds, setup(), and at(t), which puts everything where it belongs
// at that moment. The app in the frame is the real one, driven by record.cjs on a clock that only moves between pictures.
import { desk } from "./desk.js";

const $ = (s) => document.querySelector(s);
const ease = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
const sleep = (ms) => new Promise((r) => window.real.setTimeout(r, ms));
const until = async (f) => { for (let i = 0; i < 600; i++) { try { const v = f(); if (v) return v; } catch { /* not there yet */ } await sleep(50); } throw new Error("waited too long: " + f); };

// words on the left: [from, to, html]
function words(list) {
  $("#words").innerHTML = list.map(([, , html]) => `<div class="line">${html}</div>`).join("");
  const els = [...document.querySelectorAll(".line")];
  return (t) => els.forEach((e, i) => {
    const [a, b] = list[i], k = ease((t - a) / 0.45), out = ease((t - b) / 0.3);
    e.style.opacity = k * (1 - out); e.style.transform = `translateY(calc(-50% + ${(1 - k) * 18}px))`;
  });
}
const app = async (path, css) => {
  const f = document.createElement("iframe"); f.src = path; $("#screen").replaceChildren(f);
  await new Promise((r) => { f.onload = r; });
  const s = f.contentDocument.createElement("style"); s.textContent = css; f.contentDocument.head.appendChild(s);
  return f.contentWindow;
};
const rows = (cls, title, list, starts) => ({
  setup() { $("#wide").className = cls; $("#wide").innerHTML = `<h1>${title}</h1><div class="rows">${list.map(([a, b]) => `<div class="row"><b>${a}</b><span>${b}</span></div>`).join("")}</div>`; },
  at(t) { document.querySelectorAll(".row").forEach((r, i) => { const k = ease((t - starts[i]) / 0.5); r.style.opacity = k; r.style.transform = `translateY(${(1 - k) * 16}px)`; }); },
});

// ---- the tutorials: the real chat page and player
const CHAT = `#top{display:none} #log{width:1180px;padding:26px 20px 0} .intro,.tut-head,.tut-safety,.tut-controls,.tut-foot{display:none!important}
  .msg.bot{padding:0;border:0;background:none} .msg.bot>p{display:none} .msg.user{font-size:30px;padding:16px 26px;border-radius:26px 26px 6px 26px;max-width:none}
  .tut{margin:0;border-radius:20px} .tut-stage svg{font-size:20px} .tut-caption{padding:26px 34px 30px;min-height:190px} .tut-n{font-size:19px;color:#7c98ff} .tut-say{font-size:36px;line-height:1.25} .tut-tip{font-size:24px}
  #ask{bottom:auto;top:490px;background:none;padding:0 40px} #q{font-size:28px;padding:22px 30px;width:900px;border-radius:20px} #send{font-size:26px;padding:0 34px;border-radius:20px}`;

function tutorial(cuts, list, ask) {          // cuts: [from, step, p0, p1, length]
  let w, player, say, shown = -1;
  const TALK = ask ? 3.4 : 0;
  return {
    length: TALK + cuts.reduce((s, c) => s + c[3], 0),
    async setup() {
      say = words(list); w = await app("/chat", CHAT);
      if (!ask) { w.document.querySelector("#ask").style.display = "none"; await this.open(cuts.title); }
    },
    async open(q) {
      const i = w.document.querySelector("#q"); i.value = q; w.document.querySelector("#ask").requestSubmit();
      const { TutorialPlayer } = await w.eval('import("/static/tutorial.js")');
      player = await until(() => TutorialPlayer.players.at(-1)); await player.ready; player.pause();
      w.document.querySelector("#ask").style.display = "none"; w.document.body.style.overflow = "hidden";
      if (!ask) { w.document.querySelector(".msg.user").style.display = "none"; w.document.querySelector("#log").style.paddingTop = "110px"; }
    },
    async at(t) {
      say(t);
      if (t < TALK) {
        const text = ask.slice(0, Math.round(ask.length * Math.min(1, Math.max(0, (t - 0.7) / 1.7))));
        if (!player) w.document.querySelector("#q").value = text;
        return;
      }
      if (!player) await this.open(ask);
      let s = t - TALK, k = 0;
      while (k < cuts.length - 1 && s >= cuts[k][3]) s -= cuts[k++][3];
      const [step, a, b, len] = cuts[k];
      if (k !== shown) { shown = k; player.go(step); }
      player.p = a + (b - a) * Math.min(1, s / len); player.draw();
      const el = w.document.querySelector(".tut"); w.document.scrollingElement.scrollTop = 0;
      if (ask) el.style.transform = `translateY(${(1 - ease((t - TALK) / 0.5)) * 40}px)`;
    },
  };
}
const titled = (title, cuts) => Object.assign(cuts, { title });

export const scenes = {
  // ---- the homework page, on a camera that looks at a desk
  homework: (() => {
    let w, view, say;
    return {
      length: 19.5,
      async setup() {
        say = words([
          [0.3, 4.6, `<h1>Most AI tells you what to do.</h1>`],
          [4.9, 12, `<h1>This one <em>draws</em> it on your page.</h1><p>It reads your handwriting, checks each line of algebra, and circles the first wrong one. Ask for more, and it writes the right line beside it.</p>`],
          [12.3, 99, `<h1>Move the paper, and the drawing stays on it.</h1><p>The page is found again in every frame.</p>`],
        ]);
        view = await desk($("#cam"));
        await view.draw(0);
        const stream = $("#cam").captureStream(0); window.camera = { stream, next: () => stream.getVideoTracks()[0].requestFrame() };
        w = await app("/", `#bar{left:28px;right:28px;bottom:26px;padding:18px 24px} #say{font-size:21px} #status{font-size:21px} .seg button{font-size:18px} .toggle,#pad-tools{display:none!important}`);
        w.navigator.mediaDevices.getUserMedia = async () => stream;
        w.document.querySelector("#start-btn").click();
        const v = w.document.querySelector("#video");
        for (let i = 0; i < 100 && !v.videoWidth; i++) { window.camera.next(); await sleep(50); }
        w.document.querySelector('[data-hint="0"]').click(); w.showme = false;
      },
      async at(t) {
        say(t); await view.draw(t);
        if (t >= 8.2 && !w.showme) { w.showme = true; const v = w.eval("lastVersion"); w.document.querySelector('[data-hint="2"]').click(); await until(() => w.eval("lastVersion") !== v); }
        const v = w.document.querySelector("#video"), shown = new Promise((r) => v.requestVideoFrameCallback(r));
        window.camera.next(); await Promise.race([shown, sleep(1500)]);
      },
      // the answer to a frame has to be there before the next picture, as it is when the app runs live
      settled: () => until(() => !w.eval("inFlight")),
    };
  })(),

  tap: tutorial([[4, 0.12, 0.95, 4], [5, 0.12, 0.95, 3.6], [6, 0.12, 0.95, 4.8]], [
    [0.2, 3.3, `<h1>Or ask how to do a job.</h1>`],
    [3.9, 99, `<h1>Hands act out every step in 3D.</h1><p>What a step does stays done: the cap and the screw are still lying there two steps later.</p>`],
  ], "My tap is dripping"),
  pancake: tutorial(titled("Make pancakes", [[8, 0.1, 0.97, 4.6]]), [[0, 99, `<h1>27 jobs, from pancakes&nbsp;…</h1>`]]),
  laces: tutorial(titled("Tie your shoelaces", [[5, 0.15, 0.97, 3.2], [6, 0.08, 0.97, 4.2]]), [[0, 99, `<h1>… to shoelaces.</h1><p>The knots are exact. Code follows each lace and proves it ends as the right knot, not the granny that comes undone.</p>`]]),

  // ---- the phone app
  phone: {
    length: 6,
    setup() {
      this.say = words([[0.1, 99, `<h1>There is a phone app too.</h1><p>React Native, for iPhone and Android. No account and no server.</p>`]]);
      $("#screen").innerHTML = `<div class="phones">${["library", "tutorial", "photo"].map((n) => `<img src="/film/shots/${n}.png">`).join("")}</div>`;
      return Promise.all([...document.images].map((i) => i.decode()));
    },
    at(t) {
      this.say(t);
      [...document.images].forEach((e, i) => { const k = ease((t - 0.2 - i * 0.28) / 0.7); e.style.opacity = k; e.style.left = `${-6 + i * 404}px`; e.style.top = `${206 + (1 - k) * 70}px`; });
    },
  },

  // ---- what is underneath, what was measured
  how: { length: 9, ...rows("how", "What is underneath", [
    ["Its own reader", "A handwriting model of 1.2 million parameters, trained on an ordinary CPU. About 1.5 ms a line."],
    ["Exact algebra", "A computer algebra system checks each line. No language model guesses."],
    ["Two speeds", "Finding the page takes 3 to 5 ms, every frame. Reading runs only when there is new ink."],
  ], [0.5, 2.5, 4.5]) },
  results: { length: 12, ...rows("", "Measured, including what doesn’t work yet", [
    ["99.5%", "right verdict on 200 test pages, generated from real handwritten letters"],
    ["9.5% <i>→</i> 57%", "of lines read exactly on one student’s photos, for problems it had never seen, after learning from 10 of their photos"],
    ["1 <i>→</i> 11 of 40", "steps recognised in real cooking video, which is the hard part and isn’t solved"],
  ], [0.5, 3, 6]) },
  end: {
    length: 4.5,
    setup() { $("#wide").className = "end"; $("#wide").innerHTML = `<div class="brand">Show<span>Me</span></div><p>github.com/mubarakar95/showme</p>`; },
    at(t) { $("#wide").style.opacity = ease(t / 0.6); },
  },
};
