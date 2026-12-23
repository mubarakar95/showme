// The chat's two questions to the server. The website has no server and answers them itself: site/api.js.
export const titles = () => fetch("/api/tutorials").then((r) => r.json()).then((all) => all.map((t) => t.title));
export const chat = (message) => fetch("/api/chat", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ message }) }).then((r) => r.json());
