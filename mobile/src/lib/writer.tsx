import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type PropsWithChildren } from "react";

import { EmbeddedPage } from "@/ui/EmbeddedPage";
import { Unseen } from "@/ui/Unseen";
import type { PageHandle } from "@/ui/usePage";
import { WRITER, type Tutorial } from "./library";
import { useWritten } from "./written";

/** One question on its way to a tutorial. "over": there is none, and `text` says why. */
export type Job = {
  question: string; state: "writing" | "done" | "refused" | "over";
  title?: string; steps?: string[]; built?: number; of?: number;        // the steps can be read while the things in them are made
  slug?: string; text?: string;
};
type Message = { type: string; why?: string; reply?: { reply: string; tutorial: Tutorial | null; refused?: boolean } } & Pick<Job, "title" | "steps" | "built" | "of">;
type Writer = { job: Job | null; write: (question: string) => void; stop: () => void };

const PATIENCE = 120_000;                       // without a sign of life, it isn't coming
const FAILED = "I couldn't reach the language model. Check your internet connection and try again.";
const WHY: Record<string, string> = {
  day: "Today's free allowance for new tutorials is used up. It starts again at midnight UTC.",
  minute: "That's a lot of questions in one minute. Wait a moment, then try again.",
  busy: "The language model is busy. Try again in a moment.",
};

const Context = createContext<Writer | null>(null);

/** Writes tutorials behind the screens (pages/writer.js), so you can look at something else meanwhile. The page is only there while it works. */
export function WriterProvider({ children }: PropsWithChildren) {
  const [job, setJob] = useState<Job | null>(null), [run, setRun] = useState(0), page = useRef<PageHandle>(null), writing = job?.state === "writing", question = job?.question;
  const change = useCallback((to: Partial<Job>) => setJob((j) => (j?.state === "writing" ? { ...j, ...to } : j)), []);
  const over = useCallback((why?: string) => change({ state: "over", text: WHY[why ?? ""] ?? FAILED }), [change]);

  const controls = useMemo(() => ({
    write: (q: string) => { setRun((n) => n + 1); setJob({ question: q, state: "writing" }); },
    stop: () => setJob(null),
  }), []);

  const onMessage = useCallback((m: Message) => {
    if (m.type === "up") page.current?.post({ type: "write", message: question, writer: WRITER });
    else if (m.type === "progress") { const { type: _, ...far } = m; change(far); }
    else if (m.type === "trouble") over(m.why);
    else if (m.type === "written" && m.reply) {
      const { tutorial, refused, reply } = m.reply;
      change(tutorial ? { state: "done", slug: useWritten.getState().keep(question!, tutorial), title: tutorial.title } : { state: refused ? "refused" : "over", text: reply });
    }
  }, [question, change, over]);

  useEffect(() => {
    if (!writing) return;
    const t = setTimeout(over, PATIENCE);
    return () => clearTimeout(t);
  }, [writing, job, over]);

  const writer = useMemo(() => ({ job, ...controls }), [job, controls]);
  return (
    <Context.Provider value={writer}>
      {children}
      {writing && <Unseen><EmbeddedPage key={run} ref={page} page="writer" onMessage={onMessage} onError={() => over()} /></Unseen>}
    </Context.Provider>
  );
}

export function useWriter() {
  const w = useContext(Context);
  if (!w) throw new Error("useWriter needs a WriterProvider");
  return w;
}

/** What to call it: the question until it has a title. */
export const called = (j: Job) => j.title ?? j.question.charAt(0).toUpperCase() + j.question.slice(1);

/** How far it is, in words. */
export const progress = (j: Job) => (!j.steps ? "Working out the steps" : (j.built ?? 0) < (j.of ?? 0) ? `Drawing it, ${j.built} of ${j.of} ${j.of === 1 ? "thing" : "things"} done` : "Setting the scene");
