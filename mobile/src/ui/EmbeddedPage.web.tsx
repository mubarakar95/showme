import { forwardRef, useImperativeHandle, useRef } from "react";

import { usePage, type PageHandle, type PageProps } from "./usePage";

/** The same page in a frame, for running the app in a browser. */
export const EmbeddedPage = forwardRef<PageHandle, PageProps>(({ page, onMessage, onError }, ref) => {
  const frame = useRef<HTMLIFrameElement>(null), told = useRef(onMessage), html = usePage(page, onError);
  told.current = onMessage;
  useImperativeHandle(ref, () => ({ post: (m) => (frame.current?.contentWindow as any)?.receive?.(m) }), []);
  if (!html) return null;
  return (
    <iframe
      ref={(f) => { frame.current = f; if (f) (f as any).receive = (s: string) => told.current(JSON.parse(s)); }}
      title={page} srcDoc={html} style={{ border: 0, width: "100%", height: "100%", display: "block" }}
    />
  );
});
