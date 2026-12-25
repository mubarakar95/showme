import { StyleSheet, useWindowDimensions, View } from "react-native";

import { INK, useTheme } from "@/lib/theme";

const LINE = 44;
/** Behind the page about maths: a page of an exercise book. */
export function Ruled() {
  const c = useTheme(), rows = Math.ceil(useWindowDimensions().height / LINE);
  return (
    <View style={[StyleSheet.absoluteFill, { backgroundColor: c.dark ? c.bg : INK.paper }]} pointerEvents="none">
      {Array.from({ length: rows }, (_, i) => <View key={i} style={[styles.rule, { top: (i + 1) * LINE, backgroundColor: c.dark ? c.surface : INK.rule }]} />)}
      <View style={[styles.margin, { backgroundColor: c.dark ? "#5b3a35" : INK.margin }]} />
    </View>
  );
}

const styles = StyleSheet.create({ rule: { position: "absolute", left: 0, right: 0, height: 1.5 }, margin: { position: "absolute", top: 0, bottom: 0, left: 9, width: 1.5 } });
