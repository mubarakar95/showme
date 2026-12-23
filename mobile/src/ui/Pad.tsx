import { memo, useMemo } from "react";
import { StyleSheet, View } from "react-native";
import { GestureDetector, usePanGesture } from "react-native-gesture-handler";
import Animated, { useAnimatedProps, useSharedValue } from "react-native-reanimated";
import Svg, { Path } from "react-native-svg";
import { scheduleOnRN } from "react-native-worklets";

import { PAGE, strokePath, type Mark, type Point } from "@/lib/marks";
import { INK } from "@/lib/theme";
import { Marks, Paper } from "./Marks";

const Ink = Animated.createAnimatedComponent(Path);
const PEN = { stroke: INK.pen, strokeWidth: 5, strokeLinecap: "round", strokeLinejoin: "round", fill: "none" } as const;
const Stroke = memo(({ pts }: { pts: Point[] }) => <Path d={strokePath(pts)} {...PEN} />);

type Props = { width: number; height: number; strokes: Point[][]; marks: Mark[]; onDown: () => void; onStroke: (pts: Point[]) => void };

/** Paper to write on. The line under your finger is drawn on the UI thread, so it keeps up while JavaScript is busy. */
export function Pad({ width, height, strokes, marks, onDown, onStroke }: Props) {
  const k = PAGE[0] / width, live = useSharedValue<Point[]>([]), count = useSharedValue(0), tall = Math.min(PAGE[1], height * k);
  const done = (pts: Point[], n: number) => { onStroke(pts); requestAnimationFrame(() => { if (count.value === n) live.value = []; }); };      // once it is on the page, unless the next one has begun
  const pan = usePanGesture({
    minDistance: 0, maxPointers: 1, shouldCancelWhenOutside: false,
    onBegin: (e) => { "worklet"; count.value += 1; live.value = [[e.x * k, e.y * k]]; scheduleOnRN(onDown); },
    onUpdate: (e) => { "worklet"; live.value = [...live.value, [e.x * k, e.y * k]]; },
    onFinalize: () => { "worklet"; if (live.value.length) scheduleOnRN(done, live.value, count.value); },
  });
  const ink = useAnimatedProps(() => ({ d: strokePath(live.value) }));
  const view = useMemo<Point>(() => [PAGE[0], tall], [tall]);
  return (
    <GestureDetector gesture={pan}>
      <View style={[styles.paper, { width, height }]} accessibilityLabel="Paper. Write your working here, one line under another." accessible>
        <View style={StyleSheet.absoluteFill}><Paper height={tall} /></View>
        <Svg style={StyleSheet.absoluteFill} viewBox={`0 0 ${view[0]} ${view[1]}`} width="100%" height="100%" preserveAspectRatio="xMidYMin meet">
          {strokes.map((s, i) => <Stroke key={i} pts={s} />)}
          <Ink animatedProps={ink} {...PEN} />
        </Svg>
        <View style={StyleSheet.absoluteFill} pointerEvents="none"><Marks items={marks} view={view} /></View>
      </View>
    </GestureDetector>
  );
}

const styles = StyleSheet.create({ paper: { borderRadius: 12, overflow: "hidden", backgroundColor: INK.paper } });
