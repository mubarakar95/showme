import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type PropsWithChildren } from "react";
import { StyleSheet, View } from "react-native";

import { EmbeddedPage } from "@/ui/EmbeddedPage";
import type { PageHandle } from "@/ui/usePage";
import type { Overlay, Point } from "./marks";
import { useStore, type Hint } from "./store";

type Reply = { overlay?: Overlay; version?: number; page?: { corners: Point[] } | null; size?: Point | null; hint?: Hint; error?: string };
type Status = { kind: "off" | "starting" | "ready" | "failed"; text: string };
type Engine = { status: Status; start: () => void; retry: () => void; post: (m: object) => void; listen: (f: (r: Reply) => void) => () => void };

const Context = createContext<Engine | null>(null);
const OFF: Status = { kind: "off", text: "" };

/** Keeps one maths checker alive for the whole app, out of sight. It starts when a screen first needs it. */
export function EngineProvider({ children }: PropsWithChildren) {
  const [status, setStatus] = useState<Status>(OFF), [run, setRun] = useState(0);
  const page = useRef<PageHandle>(null), ears = useRef(new Set<(r: Reply) => void>());
  const failed = useCallback((why: string) => setStatus({ kind: "failed", text: why }), []);

  const controls = useMemo(() => ({                 // never change, so nothing that is under way restarts when the status does
    start: () => setStatus((s) => (s.kind === "off" ? { kind: "starting", text: "Starting…" } : s)),
    retry: () => { setRun((n) => n + 1); setStatus({ kind: "starting", text: "Starting…" }); },
    post: (m: object) => page.current?.post(m),
    listen: (f: (r: Reply) => void) => { ears.current.add(f); return () => { ears.current.delete(f); }; },
  }), []);
  const engine = useMemo<Engine>(() => ({ status, ...controls }), [status, controls]);

  const onMessage = useCallback((m: { type: string; text?: string; why?: string } & Reply) => {
    if (m.type === "progress") setStatus({ kind: "starting", text: m.text ?? "" });
    else if (m.type === "ready") setStatus({ kind: "ready", text: "" });
    else if (m.type === "failed") failed(m.why ?? "Unknown problem");
    else if (m.type === "reply") ears.current.forEach((f) => f(m));
  }, [failed]);

  return (
    <Context.Provider value={engine}>
      {children}
      {status.kind !== "off" && status.kind !== "failed" && (
        <View style={styles.hidden} pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
          <EmbeddedPage key={run} ref={page} page="engine" onMessage={onMessage} onError={failed} />
        </View>
      )}
    </Context.Provider>
  );
}

export function useEngine() {
  const e = useContext(Context);
  if (!e) throw new Error("useEngine needs an EngineProvider");
  return e;
}

const styles = StyleSheet.create({ hidden: { position: "absolute", width: 2, height: 2, left: 0, top: 0, opacity: 0.01, overflow: "hidden" } });   // too small to see, but not "hidden", which would pause it

export const LABEL: Record<string, string> = {
  waiting: "Waiting for working", error: "Found a slip", next: "Looking good", solved: "Solved", unsupported: "Can't help with this one yet", unclear: "Can't read a line",
};

/** One page being checked: hands over the newest version of it, one at a time, and keeps the last answer. */
export function useChecker() {
  const { status, start, retry, post, listen } = useEngine(), hint = useStore((s) => s.hint), set = useStore((s) => s.set);
  const [overlay, setOverlay] = useState<Overlay | null>(null), [corners, setCorners] = useState<Point[] | null>(null), [size, setSize] = useState<Point | null>(null);
  const [busy, setBusy] = useState(false), [error, setError] = useState(""), flying = useRef(false), waiting = useRef<object | null>(null), ready = status.kind === "ready", up = useRef(ready);
  up.current = ready;

  const send = useCallback((m: object) => {
    if (!up.current || flying.current) { waiting.current = m; return; }
    waiting.current = null; flying.current = true;
    post(m);
  }, [post]);

  useEffect(start, [start]);
  useEffect(() => { if (ready) post({ type: "hint", level: hint }); }, [ready, hint, post]);
  useEffect(() => { if (ready && waiting.current) send(waiting.current); }, [ready, send]);
  useEffect(() => { if (status.kind === "failed") flying.current = false; }, [status.kind]);

  useEffect(() => listen((r) => {
    if (r.hint !== undefined) { if (r.overlay) setOverlay((now) => (now || !flying.current ? r.overlay! : now)); return; }   // more or less help with the same page
    flying.current = false; setError(r.error ?? "");
    if (r.overlay) setOverlay(r.overlay);
    else if (!r.error) post({ type: "hint", level: useStore.getState().hint });        // the page it saw last, maybe on another screen: ask for its answer
    if (r.size) { setSize(r.size); setCorners(r.page?.corners ?? null); }
    if (waiting.current) send(waiting.current); else setBusy(false);
  }), [listen, send, post]);

  const check = useCallback((m: object) => { setBusy(true); send(m); }, [send]);
  const reset = useCallback(() => { waiting.current = null; setOverlay(null); setCorners(null); setSize(null); setError(""); setBusy(false); }, []);
  return { status, retry, overlay, corners, size, busy, error, hint, setHint: (h: Hint) => set({ hint: h }), check, reset };
}
