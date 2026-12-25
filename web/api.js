// The chat's two questions to the server. The website has no server and answers them itself: site/api.js.
export const titles = () => fetch("/api/tutorials").then((r) => r.json()).then((all) => all.map((t) => t.title));
/** Its picture, on its own colour. */
export const picture = (title) => `/static/site/jobs/${title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}.webp`;
/** The ready-made things to look at during the wait: only the website has them as a file (things.json). */
export const things = async () => [];
export const chat = (message) => fetch("/api/chat", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ message }) }).then((r) => r.json());
