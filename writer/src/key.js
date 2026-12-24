// What an answer is kept under: a fingerprint of the model, the prompt and what was asked. The question can't be read from it, and a
// changed prompt or model never gets an old answer. Capitals, spaces and punctuation in a question make no difference.
const plainly = (s) => String(s ?? "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

export async function keyOf(model, { ask, blanks }, prompt) {
  const message = ask === "plan" ? plainly(blanks.message) : "";
  const what = JSON.stringify([model, ask, message ? prompt.replace([...String(blanks.message)].slice(0, 500).join(""), () => message) : prompt]);
  return [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(what)))].map((b) => b.toString(16).padStart(2, "0")).join("");
}
