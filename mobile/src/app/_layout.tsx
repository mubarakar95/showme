import { useFonts } from "expo-font";
import { Stack } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect } from "react";
import { StyleSheet } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";

import { FONTS, useTheme } from "@/lib/theme";
import { WriterProvider } from "@/lib/writer";

SplashScreen.preventAutoHideAsync().catch(() => {});

export default function Layout() {
  const c = useTheme(), [loaded, failed] = useFonts(FONTS), ready = loaded || !!failed;
  useEffect(() => { if (ready) SplashScreen.hideAsync().catch(() => {}); }, [ready]);
  if (!ready) return null;
  return (
    <GestureHandlerRootView style={styles.fill}>
      <WriterProvider>
        <StatusBar style="auto" />
        <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: c.bg } }}>
          <Stack.Screen name="index" />
          <Stack.Screen name="ask" />
          <Stack.Screen name="tutorial/[slug]" />
        </Stack>
      </WriterProvider>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({ fill: { flex: 1 } });
