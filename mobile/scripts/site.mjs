// The phone app for the website, in dist/: npm run site, then python tools/build_site.py site --app mobile/dist
//   SHOWME_BASE   the folder it is served from (/showme/app on GitHub Pages)
// On a phone it fills the screen. On a wide one the same address shows it at the size of a phone, in a frame.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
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

const letters = ["Display", "Text"].map((n) => { const f = fs.readdirSync(out, { recursive: true }).find((x) => new RegExp(`ShowMe-${n}\\.\\w+\\.ttf$`).test(x)); return `@font-face { font-family: "ShowMe ${n}"; src: url(${base}/${f.replaceAll(path.sep, "/")}); }`; }).join("\n  ");
const frame = `<style>
  ${letters}
  html, body { height: auto; } body { overflow: auto; margin: 0; background: #b7dec3; color: #13302c; font: 19px/1.45 "ShowMe Text", system-ui, sans-serif; }
  main { min-height: 100vh; box-sizing: border-box; padding: 24px; display: flex; justify-content: center; align-items: center; gap: 72px; }
  .words { max-width: 400px; } h1 { margin: 0 0 24px; font: 92px/0.86 "ShowMe Display", system-ui, sans-serif; letter-spacing: -0.035em; } p { margin: 0 0 18px; } a { display: inline-block; padding: 15px 26px; border-radius: 99px; background: #13302c; color: #fbfefc; text-decoration: none; }
  iframe { flex: none; width: 390px; height: min(812px, calc(100vh - 68px)); border: 10px solid #13302c; border-radius: 52px; background: #e9f3ef; }
  @media (max-width: 900px) { main { flex-direction: column; gap: 28px; } }
</style>
<main><div class="words"><h1>ShowMe on a phone</h1><p>This is the app for iPhone and Android, running in your browser. Tap through it with the mouse, or open this address on a phone.</p>
<p><a href="${home}">Back to the website</a></p></div><iframe title="The ShowMe app" allow="camera; autoplay"></iframe></main>`;

const file = path.join(out, "index.html"), html = fs.readFileSync(file, "utf8"), start = html.match(/<script src="([^"]+)" defer><\/script>/);
if (!start) throw new Error("index.html: the app's script is gone");
// It can be put on a home screen, and then opens like any other app, also without the internet (sw.js).
const icons = [["icon-192.png", 192], ["icon-512.png", 512]];
fs.copyFileSync(path.join(here, "assets/site/icon-192.png"), path.join(out, "icon-192.png"));
fs.copyFileSync(path.join(here, "assets/site/icon-512.png"), path.join(out, "icon-512.png"));
fs.writeFileSync(path.join(out, "manifest.webmanifest"), JSON.stringify({
  id: `${base}/`, name: "ShowMe", short_name: "ShowMe", description: "Ask how, and watch it done.", start_url: `${base}/`, scope: `${base}/`, display: "standalone", orientation: "portrait", background_color: "#e9f3ef",
  theme_color: "#e9f3ef", icons: icons.map(([src, n]) => ({ src, sizes: `${n}x${n}`, type: "image/png", purpose: "any" })),
}));
const used = /\/(ShowMe-\w+|Caveat_700Bold|Ionicons)\.\w+\.ttf$|\/_expo\/.*\.js$|\/pages\/stage\.\w+\.html$|\/jobs\/.*\.webp$/;
const files = fs.readdirSync(out, { recursive: true }).map((f) => `/${f.replaceAll(path.sep, "/")}`).filter((f) => used.test(f)).sort();
if (!["stage.", "Ionicons", "entry-", "Caveat", "ShowMe-Display", "jobs/"].every((n) => files.some((f) => f.includes(n)))) throw new Error("sw.js: a file the app needs isn't among those kept");

const page = html.replace("</head>", () => `<link rel="manifest" href="${base}/manifest.webmanifest"><link rel="apple-touch-icon" href="${base}/icon-192.png"><meta name="theme-color" content="#e9f3ef"><meta name="apple-mobile-web-app-capable" content="yes">
<meta name="description" content="Ask how, and watch it done: the ShowMe app for iPhone and Android, in your browser."></head>`).replace(start[0], () => `<script>
  const wide = self === top && innerWidth >= 700 && (innerHeight >= 500 || matchMedia("(hover: hover)").matches);      // a phone on its side is still a phone
  if (!location.pathname.startsWith(${JSON.stringify(base)})) location.replace(${JSON.stringify(home)});      // as 404.html it answers for the whole website
  else if (wide) { document.body.innerHTML = ${JSON.stringify(frame).replaceAll("</", "<\\/")}; document.querySelector("iframe").src = location.href; }
  else document.body.append(Object.assign(document.createElement("script"), { src: ${JSON.stringify(start[1])} }));
  if (!wide && "serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register(${JSON.stringify(`${base}/sw.js`)}).catch(() => {}));
</script>`);
const version = createHash("sha256").update(files.join() + page).digest("hex").slice(0, 12), sw = fs.readFileSync(path.join(here, "scripts/sw.js"), "utf8");
fs.writeFileSync(path.join(out, "sw.js"), sw.replace('const FILES = [], VERSION = "";', () => `const FILES = ${JSON.stringify([`${base}/`, ...files.map((f) => base + f)])}, VERSION = "${version}";`));
for (const f of ["index.html", "404.html"]) fs.writeFileSync(path.join(out, f), page);
console.log(`dist/ for ${base}`);
