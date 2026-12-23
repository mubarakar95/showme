import { useColorScheme } from "react-native";

const light = {
  dark: false, bg: "#f3f5fa", surface: "#ffffff", sunk: "#e6eaf3", line: "#d8deea", text: "#131a2e", soft: "#56607a",
  accent: "#3558d4", onAccent: "#ffffff", tint: "#e3e9fd", error: "#c9353a", ok: "#1f7f54", warn: "#fff3d9", warnText: "#6b4700", warnLine: "#e0a21c",
};
const dark: typeof light = {
  dark: true, bg: "#0b0d12", surface: "#151a26", sunk: "#1f2635", line: "#29314293", text: "#eef0f6", soft: "#a4adc0",
  accent: "#6a89ff", onAccent: "#0b0d12", tint: "#1c2748", error: "#ff7b7f", ok: "#57c795", warn: "#2b2413", warnText: "#f5cf85", warnLine: "#f5a524",
};
export type Theme = typeof light;
export const useTheme = (): Theme => (useColorScheme() === "dark" ? dark : light);

/** What is drawn on a page stays the same in both themes, because paper is always white. */
export const INK = { pen: "#1d2b53", paper: "#fdfcf8", rule: "#c9d8ee", error: "#e5484d", ok: "#30a46c", hint: "#3e63dd" };

export const FONT = { regular: "Inter_400Regular", medium: "Inter_500Medium", semibold: "Inter_600SemiBold", bold: "Inter_700Bold", hand: "Caveat_700Bold" };
