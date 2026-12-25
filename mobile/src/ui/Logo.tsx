import { useEffect } from "react";
import { View } from "react-native";
import Animated, { Easing, useAnimatedProps, useReducedMotion, useSharedValue, withRepeat, withTiming } from "react-native-reanimated";
import Svg, { ClipPath, Defs, G, Path, Rect } from "react-native-svg";

import { MARK, useTheme } from "@/lib/theme";

// the same outlines as web/logo.svg
const S = "M18 0H48a12 12 0 0 1 12 12H18a6 6 0 0 0 0 12H42a18 18 0 0 1 0 36H12A12 12 0 0 1 0 48H42a6 6 0 0 0 0-12H18A18 18 0 0 1 18 0z";
const FINGER = "M60 12H18a6 6 0 0 0 0 12H60z", NAIL = "M18 14.4h5.2v7.2H18a3.6 3.6 0 0 1 0-7.2z", SKIN = "#ffd9c2";
const WORD = "M18 0H34a12 12 0 0 1 12 12H18a6 6 0 0 0 0 12H28a18 18 0 0 1 0 36H12A12 12 0 0 1 0 48H28a6 6 0 0 0 0-12H18A18 18 0 0 1 18 0zM50.2 60V0H63.04V21.15H63.45Q64.77 18.02 67.11 16.5Q69.46 14.98 72.5 14.98Q75.14 14.98 77.11 15.88Q79.09 16.79 80.36 18.68Q81.64 20.58 82.26 23.66Q82.87 26.75 82.87 31.11V60H70.12V32.02Q70.12 29.22 69.75 27.78Q69.38 26.34 68.64 25.72Q67.9 25.1 66.83 25.1Q65.34 25.1 64.52 26.09Q63.7 27.08 63.37 28.89Q63.04 30.7 63.04 33.25V60ZM101.48 60.82Q97.61 60.82 94.56 59.55Q91.52 58.27 89.42 55.47Q87.32 52.67 86.17 48.31Q85.01 43.95 85.01 37.7Q85.01 29.63 86.91 24.61Q88.8 19.59 92.46 17.28Q96.13 14.98 101.48 14.98Q105.43 14.98 108.51 16.26Q111.6 17.53 113.7 20.29Q115.8 23.05 116.91 27.33Q118.02 31.6 118.02 37.7Q118.02 46.01 116.08 51.07Q114.15 56.13 110.45 58.48Q106.74 60.82 101.48 60.82ZM101.48 50.78Q102.87 50.78 103.66 49.59Q104.44 48.4 104.81 45.56Q105.18 42.72 105.18 37.86Q105.18 34.07 104.97 31.56Q104.77 29.05 104.32 27.57Q103.86 26.09 103.16 25.51Q102.46 24.94 101.48 24.94Q100.16 24.94 99.38 26.05Q98.6 27.16 98.22 29.96Q97.85 32.76 97.85 37.86Q97.85 41.56 98.06 44.03Q98.27 46.5 98.64 47.98Q99.01 49.47 99.71 50.12Q100.41 50.78 101.48 50.78ZM124.27 60 118.6 15.8H130.78L132.34 39.34L132.92 48.72H133.49L134.23 39.34L136.37 15.8H150.2L152.67 39.34L153.57 48.72H154.15L154.64 39.34L155.96 15.8H168.55L162.05 60H145.67L144.44 44.12L143.86 28.15H143.12L142.13 44.12L140.73 60ZM170.36 60V0H189.13L192.26 25.76L193 38.6H193.57L194.32 25.76L197.44 0H216.37V60H204.03V30.21L204.52 14.16H203.94L201.48 34.4L197.69 60H189.05L185.26 34.49L182.96 14.81H182.46L182.71 30.21V60ZM235.39 60.82Q230.28 60.82 226.58 58.48Q222.87 56.13 220.94 51.07Q219.01 46.01 219.01 37.7Q219.01 29.63 220.86 24.65Q222.71 19.67 226.37 17.33Q230.04 14.98 235.39 14.98Q241.39 14.98 244.93 17.9Q248.47 20.82 249.91 26.5Q251.35 32.18 250.94 40.33H231.76Q231.76 44.61 232.18 47.04Q232.59 49.47 233.41 50.45Q234.23 51.44 235.39 51.44Q237.03 51.44 237.85 49.96Q238.68 48.48 238.84 45.19H251.02Q250.53 51.11 248.47 54.49Q246.41 57.86 243.08 59.34Q239.75 60.82 235.39 60.82ZM231.68 34.98 230.94 33.09H239.5L238.84 35.06Q238.84 31.03 238.43 28.68Q238.02 26.34 237.28 25.35Q236.54 24.36 235.39 24.36Q234.23 24.36 233.41 25.27Q232.59 26.17 232.18 28.52Q231.76 30.86 231.68 34.98Z";
const hidden = { accessibilityElementsHidden: true, importantForAccessibility: "no-hide-descendants" } as const;

