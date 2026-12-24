import type { PropsWithChildren } from "react";
import { StyleSheet, View } from "react-native";

/** Keeps an embedded page working out of sight: too small to see, but not "hidden", which would pause it. */
export const Unseen = ({ children }: PropsWithChildren) => (
  <View style={styles.unseen} pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">{children}</View>
);

const styles = StyleSheet.create({ unseen: { position: "absolute", width: 2, height: 2, left: 0, top: 0, opacity: 0.01, overflow: "hidden" } });
