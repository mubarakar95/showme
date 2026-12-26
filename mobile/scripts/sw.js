// Lets the app on the website open and play its ready tutorials without the internet. scripts/site.mjs fills in the next line.
const FILES = [], VERSION = "";
const KEPT = "showme-" + VERSION, CDN = "showme-cdn", base = new URL("./", self.location).pathname, home = base;

self.addEventListener("install", (e) => e.waitUntil(caches.open(KEPT).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(
  caches.keys().then((all) => Promise.all(all.filter((k) => k.startsWith("showme-") && k !== KEPT && k !== CDN).map((k) => caches.delete(k)))).then(() => self.clients.claim()),
));

/** What is kept, or else what is fetched, which is then kept. The names of these files change with what is in them. */
async function kept(request, where) {
  const c = await caches.open(where), had = await c.match(request);
  if (had) return had;
  const r = await fetch(request);
  if (r.ok) c.put(request, r.clone()).catch(() => {});                              // no room left: it still works
  return r;
}

self.addEventListener("fetch", (e) => {
  const { request } = e, url = new URL(request.url);
  if (request.method !== "GET") return;                                             // a question to the language model
  if (request.mode === "navigate") {
    if (url.pathname.startsWith(base)) e.respondWith(fetch(request).then((r) => (r.ok ? r : caches.match(home).then((h) => h ?? r)), () => caches.match(home)));
  } else if (url.host === "cdn.jsdelivr.net") e.respondWith(kept(request, CDN));    // Python and ONNX Runtime, by version
  else if (url.origin === self.location.origin && /\/(_expo|assets)\//.test(url.pathname) && url.pathname.startsWith(base)) e.respondWith(kept(request, KEPT));
});
