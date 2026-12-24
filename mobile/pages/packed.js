// What scripts/sync.mjs packed into a page: a worker of the website, and the files it reads.
export const bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const url = (what, type) => URL.createObjectURL(new Blob([what], { type }));

export function start() {
  const { worker, ...packed } = window.PACKED;
  const files = Object.fromEntries(Object.entries(packed).map(([f, s]) => [f, url(bytes(s), "application/octet-stream")]));
  return new Worker(url(`const FILES = ${JSON.stringify(files)};\n${worker}`, "text/javascript"), { type: "module" });
}
