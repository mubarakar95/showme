import { Image } from "expo-image";
import { StyleSheet, View, type ImageStyle, type StyleProp } from "react-native";

import { poster, type Tutorial } from "@/lib/library";
import { useTheme } from "@/lib/theme";
import { Icon } from "./kit";

/** One moment of a tutorial. One that was just written has none until its scene has been drawn once. */
export function Poster({ tutorial, style }: { tutorial: Tutorial; style: StyleProp<ImageStyle> }) {
  const c = useTheme(), source = poster(tutorial);
  if (source) return <Image source={source} style={style} contentFit="cover" transition={150} />;
  return <View style={[style as object, styles.none, { backgroundColor: c.tint }]}><Icon name="hand-left-outline" size={34} color={c.accent} /></View>;
}

const styles = StyleSheet.create({ none: { alignItems: "center", justifyContent: "center" } });
