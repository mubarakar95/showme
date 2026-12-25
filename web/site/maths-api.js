// The maths and lectures pages without a server: the topics are packed with the site, and a typed problem is worked out by the same Python in a worker.
const got = (r) => { if (!r.ok) throw new Error(r.status); return r.json(); };
export const library = () => fetch(new URL("./maths.json", import.meta.url)).then(got);
export const lectures = () => fetch(new URL("./lectures/index.json", import.meta.url)).then(got);
export const lecture = (id) => fetch(new URL(`./lectures/${encodeURIComponent(id)}.json`, import.meta.url)).then(got);

const LIMIT = 20000, SLOW = "That one takes too long to work out exactly. Try a simpler one, or one part of it.";
let worker, last = 0;
export function ask(question, tell = () => {}) {
  worker ??= new Worker(new URL("./maths-worker.js", import.meta.url), { type: "module" });
  const mine = worker, id = ++last;
  return new Promise((done, failed) => {
    let clock;
    const stop = () => { mine.terminate(); if (worker === mine) worker = null; };               // the only way to end a long calculation
    const hear = ({ data }) => {
      if (data.progress) tell(data.progress);
      else if (data.failed) { stop(); failed(new Error(data.failed)); }
      else if (data.id !== id) return;
      else if (data.started) { tell("Working it out…"); clock = setTimeout(() => { stop(); done({ say: SLOW, work: null, topics: [] }); }, LIMIT); }
      else { clearTimeout(clock); mine.removeEventListener("message", hear); done(JSON.parse(data.reply)); }
    };
    mine.addEventListener("message", hear);
    mine.addEventListener("error", (e) => { stop(); failed(e); });
    mine.postMessage({ id, question });
  });
}
