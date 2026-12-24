import { Caveat_700Bold } from "@expo-google-fonts/caveat";
import { Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold } from "@expo-google-fonts/inter";
import { useFonts } from "expo-font";
import { Stack } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect } from "react";
import { StyleSheet } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";

import { EngineProvider } from "@/lib/engine";
import { useTheme } from "@/lib/theme";
import { WriterProvider } from "@/lib/writer";

SplashScreen.preventAutoHideAsync().catch(() => {});

export default function Layout() {
  const c = useTheme(), [loaded, failed] = useFonts({ Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold, Caveat_700Bold }), ready = loaded || !!failed;
  useEffect(() => { if (ready) SplashScreen.hideAsync().catch(() => {}); }, [ready]);
  if (!ready) return null;
  return (
    <GestureHandlerRootView style={styles.fill}>
      <EngineProvider>
        <WriterProvider>
          <StatusBar style="auto" />
          <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: c.bg } }}>
            <Stack.Screen name="(tabs)" />
            <Stack.Screen name="ask" />
            <Stack.Screen name="tutorial/[slug]" />
            <Stack.Screen name="write" options={{ gestureEnabled: false }} />
            <Stack.Screen name="photo" />
          </Stack>
        </WriterProvider>
      </EngineProvider>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({ fill: { flex: 1 } });
