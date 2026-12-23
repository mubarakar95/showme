# ShowMe for iPhone and Android

React Native (Expo, TypeScript). Two things to do: watch hands act out a job in 3D, one step at a time, or solve an equation
by hand and have the first wrong line circled. It needs no account and no server.

![The app](../docs/img/mobile-app.jpg)

## Run it

```bash
cd mobile
npm install          # also packs the 3D scenes and the maths checker out of the rest of the repository
npx expo start       # scan the code with Expo Go, or press i / a / w for iOS simulator, Android emulator, browser
```

Checks: `npm test` (20 tests) and `npm run typecheck`.

## What is native and what is embedded

| | |
|---|---|
| **Native** | Navigation, library and search, step text and controls, timers, speech, haptics, the writing pad, camera and photos, the marks drawn on your page |
| **Embedded** (`react-native-webview`) | The 3D scene, which is three.js, and the maths checker, which is this repository's Python running in Pyodide with its handwriting reader in ONNX Runtime Web |

Both embedded pages show no controls of their own. The app and a page talk in small messages (`pages/stage.js`, `pages/engine.js`),
so the scene and the checker have one implementation each, shared with the website and covered by its tests.

## Where things are

| | |
|---|---|
| `src/app/` | The screens (Expo Router): library, tutorial, check, write, photo |
| `src/lib/engine.tsx` | One checker for the whole app, and `useChecker`: one page at a time, always the newest |
| `src/lib/usePlayer.ts` | The app's side of the 3D scene. Buttons answer at once; the scene catches up |
| `src/lib/marks.ts` | Pins marks to a photographed page. SVG has no perspective, so each mark gets the matrix that is right at its spot |
| `src/ui/Pad.tsx` | The writing pad. The stroke under your finger is drawn on the UI thread with Reanimated |
| `src/ui/EmbeddedPage.tsx` | The WebView; `.web.tsx` is the same in a frame, for the browser |
| `scripts/sync.mjs` | Packs the embedded pages and copies the shared functions. It stops if the originals have changed shape |

## Limits

- Checked as a phone-size page in Chromium, and bundled for iOS and Android. **Not yet run on a real phone.**
- The checker downloads about 25 MB (Pyodide) the first time, so it needs the internet then. The tutorials don't.
- Timers run while the app is open. They don't send notifications.
- Open requests, which a language model writes, and the cooking coach need the server and aren't in the app.
