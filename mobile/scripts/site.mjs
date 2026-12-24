// The phone app for the website, in dist/: npm run site, then python tools/build_site.py site --app mobile/dist
//   SHOWME_BASE   the folder it is served from (/showme/app on GitHub Pages)
// On a phone it fills the screen. On a wide one the same address shows it at the size of a phone, in a frame.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const here = path.resolve(import.meta.dirname, ".."), out = path.join(here, "dist"), base = process.env.SHOWME_BASE ?? "/showme/app", home = path.posix.dirname(base).replace(/\/?$/, "/");
fs.rmSync(out, { recursive: true, force: true });
execFileSync("npx", ["expo", "export", "--platform", "web", "--output-dir", out], { cwd: here, stdio: "inherit", env: { ...process.env, SHOWME_BASE: base, CI: "1" } });

// Cloudflare redirects an address with an @ in it to itself, for ever, so the fonts' folders (@expo, @expo-google-fonts) lose theirs.
const packages = path.join(out, "assets/node_modules"), js = fs.readdirSync(out, { recursive: true }).filter((f) => f.endsWith(".js")).map((f) => path.join(out, f));
for (const d of fs.readdirSync(packages).filter((n) => n.startsWith("@"))) fs.renameSync(path.join(packages, d), path.join(packages, d.slice(1)));
let moved = 0;
for (const f of js) fs.writeFileSync(f, fs.readFileSync(f, "utf8").replaceAll("/assets/node_modules/@", () => (moved++, "/assets/node_modules/")));
if (!moved) throw new Error("the fonts' addresses aren't where they were");

const frame = `<style>
  html, body { height: auto; } body { overflow: auto; margin: 0; background: #0b0d12; color: #eef0f6; font: 17px/1.55 Inter, system-ui, sans-serif; }
  main { min-height: 100vh; box-sizing: border-box; padding: 24px; display: flex; justify-content: center; align-items: center; gap: 72px; }
  .words { max-width: 340px; } h1 { margin: 0 0 14px; font-size: 40px; line-height: 1.08; letter-spacing: -0.03em; } p { margin: 0 0 18px; color: #b9c1d1; } a { color: #a9bbff; }
  iframe { flex: none; width: 390px; height: min(812px, calc(100vh - 68px)); border: 10px solid #23283a; border-radius: 46px; background: #f3f5fa; }
  @media (max-width: 900px) { main { flex-direction: column; gap: 28px; } }
</style>
<main><div class="words"><h1>ShowMe on a phone</h1><p>This is the app for iPhone and Android, running in your browser. Tap through it with the mouse, or open this address on a phone.</p>
<p><a href="${home}">Back to the website</a></p></div><iframe title="The ShowMe app" allow="camera; autoplay"></iframe></main>`;

const file = path.join(out, "index.html"), html = fs.readFileSync(file, "utf8"), start = html.match(/<script src="([^"]+)" defer><\/script>/);
if (!start) throw new Error("index.html: the app's script is gone");
const page = html.replace(start[0], () => `<script>
  const wide = self === top && innerWidth >= 700;
  if (!location.pathname.startsWith(${JSON.stringify(base)})) location.replace(${JSON.stringify(home)});      // as 404.html it answers for the whole website
  else if (wide) { document.body.innerHTML = ${JSON.stringify(frame).replaceAll("</", "<\\/")}; document.querySelector("iframe").src = location.href; }
  else document.body.append(Object.assign(document.createElement("script"), { src: ${JSON.stringify(start[1])} }));
</script>`);
for (const f of ["index.html", "404.html"]) fs.writeFileSync(path.join(out, f), page);
console.log(`dist/ for ${base}`);
