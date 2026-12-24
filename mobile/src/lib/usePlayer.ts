import { useCallback, useRef, useState } from "react";

import type { PageHandle } from "@/ui/usePage";
import { telling, type Tutorial } from "./library";
import { useWritten } from "./written";

export type Playing = { step: number; p: number; playing: boolean; done: boolean };

/** The app's side of the 3D scene (pages/stage.js), which keeps the time. The buttons answer at once; the scene confirms. */
export function usePlayer(tutorial: Tutorial, first: number, auto: boolean) {
  const page = useRef<PageHandle>(null), [at, setAt] = useState<Playing>({ step: first, p: 0, playing: false, done: false });
  const [scene, setScene] = useState<"loading" | "drawn" | "words">(tutorial.plain ? "words" : "loading"), wants = useRef({ step: first, playing: false, auto });
  const last = tutorial.steps.length - 1;

  const onMessage = useCallback((m: { type: string; drawn?: boolean; jpeg?: string } & Playing) => {
    const w = wants.current;
    if (m.type === "up") page.current?.post({ type: "load", tutorial, step: w.step, auto: w.auto });
    else if (m.type === "ready") {
      setScene(m.drawn ? "drawn" : "words");
      page.current?.post({ type: "go", step: w.step });               // you may have moved on while it was loading
      if (w.playing) page.current?.post({ type: "play" });
      if (m.drawn && tutorial.slug && !tutorial.picture) page.current?.post({ type: "picture", step: telling(tutorial), p: 0.6 });
    } else if (m.type === "picture") { if (tutorial.slug && m.jpeg) useWritten.getState().picture(tutorial.slug, m.jpeg); }
    else if (m.type === "at") { w.step = m.step; w.playing = m.playing; setAt({ step: m.step, p: m.p, playing: m.playing, done: m.done }); }
    else if (m.type === "failed") setScene("words");
  }, [tutorial]);

  const go = useCallback((step: number) => {
    const s = Math.max(0, Math.min(last, step));
    wants.current.step = s; setAt((a) => ({ ...a, step: s, p: 0, done: false })); page.current?.post({ type: "go", step: s });
  }, [last]);
  const play = useCallback((on: boolean) => { wants.current.playing = on; setAt((a) => ({ ...a, playing: on })); page.current?.post({ type: on ? "play" : "pause" }); }, []);
  const setAuto = useCallback((on: boolean) => { wants.current.auto = on; page.current?.post({ type: "auto", on }); }, []);
  const broke = useCallback(() => setScene("words"), []);
  return { page, onMessage, broke, at, scene, last, go, play, setAuto };
}
