import { Tabs } from "expo-router/js-tabs";

import { useSafeAreaInsets } from "react-native-safe-area-context";

import { FONT, useTheme } from "@/lib/theme";
import { Icon } from "@/ui/kit";

export default function TabLayout() {
  const c = useTheme(), bottom = useSafeAreaInsets().bottom;
  return (
    <Tabs screenOptions={{
      headerShown: false, tabBarActiveTintColor: c.accent, tabBarInactiveTintColor: c.soft, sceneStyle: { backgroundColor: c.bg },
      tabBarStyle: { backgroundColor: c.surface, borderTopColor: c.line, height: 60 + bottom, paddingTop: 5 }, tabBarLabelStyle: { fontFamily: FONT.semibold, fontSize: 12, lineHeight: 16 },
    }}>
      <Tabs.Screen name="index" options={{ title: "Show me how", tabBarIcon: ({ color, focused }) => <Icon name={focused ? "hand-left" : "hand-left-outline"} color={color as string} size={23} /> }} />
      <Tabs.Screen name="check" options={{ title: "Check my maths", tabBarIcon: ({ color, focused }) => <Icon name={focused ? "pencil" : "pencil-outline"} color={color as string} size={22} /> }} />
    </Tabs>
  );
}
