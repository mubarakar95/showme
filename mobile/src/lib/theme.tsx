import { createContext, useContext, useMemo, type PropsWithChildren } from "react";
import { useColorScheme } from "react-native";

import { paper, type Paper } from "@/shared/papers";

const INKY = "#13302c", WHITE = "#fbfefc";
/** The mark of the logo, and what is under way. */
export const MARK = "#d9573f";

const light = {
  dark: false, bg: "#e9f3ef", surface: WHITE, sunk: "#d5e5df", line: "#c0d3cc", text: INKY, soft: "#47615b",
  accent: INKY, onAccent: WHITE, error: "#b2371f", ok: "#1d6d4b",
};
export type Theme = typeof light;
const dark: Theme = {
  dark: true, bg: "#0f2421", surface: "#1b3833", sunk: "#27473f", line: "#34554d", text: "#eaf4f0", soft: "#a9c1b9",
  accent: "#eaf4f0", onAccent: INKY, error: "#ff9a86", ok: "#83d3ab",
};
/** On the dark panels, which are the same by day and by night. */
export const NIGHT: Theme = { ...dark, bg: INKY, surface: "#214640", sunk: "#214640", line: "#3a5c54" };

/** One colour on the way to another. */
export const mix = (a: string, b: string, k: number) => `#${[1, 3, 5].map((i) => { const x = parseInt(a.slice(i, i + 2), 16), y = parseInt(b.slice(i, i + 2), 16); return Math.round(x + (y - x) * k).toString(16).padStart(2, "0"); }).join("")}`;

const onPaper = (p: Paper): Theme => ({
  ...light, bg: p.bg, surface: mix(p.bg, WHITE, 0.55), sunk: mix(p.bg, INKY, 0.1), line: mix(p.bg, INKY, 0.2), soft: mix(INKY, p.bg, 0.16), error: "#a02c16", ok: "#17593d",
});

const Around = createContext<Theme | null>(null);
/** The colours where you are: those of the sheet around you, or else of the day or the night. */
export const useTheme = (): Theme => { const night = useColorScheme() === "dark", around = useContext(Around); return around ?? (night ? dark : light); };
export const Colours = ({ of, children }: PropsWithChildren<{ of: Theme }>) => <Around.Provider value={of}>{children}</Around.Provider>;

/** The sheet of a job: its picture always lies on `paper`; the words next to it are on the same sheet by day, and on a dark one by night. */
export function useSheet(title: string) {
  const night = useColorScheme() === "dark";
  return useMemo(() => { const p = paper(title), on = onPaper(p); return { paper: p.bg, on, words: night ? dark : on }; }, [title, night]);
}

/** What is drawn on a page stays the same in both, because paper is always white. */
export const INK = { pen: "#1d3a5f", paper: "#f6faf7", rule: "#cfe1ea", margin: "#eab3ac", error: "#c9432c", ok: "#26805a", hint: "#2a62ad" };

export const FONT = { text: "ShowMe Text", strong: "ShowMe Strong", say: "ShowMe Say", display: "ShowMe Display", hand: "Caveat_700Bold" };
export const FONTS = {
  [FONT.text]: require("../../assets/fonts/ShowMe-Text.ttf"), [FONT.strong]: require("../../assets/fonts/ShowMe-Strong.ttf"),
  [FONT.say]: require("../../assets/fonts/ShowMe-Say.ttf"), [FONT.display]: require("../../assets/fonts/ShowMe-Display.ttf"),
};