/** The mark: an S whose upper opening is a pointing finger. While `working`, the finger comes in and shows, then the lower opening fills: your turn. */
export function Mark({ size = 34, working }: { size?: number; working?: boolean }) {
  const c = useTheme(), calm = useReducedMotion();
  return (
    <Svg viewBox="0 0 60 60" width={size} height={size} {...hidden}>
      <Path d={S} fill={c.text} />
      {working && !calm ? <Working color={c.text} /> : <><Path d={FINGER} fill={MARK} /><Path d={NAIL} fill={SKIN} /></>}
    </Svg>
  );
}

const Moving = Animated.createAnimatedComponent(Rect);
const ease = (t: number, from: number, to: number) => { "worklet"; const k = Math.max(0, Math.min(1, (t - from) / (to - from))); return k * k * (3 - 2 * k); };
const away = (t: number) => { "worklet"; return 62 * (1 - ease(t, 0, 0.18) + ease(t, 0.74, 0.92)) + 5 * (ease(t, 0.18, 0.24) - ease(t, 0.24, 0.3)); };
function Working({ color }: { color: string }) {
  const t = useSharedValue(0);
  useEffect(() => { t.value = withRepeat(withTiming(1, { duration: 3400, easing: Easing.linear }), -1); }, [t]);
  // t is read in each worklet itself: in a browser, Reanimated only follows the values it sees there
  const finger = useAnimatedProps(() => ({ x: 12 + away(t.value) })), nail = useAnimatedProps(() => ({ x: 14.4 + away(t.value) }));
  const yours = useAnimatedProps(() => ({ x: -94 + 62 * (ease(t.value, 0.36, 0.56) - ease(t.value, 0.74, 0.92)) }));
  return (
    <>
      <Defs><ClipPath id="show"><Rect x={12} y={12} width={48} height={12} /></ClipPath><ClipPath id="do"><Rect x={0} y={36} width={48} height={12} /></ClipPath></Defs>
      <G clipPath="url(#show)"><Moving animatedProps={finger} y={12} width={80} height={12} rx={6} fill={MARK} /><Moving animatedProps={nail} y={14.4} width={9} height={7.2} rx={3.6} fill={SKIN} /></G>
      <G clipPath="url(#do)"><Moving animatedProps={yours} y={36} width={80} height={12} rx={6} fill={color} opacity={0.42} /></G>
    </>
  );
}

/** The name, whose S is the mark. */
export function Brand({ height = 27 }: { height?: number }) {
  const c = useTheme();
  return (
    <View accessible accessibilityLabel="ShowMe">
      <Svg viewBox="0 0 251 61" height={height} width={(height * 251) / 61} {...hidden}>
        <Path d={WORD} fill={c.text} /><Path d="M46 12H18a6 6 0 0 0 0 12H46z" fill={MARK} /><Path d={NAIL} fill={SKIN} />
      </Svg>
    </View>
  );
}
