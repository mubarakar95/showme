// The maths page's two questions to the server. The website has no server and answers them itself: site/maths-api.js.
export const library = () => fetch("/api/maths/topics").then((r) => r.json());
export const ask = (question) => fetch("/api/maths", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ question }) }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
