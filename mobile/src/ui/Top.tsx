import { router } from "expo-router";
import type { PropsWithChildren } from "react";
import { StyleSheet, View } from "react-native";

import { IconButton, T } from "./kit";

export const back = () => (router.canGoBack() ? router.back() : router.replace("/check"));

export const Top = ({ title, children }: PropsWithChildren<{ title: string }>) => (
  <View style={styles.bar}><IconButton icon="chevron-back" label="Back" onPress={back} /><T size="head" numberOfLines={1} style={styles.name}>{title}</T>{children}</View>
);

const styles = StyleSheet.create({ bar: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, paddingVertical: 7 }, name: { flex: 1, marginLeft: 4 } });
