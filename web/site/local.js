// The homework page without a server: a worker runs the same Python (site/worker.js) and answers like a WebSocket.
"use strict";
window.localSocket = (status) => {
  const s = { readyState: 0, onopen: null, onmessage: null, onclose: null,
    send(m) { if (typeof m === "string") worker.postMessage(m); else worker.postMessage(m, [m.buffer]); } };
  const worker = new Worker(new URL("static/worker.js", document.baseURI), { type: "module" });
  const failed = (why) => { status("The checker couldn't start: " + why, "err"); };
  worker.onerror = (e) => failed(e.message || "is the browser very old?");
  worker.onmessage = ({ data }) => {
    if (data.progress) status(data.progress, "busy");
    else if (data.failed) failed(data.failed);
    else if (data.ready) { s.readyState = 1; s.onopen?.(); }
    else s.onmessage?.({ data: data.reply });
  };
  return s;
};
