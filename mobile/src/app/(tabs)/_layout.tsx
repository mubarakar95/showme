import { Tabs } from "expo-router/js-tabs";

import { useTheme } from "@/lib/theme";
import { TabBar, TABS } from "@/ui/TabBar";

export default function TabLayout() {
  const c = useTheme();
  return (
    <Tabs tabBar={(p) => <TabBar {...p} />} screenOptions={{ headerShown: false, sceneStyle: { backgroundColor: c.bg } }}>
      {Object.entries(TABS).map(([name, t]) => <Tabs.Screen key={name} name={name} options={{ title: t.title }} />)}
    </Tabs>
  );
}
