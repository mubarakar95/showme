import { useCallback, useEffect, useRef, useState } from "react";

/** Seconds left until a moment, right even after the phone has slept. null: not running. */
export function useCountdown(onEnd: () => void) {
  const [end, setEnd] = useState<number | null>(null), [left, setLeft] = useState(0), ended = useRef(onEnd);
  ended.current = onEnd;
  useEffect(() => {
    if (end === null) return;
    const tick = () => {
      const s = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      setLeft(s);
      if (!s) { setEnd(null); ended.current(); }
    };
    tick();
    const t = setInterval(tick, 250);
    return () => clearInterval(t);
  }, [end]);
  const start = useCallback((seconds: number) => { setLeft(Math.ceil(seconds)); setEnd(Date.now() + seconds * 1000); }, []);
  const stop = useCallback(() => setEnd(null), []);
  return { left: end === null ? null : left, start, stop };
}

export const clock = (s: number) => (s >= 3600 ? `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:` : `${Math.floor(s / 60)}:`) + String(s % 60).padStart(2, "0");
