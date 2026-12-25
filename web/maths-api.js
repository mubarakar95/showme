// The maths page's questions to the server, and those of the lectures page. The website has no server and answers them itself: site/maths-api.js.
export const library = () => fetch("/api/maths/topics").then((r) => r.json());
const got = (r) => { if (!r.ok) throw new Error(r.status); return r.json(); };
export const lectures = () => fetch("/api/maths/lectures").then(got);
export const lecture = (id) => fetch(`/api/maths/lectures/${encodeURIComponent(id)}`).then(got);
export const ask = (question) => fetch("/api/maths", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ question }) }).then(got);
