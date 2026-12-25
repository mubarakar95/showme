// Serves the ShowMe website, and lets it ask a language model without a key in the page. It isn't a door to the model for everyone: a
// caller names one of four prompts (prompts.json, made from server/showme/planner.py) and fills in its blanks, nothing else.
//   POST {"ask": "plan", "blanks": {"message": "my zip is stuck"}}  ->  {"text": "{\"title\": ..."}   or   {"error": "day"}
// An answer is kept for two weeks (ledger.js), so a link to a tutorial that many people open is written once. GET /api/status says how it goes.
import { keyOf } from "./key.js";
import prompts from "./prompts.json" with { type: "json" };

const { asks, hazards } = prompts, LOCAL = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/;      // the phone app's own pages are at https://localhost

/** The prompt for what was asked; planner.filled() does the same. */
export function filled({ ask, blanks, again }) {
  const a = asks[ask];
  return a.prompt.replace(/<<(\w+)>>/g, (_, k) => [...String(blanks?.[k] ?? "")].slice(0, a.longest[k]).join("")) + (again === true ? a.again : "");
}

/** The model's answer as text. Not every model takes a schema, so one that won't is asked for plain JSON: the page checks it all anyway. */
let way = 0;
async function think(env, prompt, { schema, tokens }) {
  const ways = [{ response_format: { type: "json_schema", json_schema: { name: "answer", schema } } }, { response_format: { type: "json_object" } }, {}];
  for (let i = way; ; i++) {
    try {
      const out = await env.AI.run(env.MODEL, { messages: [{ role: "user", content: prompt }], max_completion_tokens: tokens, temperature: 0.3,
        chat_template_kwargs: { enable_thinking: false }, ...ways[i] });
      const text = out.choices?.[0]?.message?.content ?? out.response;
      way = i;
      return typeof text === "string" ? text : JSON.stringify(text ?? null);
    } catch (e) {
      const why = String(e?.message ?? e);
      console.warn(`way ${i}: ${why}`);
      if (/free allocation|\b3036\b/i.test(why)) throw new Error("day");              // used up until midnight UTC
      if (/capacity|too many|rate limit|timed? ?out|\b(3040|3007|3008)\b/i.test(why) || i === ways.length - 1) throw new Error("busy");
    }
  }
}

/** Is it all there? An answer that broke off isn't kept: it will be asked for again. */
const whole = (text) => { try { return typeof JSON.parse(text.slice(text.indexOf("{"), text.lastIndexOf("}") + 1)) === "object"; } catch { return false; } };

/** Safari plays a film only when it can ask for a part of it, and the plain files are only given out whole. */
async function film(request, whole) {
  if (!new URL(request.url).pathname.endsWith(".mp4") || !whole.ok) return whole;
  const headers = new Headers(whole.headers), asked = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range") ?? ""); headers.set("accept-ranges", "bytes");
  if (request.method !== "GET" || whole.status !== 200 || !asked || !(asked[1] || asked[2])) return new Response(whole.body, { status: whole.status, headers });
  const all = await whole.arrayBuffer(), size = all.byteLength, last = !asked[1];                                  // "-500" is the last 500
  const a = last ? Math.max(0, size - asked[2]) : +asked[1], z = last || !asked[2] ? size - 1 : Math.min(+asked[2], size - 1);
  headers.delete("content-length"); headers.set("content-range", a > z ? `bytes */${size}` : `bytes ${a}-${z}/${size}`);
  return a > z ? new Response(null, { status: 416, headers }) : new Response(all.slice(a, z + 1), { status: 206, headers });
}

export default {
  async fetch(request, env, ctx) {
    const from = request.headers.get("origin"), known = !from || from === new URL(request.url).origin || LOCAL.test(from) || env.SITES.split(/\s+/).includes(from);
    const headers = { "access-control-allow-origin": known && from ? from : "null", "access-control-allow-headers": "content-type", "access-control-max-age": "86400", vary: "origin" };
    const say = (body, status = 200) => Response.json(body, { status, headers });
    const ledger = env.LEDGER?.get(env.LEDGER.idFromName("one"));                   // without it everything still works, only nothing is kept
    const note = (what, ms) => ledger && ctx?.waitUntil(ledger.note(q.ask, what, ms).catch((e) => console.warn("ledger", e)));
    if (request.method === "GET" && new URL(request.url).pathname === "/api/status") {
      const days = await ledger?.days().catch(() => null);
      return Response.json({ up: true, model: env.MODEL, days: days ?? [] }, { headers: { ...headers, "cache-control": "public, max-age=30" } });
    }
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });
    if (request.method !== "POST") return film(request, await env.ASSETS.fetch(request));
    if (!known) return say({ error: "site" }, 403);
    let q;
    try {
      const body = await request.text();
      q = body.length < 30000 ? JSON.parse(body) : null;
    } catch { /* not JSON */ }
    if (!q || !Object.hasOwn(asks, q.ask) || typeof q.blanks !== "object") return say({ error: "ask" }, 400);
    if (q.ask === "plan") {
      const message = String(q.blanks?.message ?? "").toLowerCase();
      if (!message.trim() || hazards.some((p) => new RegExp(p).test(message))) return say({ error: "ask" }, 400);      // the page refuses these itself
    }
    const who = request.headers.get("cf-connecting-ip") ?? "local", start = Date.now();
    if (!(await env.ASKS?.limit({ key: who }) ?? { success: true }).success) return say({ error: "minute" }, 429);
    const key = await keyOf(env.MODEL, q, filled(q)), had = await ledger?.find(key).catch(() => null);
    if (had) { note("kept"); return say({ text: had }); }
    if (q.ask === "plan" && !(await env.QUESTIONS?.limit({ key: who }) ?? { success: true }).success) return say({ error: "minute" }, 429);
    try {
      const text = await think(env, filled(q), asks[q.ask]);
      if (ledger && whole(text)) ctx?.waitUntil(ledger.keep(key, text).catch((e) => console.warn("ledger", e)));
      note("written", Date.now() - start);
      return say({ text });
    } catch (e) {
      note(e.message);
      return say({ error: e.message }, e.message === "day" ? 429 : 503);
    }
  },
};
