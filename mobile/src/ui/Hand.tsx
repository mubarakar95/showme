import { useEffect } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { Easing, useAnimatedProps, useReducedMotion, useSharedValue, withRepeat, withTiming, type SharedValue } from "react-native-reanimated";
import Svg, { Path, Rect } from "react-native-svg";

import { MARK, useTheme } from "@/lib/theme";
import { T } from "./kit";

const PALM = "M14 45.5h48c0 10-6.5 16.5-16.5 16.5H32c-6.2 0-10.8-2.2-14.6-7L3.6 40.6a5.7 5.7 0 0 1 8.6-7.5L14 35z";
const FINGERS = [{ x: 27.3, w: 11, down: 23, up: 0, at: 0.18 }, { x: 39.6, w: 11, down: 28, up: 3, at: 0.36 }, { x: 51.9, w: 10.1, down: 33.5, up: 11, at: 0.54 }];
const LOW = 52;                          // inside the palm

/** The hand of the logo (web/logo.svg). With `counting` its fingers go up one after another: something is being worked on. */
export function Hand({ size = 34, counting }: { size?: number; counting?: boolean }) {
  const c = useTheme(), t = useSharedValue(0), calm = useReducedMotion(), moves = counting && !calm;
  useEffect(() => { if (moves) t.value = withRepeat(withTiming(1, { duration: 4000, easing: Easing.linear }), -1); }, [moves, t]);
  return (
    <Svg viewBox="0 0 64 64" width={size} height={size} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      {FINGERS.map((f) => (moves ? <Finger key={f.x} f={f} t={t} color={c.text} /> : <Rect key={f.x} x={f.x} y={f.down} width={f.w} height={LOW - f.down} rx={f.w / 2} fill={c.text} />))}
      <Path d={PALM} fill={c.text} /><Rect x={14} y={2} width={12} height={48} rx={6} fill={MARK} />
    </Svg>
  );
}

const Moving = Animated.createAnimatedComponent(Rect);
function Finger({ f, t, color }: { f: (typeof FINGERS)[number]; t: SharedValue<number>; color: string }) {
  const at = useAnimatedProps(() => {
    const ease = (x: number) => { "worklet"; const k = Math.max(0, Math.min(1, x)); return k * k * (3 - 2 * k); };
    const y = f.down + (f.up - f.down) * (ease((t.value - f.at) / 0.07) - ease((t.value - 0.81) / 0.07));
    return { y, height: LOW - y };
  });
  return <Moving animatedProps={at} x={f.x} width={f.w} rx={f.w / 2} fill={color} />;
}

export const Brand = () => <View style={styles.brand} accessible accessibilityLabel="ShowMe"><Hand size={32} /><T size="brand">ShowMe</T></View>;

const styles = StyleSheet.create({ brand: { flexDirection: "row", alignItems: "center", gap: 8 } });
