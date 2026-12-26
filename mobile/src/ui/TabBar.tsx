import { useEffect, useState } from "react";
import { Keyboard, Pressable, StyleSheet, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { NIGHT, useTheme } from "@/lib/theme";
import { Icon, T, tap, type IconName } from "./kit";

export const TABS: Record<string, { title: string; icon: IconName }> = { index: { title: "Show me how", icon: "hand-left" }, check: { title: "Check my maths", icon: "pencil" } };
type Props = { state: { index: number; routes: { key: string; name: string }[] }; emitter: { emit: (e: any) => any }; navigateToTab: (key: string) => void };

/** How far a screen has to end above the bottom, so that nothing stays under the bar. */
export const useBarRoom = () => Math.max(useSafeAreaInsets().bottom, 14) + 84;

/** The two things the app does, floating over the page. It makes room for the keyboard. */
export function TabBar({ state, emitter, navigateToTab }: Props) {
  const c = useTheme(), { width, height } = useWindowDimensions(), tight = width < 366, bottom = Math.max(useSafeAreaInsets().bottom, 14), [typing, setTyping] = useState(false);
  useEffect(() => {
    const on = Keyboard.addListener("keyboardDidShow", () => setTyping(true)), off = Keyboard.addListener("keyboardDidHide", () => setTyping(false));
    return () => { on.remove(); off.remove(); };
  }, []);
  if (typing) return null;
  return (
    <View style={[styles.place, { bottom }, height < 500 && styles.aside]} pointerEvents="box-none">
      <View style={[styles.bar, { backgroundColor: c.dark ? NIGHT.surface : NIGHT.bg }]} accessibilityRole="tablist">
        {state.routes.map((r, i) => {
          const on = i === state.index, t = TABS[r.name]!, color = on ? NIGHT.onAccent : NIGHT.text;
          const go = () => { tap(); if (!emitter.emit({ type: "tabPress", target: r.key, canPreventDefault: true }).defaultPrevented && !on) navigateToTab(r.key); };
          return (
            <Pressable key={r.key} accessibilityRole="tab" accessibilityState={{ selected: on }} accessibilityLabel={t.title} onPress={go} style={[styles.tab, tight && styles.tight, on && { backgroundColor: NIGHT.accent }]}>
              {!tight && <Icon name={t.icon} size={19} color={color} />}<T size="label" color={color} numberOfLines={1} maxFontSizeMultiplier={1.1}>{t.title}</T>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  place: { position: "absolute", left: 0, right: 0, alignItems: "center" },
  aside: { alignItems: "flex-end", paddingRight: 18 },
  bar: { flexDirection: "row", borderRadius: 34, padding: 6, boxShadow: "0px 10px 30px rgba(19, 48, 44, 0.28)" },
  tab: { minHeight: 54, borderRadius: 28, paddingHorizontal: 17, flexDirection: "row", alignItems: "center", gap: 8 },
  tight: { paddingHorizontal: 15 },
});
