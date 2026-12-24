# The website online, and the writer that answers any question

This worker serves [the website](https://showme-writer.mubarakar95.workers.dev/), with the phone app in it at `/app/`. Pages are plain files; only a question runs any code.

The 59 ready tutorials of the website and the phone app need no server. For anything else they ask this small worker, which passes the question to a
language model on [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai/). There is no key to keep, and the free plan can't
send a bill: it has 10,000 units a day, and when they are gone the website says so until midnight UTC.

## Put it online

1. Sign in at [dash.cloudflare.com](https://dash.cloudflare.com) (free, no card).
2. **Workers & Pages** > **Create application** > **GitHub**, and choose your copy of this repository.
3. Open the build settings and set **Root directory** to `writer`. Leave the rest, and keep the name `showme-writer`.
4. **Save and Deploy**. It gets an address like `https://showme-writer.<your name>.workers.dev`.
5. Put that address in `WRITER` in `tools/build_site.py` and push. If another website should be able to ask too, add it to
   `SITES` in `wrangler.jsonc`.

It is deployed again whenever `main` changes: `site.sh` builds the website first (about a minute). The repository can be private. Without GitHub: `npm install && npx wrangler login && npx wrangler deploy`, in this folder.

## What it does, and doesn't

- It isn't a way into the language model for everyone. A caller names one of four prompts (`src/prompts.json`) and fills in
  its blanks, each cut to a length. Other websites are turned away, and one visitor gets 4 new questions a minute.
- Gas, mains electricity and the like are refused here as well as on the page.
- It doesn't keep questions. It keeps an answer for two weeks (`src/ledger.js`, a Durable Object) under a fingerprint of the model, the prompt and the
  question (`src/key.js`), so the same question again, or a link to it, is answered at once and costs nothing. An answer that broke off isn't kept.
- It counts questions, answers from what was kept, days the allowance ran out and seconds per call, and nothing about who asked:
  [`/status.html`](https://showme-writer.mubarakar95.workers.dev/status.html), or `/api/status` as JSON.
- The phone app's own pages count as `https://localhost`, which is let in along with pages on your own computer.
- What the model says is checked in the visitor's browser or on the phone, by the same Python as the server's (`server/showme/planner.py`).

`src/prompts.json` comes from that Python: `python tools/build_site.py --prompts writer/src/prompts.json`. A test fails when it is out of
date. `MODEL` in `wrangler.jsonc` picks another model.
