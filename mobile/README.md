# ShowMe for iPhone and Android

React Native (Expo, TypeScript). Watch hands act out a job in 3D, one step at a time. 59 jobs come with it. Ask for any other and a language model writes the steps, in about a
minute. It needs no account, and no server of your own.

![The app](../docs/img/mobile-app.jpg)

## Run it

```bash
cd mobile
npm install          # also packs the 3D scenes out of the rest of the repository
npx expo start       # scan the code with Expo Go, or press i / a / w for iOS simulator, Android emulator, browser
```

Checks: `npm test` (20 tests) and `npm run typecheck`.

It is also [on the website](https://showme-writer.mubarakar95.workers.dev/app/), to try without installing anything: `npm run site` makes that copy in `dist/`,
and `tools/build_site.py --app` puts it there, before every deploy. On a wide screen it is shown at the size of a phone.
That copy can be put on a home screen, and opens without the internet (`scripts/site.mjs`, `scripts/sw.js`).

GitHub [builds it for Android](../.github/workflows/android.yml) when it changes. The `.apk` is for trying out: it has a debug signature.

## What is native and what is embedded

| | |
|---|---|
| **Native** | Navigation, library and search, step text and controls, timers, speech, haptics |
| **Embedded** (`react-native-webview`) | The 3D scene, which is three.js, and what writes a new tutorial, which is this repository's Python running in Pyodide |

The embedded pages show no controls of their own. The app and a page talk in small messages (`pages/stage.js`,
`pages/writer.js`), so the scene and the writer have one implementation each, shared with the website and covered by its tests.

## Asking for something that isn't in the library

Only the question leaves the phone. It goes to [the writer](../writer/README.md), a small worker that asks a language model. The model
answers with steps, and [the planner](../docs/GUIDE.md#any-request) on the phone checks them and works out the drawings. You can read the steps while that
happens, or look at something else. The tutorial is then kept on the phone (the newest 30), so it plays again without the internet, and
asking the same question again opens it at once.

Every written tutorial says that a language model wrote it, and which steps couldn't be drawn. Work on gas, mains electricity and the
like is refused on the phone, before anything is sent. Without a connection, or when the day's free allowance is used up, the app says so and
offers the closest tutorial it has.

## Where things are

| | |
|---|---|
| `src/app/` | The screens (Expo Router): library, tutorial, and the wait for a new one |
| `src/lib/writer.tsx`, `src/app/ask.tsx` | Has a tutorial written behind the screens, and shows how far it is |
| `src/lib/written.ts` | The tutorials written for you, kept on the phone |
| `src/lib/usePlayer.ts` | The app's side of the 3D scene. Buttons answer at once; the scene catches up |
| `src/lib/theme.tsx` | The colours and letters, by day and by night. Each job has a sheet of its own colour, the same as on the website |
| `src/ui/kit.tsx`, `Logo.tsx` | The parts every screen is made of; the logo's finger moves while something is being written |
| `src/ui/EmbeddedPage.tsx` | The WebView; `.web.tsx` is the same in a frame, for the browser |
| `scripts/sync.mjs` | Packs the embedded pages, and copies the shared functions, colours and pictures of the jobs. It stops if the originals have changed shape |

The letters are cuts of Mona Sans, made by `tools/fonts.py` and renamed as its licence asks (`assets/fonts/OFL.txt`). The picture above and the film on
the front page are made by `tools/film/app.cjs`.

## Limits

- Checked as a phone-size page in Chromium, and bundled for iOS and Android. **Not yet run on a real phone.**
- A new tutorial needs the internet each time, and is only as right as the language model.
- Timers run while the app is open. They don't send notifications.
- The cooking coach needs the server and isn't in the app.
