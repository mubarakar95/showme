import { router } from "expo-router";
import type { PropsWithChildren } from "react";
import { StyleSheet, View } from "react-native";

import { IconButton, T } from "./kit";

export const back = (to: "/" | "/check" = "/check") => (router.canGoBack() ? router.back() : router.replace(to));

/** `to`: where Back leads if there is nothing to go back to. */
export const Top = ({ title, to, children }: PropsWithChildren<{ title: string; to?: "/" | "/check" }>) => (
  <View style={styles.bar} pointerEvents="box-none"><IconButton icon="chevron-back" label="Back" onPress={() => back(to)} /><T size="head" numberOfLines={1} style={styles.name}>{title}</T>{children}</View>
);

export const BAR = 64;
const styles = StyleSheet.create({ bar: { height: BAR, flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 14 }, name: { flex: 1, marginLeft: 6 } });
