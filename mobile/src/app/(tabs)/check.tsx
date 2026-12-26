import { router } from "expo-router";
import { ScrollView, StyleSheet, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Svg, { Path } from "react-native-svg";

import { handwrite } from "@/shared/handwriting";
import { strokePath, type Mark } from "@/lib/marks";
import { INK, useTheme } from "@/lib/theme";
import { Brand } from "@/ui/Logo";
import { Button, Headline, T } from "@/ui/kit";
import { Marks, Paper } from "@/ui/Marks";
import { Ruled } from "@/ui/Ruled";
import { useBarRoom } from "@/ui/TabBar";

const steady = () => 0.5;
const SAMPLE = ["3x + 5 = 20", "3x = 25"].flatMap((t, i) => handwrite(t, 90, 62 + i * 110, 76, steady)).map(strokePath);
const MARKS: Mark[] = [
  { type: "circle", tone: "error", box: [80, 162, 404, 258] },
  { type: "ghost_ink", text: "3x = 15", at: [450, 248], size: 96 },
  { type: "note", tone: "error", text: "Subtract 5 from both sides", at: [440, 318], target: [380, 244] },
];

export default function Check() {
  const c = useTheme(), top = useSafeAreaInsets().top, room = useBarRoom(), width = useWindowDimensions().width, w = Math.min(width - 36, 560);
  return (
    <View style={styles.fill}>
      <Ruled />
      <ScrollView contentContainerStyle={[styles.body, { paddingTop: top + 14, paddingBottom: room }]} showsVerticalScrollIndicator={false}>
        <Brand />
        <Headline>Check my working</Headline>
        <T>Solve an equation by hand. The first wrong line gets a circle, with the right one beside it.</T>
        <View style={[styles.sample, { width: w, height: w * 0.4 }]} accessible accessibilityLabel="Example: in 3x + 5 = 20, the second line 3x = 25 is circled and 3x = 15 is written next to it.">
          <Paper height={400} />
          <View style={StyleSheet.absoluteFill}><Svg viewBox="0 0 1000 400" width="100%" height="100%">{SAMPLE.map((d, i) => <Path key={i} d={d} stroke={INK.pen} strokeWidth={5} strokeLinecap="round" fill="none" />)}</Svg></View>
          <View style={StyleSheet.absoluteFill}><Marks items={MARKS} view={[1000, 400]} /></View>
        </View>
        <View style={styles.ways}>
          <Button title="Write it here" icon="pencil" onPress={() => router.push("/write")} />
          <Button title="Photograph my page" icon="camera" look="plain" onPress={() => router.push("/photo")} style={{ backgroundColor: c.bg }} />
          <Button title="Choose a photo" icon="image" look="plain" onPress={() => router.push("/photo?from=library")} style={{ backgroundColor: c.bg }} />
        </View>
        <T size="small">Linear and quadratic equations, one line under another. Your writing is read on this phone and isn't sent anywhere. The first time, the checker downloads about 25 MB.</T>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  body: { padding: 18, gap: 18, maxWidth: 596, width: "100%", alignSelf: "center" },
  sample: { borderRadius: 22, overflow: "hidden", backgroundColor: "#ffffff", boxShadow: "0px 10px 28px rgba(19, 48, 44, 0.16)" },
  ways: { gap: 10 },
});
