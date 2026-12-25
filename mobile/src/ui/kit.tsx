import Ionicons from "@expo/vector-icons/Ionicons";
import * as Haptics from "expo-haptics";
import type { ComponentProps, PropsWithChildren } from "react";
import { Platform, Pressable, StyleSheet, Text, useWindowDimensions, View, type StyleProp, type TextProps, type ViewStyle } from "react-native";

import { Colours, FONT, NIGHT, useTheme } from "@/lib/theme";

const SIZES = {
  huge: { fontSize: 74, lineHeight: 67, fontFamily: FONT.display, letterSpacing: -2.4 },
  display: { fontSize: 50, lineHeight: 47, fontFamily: FONT.display, letterSpacing: -1.5 },
  title: { fontSize: 29, lineHeight: 31, fontFamily: FONT.say, letterSpacing: -0.8 },
  brand: { fontSize: 26, lineHeight: 30, fontFamily: FONT.display, letterSpacing: -0.7 },
  head: { fontSize: 19, lineHeight: 24, fontFamily: FONT.strong, letterSpacing: -0.3 },
  body: { fontSize: 17, lineHeight: 24, fontFamily: FONT.text, letterSpacing: -0.1 },
  label: { fontSize: 16, lineHeight: 20, fontFamily: FONT.strong, letterSpacing: -0.2 },
  small: { fontSize: 15, lineHeight: 20, fontFamily: FONT.text, letterSpacing: -0.1 },
} as const;

export function T({ size = "body", soft, color, style, ...rest }: TextProps & { size?: keyof typeof SIZES; soft?: boolean; color?: string }) {
  const c = useTheme();
  return <Text {...rest} maxFontSizeMultiplier={size === "huge" || size === "display" ? 1.2 : 1.6} style={[SIZES[size], { color: color ?? (soft ? c.soft : c.text) }, style]} />;
}

/** The headline of a tab, as large as the screen lets it be: in two lines, or in one where there is little height. */
export function Headline({ children }: PropsWithChildren) {
  const { width, height } = useWindowDimensions(), size = Math.max(54, Math.min(112, width * 0.192, height * 0.19));
  return <T size="huge" accessibilityRole="header" style={[styles.headline, { fontSize: size, lineHeight: size * 0.9 }, height > 500 && { maxWidth: size * 5 }]}>{children}</T>;
}

export type IconName = ComponentProps<typeof Ionicons>["name"];
export const Icon = ({ name, size = 22, color }: { name: IconName; size?: number; color?: string }) => <Ionicons name={name} size={size} color={color ?? useTheme().text} />;

export const tap = () => { if (Platform.OS !== "web") Haptics.selectionAsync().catch(() => {}); };
export const buzz = (kind: "Success" | "Warning") => { if (Platform.OS !== "web") Haptics.notificationAsync(Haptics.NotificationFeedbackType[kind]).catch(() => {}); };

type ButtonProps = { title: string; icon?: IconName; onPress: () => void; look?: "main" | "plain"; disabled?: boolean; style?: StyleProp<ViewStyle>; hint?: string };
export function Button({ title, icon, onPress, look = "main", disabled, style, hint }: ButtonProps) {
  const c = useTheme(), main = look === "main", fg = main ? c.onAccent : c.text;
  return (
    <Pressable
      accessibilityRole="button" accessibilityLabel={title} accessibilityHint={hint} accessibilityState={{ disabled: !!disabled }} disabled={disabled} onPress={() => { tap(); onPress(); }}
      style={({ pressed }) => [styles.button, main ? { backgroundColor: c.accent, borderColor: c.accent } : { borderColor: c.text }, { opacity: disabled ? 0.4 : 1, transform: [{ scale: pressed ? 0.96 : 1 }] }, style]}
    >
      {icon && <Icon name={icon} size={20} color={fg} />}
      <T size="label" color={fg} style={styles.shrink}>{title}</T>
    </Pressable>
  );
}

/** `strong`: the one to reach for among its neighbours. */
export function IconButton({ icon, label, onPress, on, disabled, strong }: { icon: IconName; label: string; onPress: () => void; on?: boolean; disabled?: boolean; strong?: boolean }) {
  const c = useTheme(), full = on || strong;
  return (
    <Pressable
      accessibilityRole={on === undefined ? "button" : "switch"} accessibilityLabel={label} accessibilityState={on === undefined ? { disabled: !!disabled } : { checked: on }}
      disabled={disabled} hitSlop={4} onPress={() => { tap(); onPress(); }}
      style={({ pressed }) => [styles.icon, strong && styles.large, { backgroundColor: full ? c.accent : c.surface, opacity: disabled ? 0.35 : 1, transform: [{ scale: pressed ? 0.92 : 1 }] }]}
    >
      <Icon name={icon} size={strong ? 26 : 22} color={full ? c.onAccent : c.text} />
    </Pressable>
  );
}

export function Choice<K extends string | number>({ label, options, value, onChange }: { label: string; options: readonly { key: K; label: string }[]; value: K; onChange: (k: K) => void }) {
  const c = useTheme();
  return (
    <View accessibilityRole="radiogroup" accessibilityLabel={label} style={[styles.choice, { backgroundColor: c.sunk }]}>
      {options.map((o) => (
        <Pressable key={o.key} accessibilityRole="radio" accessibilityState={{ checked: o.key === value }} onPress={() => { tap(); onChange(o.key); }}
          style={[styles.option, o.key === value && { backgroundColor: c.accent }]}>
          <T size="label" numberOfLines={1} color={o.key === value ? c.onAccent : c.text}>{o.label}</T>
        </Pressable>
      ))}
    </View>
  );
}

/** Something to mind: a dark box, on any colour. */
export function Notice({ icon = "warning", title, children }: PropsWithChildren<{ icon?: IconName; title: string }>) {
  const dark = useTheme().dark;
  return (
    <Colours of={NIGHT}>
      <View style={[styles.notice, { backgroundColor: dark ? NIGHT.surface : NIGHT.bg }]}>
        <Icon name={icon} size={20} color="#f5e1a4" />
        <View style={styles.fill}><T size="label">{title}</T>{children}</View>
      </View>
    </Colours>
  );
}

const styles = StyleSheet.create({
  headline: { marginTop: 14, marginLeft: -2, paddingBottom: 4 },
  button: { minHeight: 56, borderRadius: 28, borderWidth: 2.5, paddingHorizontal: 22, paddingVertical: 12, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 9 },
  shrink: { flexShrink: 1, textAlign: "center" },
  icon: { width: 48, height: 48, borderRadius: 24, alignItems: "center", justifyContent: "center" },
  large: { width: 60, height: 60, borderRadius: 30 },
  choice: { flexDirection: "row", borderRadius: 26, padding: 4 },
  option: { flex: 1, minHeight: 44, borderRadius: 22, alignItems: "center", justifyContent: "center", paddingHorizontal: 6 },
  notice: { flexDirection: "row", gap: 12, borderRadius: 22, padding: 16, paddingRight: 18 },
  fill: { flex: 1, gap: 4 },
});
