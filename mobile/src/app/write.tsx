import { useCallback, useEffect, useRef, useState } from "react";
import { StyleSheet, View, type LayoutChangeEvent } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { EXAMPLES, handwrite } from "@/shared/handwriting";
import { useChecker } from "@/lib/engine";
import { PAGE, type Point } from "@/lib/marks";
import { useTheme } from "@/lib/theme";
import { Button, buzz, IconButton } from "@/ui/kit";
import { Pad } from "@/ui/Pad";
import { Top } from "@/ui/Top";
import { Verdict } from "@/ui/Verdict";

const REST = 650;                      // ms without the pen before the page is read

export default function Write() {
  const c = useTheme(), inset = useSafeAreaInsets(), checker = useChecker(), { check, overlay, busy } = checker;
  const [strokes, setStrokes] = useState<Point[][]>([]), [room, setRoom] = useState<Point>([0, 0]), page = useRef(strokes);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined), run = useRef(0), shown = useRef(-1);

  const read = useCallback((ms: number) => {
    clearTimeout(timer.current);
    timer.current = setTimeout(() => check({ type: "pad", strokes: page.current }), ms);
  }, [check]);
  const put = useCallback((s: Point[][]) => { page.current = s; setStrokes(s); }, []);
  const change = useCallback((s: Point[][]) => { run.current++; put(s); read(0); }, [put, read]);
  useEffect(() => {
    read(0);                                                       // an empty page, so that the checker forgets the one before
    return () => { run.current++; clearTimeout(timer.current); };
  }, [read]);
  useEffect(() => { if (!busy && overlay?.state === "solved") buzz("Success"); }, [busy, overlay]);

  const onDown = useCallback(() => { run.current++; clearTimeout(timer.current); }, []);                       // your own pen ends an example
  const onStroke = useCallback((pts: Point[]) => { put([...page.current, pts]); read(REST); }, [put, read]);

  async function example() {
    change([]);
    const me = run.current, sleep = (ms: number) => new Promise((ok) => setTimeout(ok, ms));
    shown.current = (shown.current + 1) % EXAMPLES.length;
    for (const [n, text] of EXAMPLES[shown.current]!.entries()) {
      for (const s of handwrite(text, 90, 66 + n * 110, 76)) {
        await sleep(110);
        if (me !== run.current) return;
        put([...page.current, s]);
      }
      read(0);
      await sleep(1100);
      if (me !== run.current) return;
    }
  }

  const layout = (e: LayoutChangeEvent) => setRoom([e.nativeEvent.layout.width, e.nativeEvent.layout.height]);
  const width = Math.min(room[0], 700), height = Math.min(room[1], (width * PAGE[1]) / PAGE[0]);
  const marks = strokes.length && overlay && overlay.state !== "waiting" ? overlay.items : [];
  return (
    <View style={[styles.fill, { backgroundColor: c.bg, paddingTop: inset.top }]}>
      <Top title="Write it here">
        <IconButton icon="arrow-undo" label="Undo" disabled={!strokes.length} onPress={() => change(page.current.slice(0, -1))} />
        <IconButton icon="trash-outline" label="Clear the page" disabled={!strokes.length} onPress={() => change([])} />
      </Top>
      <View style={styles.desk}><View style={[styles.fill, styles.middle]} onLayout={layout}>{width > 0 && <Pad width={width} height={height} strokes={strokes} marks={marks} onDown={onDown} onStroke={onStroke} />}</View></View>
      <View style={[styles.panel, { backgroundColor: c.surface, borderTopColor: c.line, paddingBottom: Math.max(inset.bottom, 14) }]}>
        <Verdict checker={checker} idle="Write an equation such as 2x + 3 = 11, then each step on a new line." />
        {!strokes.length && <Button title="Show me an example" look="plain" icon="sparkles" onPress={example} />}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  desk: { flex: 1, paddingHorizontal: 12, paddingBottom: 12 },
  middle: { alignItems: "center" },
  panel: { gap: 10, padding: 16, borderTopWidth: StyleSheet.hairlineWidth },
});
