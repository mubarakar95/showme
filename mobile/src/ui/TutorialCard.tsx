import { router } from "expo-router";
import { memo } from "react";
import { Pressable, StyleSheet, View } from "react-native";

import { addressOf, type Tutorial } from "@/lib/library";
import { Colours, MARK, useSheet } from "@/lib/theme";
import { T, tap } from "./kit";
import { Picture } from "./Picture";

type Props = { tutorial: Tutorial; at?: number; wide?: boolean };

/** A job as a sheet of its own colour. `wide`: one on its own. With `at` it is where you left off. */
export const TutorialCard = memo(({ tutorial, at, wide = at !== undefined }: Props) => {
  const { paper, on } = useSheet(tutorial.title), n = tutorial.steps.length, going = at !== undefined;
  return (
    <Colours of={on}>
      <Pressable
        accessibilityRole="button" accessibilityLabel={going ? `Continue: ${tutorial.title}, step ${at + 1} of ${n}` : `${tutorial.title}, ${n} steps`}
        onPress={() => { tap(); router.push(`/tutorial/${addressOf(tutorial)}`); }}
        style={({ pressed }) => [wide ? styles.wide : styles.tile, { backgroundColor: paper, opacity: pressed ? 0.85 : 1 }]}
      >
        <Picture tutorial={tutorial} style={wide ? styles.side : styles.picture} />
        <View style={wide ? styles.words : styles.name}>
          {going && <T size="small">Carry on</T>}
          <T size={wide ? "head" : "label"} numberOfLines={3}>{tutorial.title}</T>
          {wide && <T size="small" soft>{going ? `Step ${at + 1} of ${n}` : `${n} steps`}</T>}
          {going && <View style={[styles.track, { backgroundColor: on.line }]}><View style={[styles.done, { width: `${(100 * (at + 1)) / n}%` }]} /></View>}
        </View>
      </Pressable>
    </Colours>
  );
});

const styles = StyleSheet.create({
  tile: { aspectRatio: 1.04, overflow: "hidden" },
  name: { paddingHorizontal: 13, paddingTop: 12 },
  picture: { position: "absolute", left: 0, right: 0, bottom: 0, width: "100%", aspectRatio: 1.6 },
  wide: { borderRadius: 26, overflow: "hidden", minHeight: 148 },
  side: { position: "absolute", right: -18, bottom: 0, height: "100%", aspectRatio: 1.6 },
  words: { padding: 18, gap: 3, width: "56%", flexGrow: 1 },
  track: { height: 6, borderRadius: 3, marginTop: "auto", overflow: "hidden" },
  done: { height: 6, borderRadius: 3, backgroundColor: MARK },
});
