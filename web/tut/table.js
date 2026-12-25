// What stands on the table while an answer is written: the ready-made things that are spoken of turn round, one after another, or a paper plane
// flies when there are none. The website's chat and the phone app show it.
import { spoken } from "./find.js";

/** ``things``: gives the ready-made ones. ``named(name)``: what is on now. ``here()``: false once its page is gone.
 *  Gives a function that is told the words to take the things from. */
export function turntable(canvas, colour, { things, named, here, calm = false }) {
  let list = [], show = null, plane = null, k = -1, since = 0, yaw = -30, was = performance.now(), all = null;
  const next = async () => { const { Show } = await import("./show.js"); show ??= await Show.create(colour); k = (k + 1) % list.length; show.set(list[k].name, list[k].build); named(list[k].name); since = 0; };
  const draw = (now) => {
    if (!here()) { show?.clear(); return; } const dt = Math.min(0.1, (now - was) / 1000), w = canvas.clientWidth, h = canvas.clientHeight; was = now; requestAnimationFrame(draw); if (!w || document.hidden || scrollY > innerHeight) return;
    since += dt; if (!calm) yaw += dt * 34; if (list.length > 1 && since > 4.2) { since = -9; next(); }
    const dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(1.6e6 / (w * h))), pop = calm ? 1 : 1 - 0.3 * Math.pow(1 - Math.min(1, Math.max(0, since < 0 ? 1 : since) / 0.6), 3), pic = show?.g ? show.draw(w, h, dpr, { yaw, tilt: show.flat ? 40 : 17, zoom: 0.92 * pop, apart: calm ? 0 : 0.5 * Math.max(0, Math.sin((Math.min(4.2, Math.max(0, since)) / 4.2) * Math.PI)) }) : plane?.draw(calm ? 0 : dt, w, h, dpr);
    if (!pic) return; canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); canvas.getContext("2d").drawImage(pic, 0, 0, canvas.width, canvas.height);
  };
  requestAnimationFrame(draw);
  return async (text) => {
    try {
      all ??= await things(); if (!here()) return; const said = spoken(all, text).slice(0, 8), fresh = said.filter((t) => !list.includes(t)); if (fresh.length) { const first = !list.length; list = said; if (first) await next(); else k = -1; }
      if (!list.length && !plane) plane = await (await import("./round.js")).Round.create(colour, 1.5);
    } catch { /* no WebGL: the words are enough */ }
  };
}
