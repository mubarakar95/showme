import { Image } from "expo-image";
import { StyleSheet, View, type ImageStyle, type StyleProp } from "react-native";

import { picture, type Tutorial } from "@/lib/library";
import { Hand } from "./Hand";

/** One moment of a tutorial, on its paper. One that was just written has none until its scene has been drawn once. */
export function Picture({ tutorial, style }: { tutorial: Tutorial; style: StyleProp<ImageStyle> }) {
  const source = picture(tutorial);
  if (source) return <Image source={source} style={style} contentFit="cover" transition={150} />;
  return <View style={[style as object, styles.none]}><Hand size={64} /></View>;
}

const styles = StyleSheet.create({ none: { alignItems: "center", justifyContent: "center" } });
