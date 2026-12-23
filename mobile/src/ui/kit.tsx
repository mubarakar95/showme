import Ionicons from "@expo/vector-icons/Ionicons";
import * as Haptics from "expo-haptics";
import type { ComponentProps, PropsWithChildren } from "react";
import { Platform, Pressable, StyleSheet, Text, View, type StyleProp, type TextProps, type ViewStyle } from "react-native";

import { FONT, useTheme } from "@/lib/theme";

const SIZES = {
  display: { fontSize: 32, lineHeight: 37, fontFamily: FONT.bold, letterSpacing: -0.8 },
  title: { fontSize: 23, lineHeight: 29, fontFamily: FONT.bold, letterSpacing: -0.4 },
  head: { fontSize: 17, lineHeight: 23, fontFamily: FONT.semibold, letterSpacing: -0.1 },
  body: { fontSize: 16, lineHeight: 23, fontFamily: FONT.regular },
  label: { fontSize: 15, lineHeight: 20, fontFamily: FONT.semibold },
  small: { fontSize: 14, lineHeight: 19, fontFamily: FONT.regular },
} as const;

export function T({ size = "body", soft, color, style, ...rest }: TextProps & { size?: keyof typeof SIZES; soft?: boolean; color?: string }) {
  const c = useTheme();
  return <Text {...rest} maxFontSizeMultiplier={1.6} style={[SIZES[size], { color: color ?? (soft ? c.soft : c.text) }, style]} />;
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
      style={({ pressed }) => [styles.button, { backgroundColor: main ? c.accent : c.sunk, opacity: disabled ? 0.45 : pressed ? 0.75 : 1 }, style]}
    >
      {icon && <Icon name={icon} size={20} color={fg} />}
      <T size="label" color={fg} style={styles.shrink}>{title}</T>
    </Pressable>
  );
}

export function IconButton({ icon, label, onPress, on, disabled }: { icon: IconName; label: string; onPress: () => void; on?: boolean; disabled?: boolean }) {
  const c = useTheme();
  return (
    <Pressable
      accessibilityRole={on === undefined ? "button" : "switch"} accessibilityLabel={label} accessibilityState={on === undefined ? { disabled: !!disabled } : { checked: on }}
      disabled={disabled} hitSlop={4} onPress={() => { tap(); onPress(); }}
      style={({ pressed }) => [styles.icon, { backgroundColor: on ? c.tint : c.sunk, opacity: disabled ? 0.35 : pressed ? 0.7 : 1 }]}
    >
      <Icon name={icon} color={on ? c.accent : c.text} />
    </Pressable>
  );
}

export function Choice<K extends string | number>({ label, options, value, onChange }: { label: string; options: readonly { key: K; label: string }[]; value: K; onChange: (k: K) => void }) {
  const c = useTheme();
  return (
    <View accessibilityRole="radiogroup" accessibilityLabel={label} style={[styles.choice, { backgroundColor: c.sunk }]}>
      {options.map((o) => (
        <Pressable key={o.key} accessibilityRole="radio" accessibilityState={{ checked: o.key === value }} onPress={() => { tap(); onChange(o.key); }}
          style={[styles.option, o.key === value && { backgroundColor: c.surface }]}>
          <T size="label" numberOfLines={1} color={o.key === value ? c.text : c.soft}>{o.label}</T>
        </Pressable>
      ))}
    </View>
  );
}

export function Notice({ icon = "warning", title, children }: PropsWithChildren<{ icon?: IconName; title: string }>) {
  const c = useTheme();
  return (
    <View style={[styles.notice, { backgroundColor: c.warn }]}>
      <Icon name={icon} size={20} color={c.warnLine} />
      <View style={styles.fill}><T size="label" color={c.warnText}>{title}</T>{children}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  button: { minHeight: 52, borderRadius: 14, paddingHorizontal: 18, paddingVertical: 12, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 9 },
  shrink: { flexShrink: 1, textAlign: "center" },
  icon: { width: 46, height: 46, borderRadius: 14, alignItems: "center", justifyContent: "center" },
  choice: { flexDirection: "row", borderRadius: 13, padding: 4 },
  option: { flex: 1, minHeight: 40, borderRadius: 10, alignItems: "center", justifyContent: "center", paddingHorizontal: 6 },
  notice: { flexDirection: "row", gap: 11, borderRadius: 14, padding: 14 },
  fill: { flex: 1, gap: 3 },
});
