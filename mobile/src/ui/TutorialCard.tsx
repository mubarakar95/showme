import { Image } from "expo-image";
import { router } from "expo-router";
import { memo } from "react";
import { Pressable, StyleSheet, View } from "react-native";

import { poster, slugOf, type Tutorial } from "@/lib/library";
import { useTheme } from "@/lib/theme";
import { T, tap } from "./kit";

/** A tutorial in the library. With `at` it is the wide one at the top: where you left off. */
export const TutorialCard = memo(({ tutorial, at }: { tutorial: Tutorial; at?: number }) => {
  const c = useTheme(), n = tutorial.steps.length, going = at !== undefined;
  return (
    <Pressable
      accessibilityRole="button" accessibilityLabel={going ? `Continue: ${tutorial.title}, step ${at + 1} of ${n}` : `${tutorial.title}, ${n} steps`}
      onPress={() => { tap(); router.push(`/tutorial/${slugOf(tutorial.title)}`); }}
      style={({ pressed }) => [going ? styles.wide : styles.card, { backgroundColor: c.surface, opacity: pressed ? 0.8 : 1 }]}
    >
      <Image source={poster(tutorial)} style={going ? styles.side : styles.picture} contentFit="cover" transition={150} />
      <View style={styles.words}>
        {going && <T size="small" soft>Carry on</T>}
        <T size="label" numberOfLines={2}>{tutorial.title}</T>
        <T size="small" soft>{going ? `Step ${at + 1} of ${n}` : `${n} steps`}</T>
        {going && <View style={[styles.track, { backgroundColor: c.sunk }]}><View style={[styles.done, { backgroundColor: c.accent, width: `${(100 * (at + 1)) / n}%` }]} /></View>}
      </View>
    </Pressable>
  );
});

const styles = StyleSheet.create({
  card: { flex: 1, borderRadius: 16, overflow: "hidden" },
  picture: { width: "100%", aspectRatio: 16 / 10 },
  wide: { flexDirection: "row", borderRadius: 16, overflow: "hidden" },
  side: { width: 132, minHeight: 104 },
  words: { padding: 12, gap: 2, flexShrink: 1, flexGrow: 1 },
  track: { height: 5, borderRadius: 3, marginTop: 8, overflow: "hidden" },
  done: { height: 5, borderRadius: 3 },
});
