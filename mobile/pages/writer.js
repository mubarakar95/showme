// Writes a tutorial the library doesn't have: the website's worker (web/site/planner.js) with its Python packed in. Only the
// language model is somewhere else.
//   in   { type: "write", message, writer }
//   out  { type: "up" }, "progress" { title, steps, built, of }, "written" { reply }, "trouble" { why }
import { start } from "./packed.js";
import { post } from "./post.js";

const worker = start();
worker.onerror = () => post({ type: "trouble", why: "failed" });
worker.onmessage = ({ data }) => post(data.progress ? { type: "progress", ...data.progress } : data.reply ? { type: "written", reply: data.reply } : { type: "trouble", why: data.trouble });

window.receive = ({ type, message, writer }) => { if (type === "write") worker.postMessage({ message, writer }); };
post({ type: "up" });
