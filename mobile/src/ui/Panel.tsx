import type { PropsWithChildren } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { Colours, NIGHT } from "@/lib/theme";

/** The dark panel at the bottom of a page of maths: what the checker says. */
export const Panel = ({ children }: PropsWithChildren) => (
  <Colours of={NIGHT}><View style={[styles.panel, { paddingBottom: Math.max(useSafeAreaInsets().bottom, 14) }]}>{children}</View></Colours>
);

const styles = StyleSheet.create({ panel: { gap: 12, padding: 18, borderTopLeftRadius: 28, borderTopRightRadius: 28, backgroundColor: NIGHT.bg } });
