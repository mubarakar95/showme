import { CameraView, useCameraPermissions } from "expo-camera";
import { Image } from "expo-image";
import { ImageManipulator, SaveFormat } from "expo-image-manipulator";
import * as ImagePicker from "expo-image-picker";
import { useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Alert, Linking, Pressable, StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useChecker } from "@/lib/engine";
import { perspective, zoomTo, type Point } from "@/lib/marks";
import { useTheme } from "@/lib/theme";
import { Button, Icon, T, tap } from "@/ui/kit";
import { Marks } from "@/ui/Marks";
import { back, Top } from "@/ui/Top";
import { Verdict } from "@/ui/Verdict";

const LONG = 2000;                      // pixels: enough to read small writing, small enough to hand over at once

/** The photo upright, no larger than it needs to be, as a JPEG whatever it was. */
async function prepare(uri: string, w: number, h: number) {
  const job = ImageManipulator.manipulate(uri);
  if (Math.max(w, h) > LONG) job.resize(w > h ? { width: LONG } : { height: LONG });
  const { base64 } = await (await job.renderAsync()).saveAsync({ base64: true, compress: 0.9, format: SaveFormat.JPEG });
  if (!base64) throw new Error("The photo couldn't be read.");
  return base64.startsWith("data:") ? base64 : `data:image/jpeg;base64,${base64}`;
}

export default function Photo() {
  const c = useTheme(), inset = useSafeAreaInsets(), checker = useChecker(), { check, reset, overlay, corners, size, busy } = checker;
  const { from } = useLocalSearchParams<{ from?: string }>(), library = from === "library", [photo, setPhoto] = useState<string | null>(null);

  const use = useCallback(async (p: { uri: string; width: number; height: number }) => {
    const data = await prepare(p.uri, p.width, p.height);
    reset(); setPhoto(data); check({ type: "photo", data });
  }, [check, reset]);
  const pick = useCallback(async (first?: boolean) => {
    const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"] }), chosen = r.assets?.[0];
    if (chosen) await use(chosen).catch((e) => Alert.alert("That photo didn't open", String(e?.message ?? e))); else if (first) back();
  }, [use]);
  const asked = useRef(false);
  useEffect(() => { if (library && !asked.current) { asked.current = true; pick(true); } }, [library, pick]);

  const H = useMemo(() => (corners && size ? perspective(corners, size) : null), [corners, size]);
  const [view, setView] = useState<Point>([0, 0]), [close, setClose] = useState(true), zoom = useSharedValue({ scale: 1, x: 0, y: 0 });
  useEffect(() => { zoom.value = withTiming(corners && size && close && view[0] ? zoomTo(corners, size, view) : { scale: 1, x: 0, y: 0 }, { duration: 350 }); }, [corners, size, close, view, zoom]);
  const zoomed = useAnimatedStyle(() => ({ transform: [{ translateX: zoom.value.x }, { translateY: zoom.value.y }, { scale: zoom.value.scale }] }));
  return (
    <View style={[styles.fill, { backgroundColor: c.bg, paddingTop: inset.top }]}>
      <Top title={photo ? "Your page" : "Photograph my page"} />
      <View style={styles.view} onLayout={(e) => setView([e.nativeEvent.layout.width, e.nativeEvent.layout.height])}>
        {photo ? (
          <Pressable style={styles.fill} disabled={!H} accessibilityRole="button" accessibilityLabel={close ? "Your page, close up. Tap for the whole photo." : "Your photo. Tap to move in on the page."} onPress={() => { tap(); setClose(!close); }}>
            <Animated.View style={[StyleSheet.absoluteFill, zoomed]}>
            <Image source={{ uri: photo }} style={StyleSheet.absoluteFill} contentFit="contain" />
            {H && size && overlay && !busy && <View style={StyleSheet.absoluteFill} pointerEvents="none"><Marks items={overlay.items} view={size} H={H} fit="xMidYMid" /></View>}
            </Animated.View>
            {H && <View style={styles.lens}><Icon name={close ? "contract" : "expand"} size={18} color="#fff" /></View>}
          </Pressable>
        ) : !library && <Camera onPhoto={use} />}
      </View>
      {photo && (
        <View style={[styles.panel, { backgroundColor: c.surface, borderTopColor: c.line, paddingBottom: Math.max(inset.bottom, 14) }]}>
          <Verdict checker={checker} idle="I couldn't find any lines. Try again with the whole page in view, in good light." />
          <Button title={library ? "Choose another photo" : "Take another"} look="plain" icon={library ? "image" : "camera"} onPress={() => (library ? pick() : (reset(), setPhoto(null)))} />
        </View>
      )}
    </View>
  );
}

function Camera({ onPhoto }: { onPhoto: (p: { uri: string; width: number; height: number }) => Promise<void> }) {
  const [permission, request] = useCameraPermissions(), camera = useRef<CameraView>(null), [ready, setReady] = useState(false), [taking, setTaking] = useState(false), [problem, setProblem] = useState(""), bottom = useSafeAreaInsets().bottom;
  if (!permission) return null;
  if (!permission.granted) return (
    <View style={styles.ask}>
      <T size="title">Let ShowMe see your page</T>
      <T soft>The camera reads the maths on the paper in front of it. The picture stays on this phone.</T>
      {permission.canAskAgain ? <Button title="Use the camera" icon="camera" onPress={request} /> : <Button title="Open settings" icon="settings-outline" onPress={() => Linking.openSettings()} />}
    </View>
  );
  const shoot = async () => {
    setTaking(true); tap();
    try {
      const p = await camera.current?.takePictureAsync({ quality: 0.9 });
      if (p) await onPhoto(p); else setProblem("No picture came back. Try again.");
    } catch (e) { setProblem(String((e as Error).message)); }
    setTaking(false);
  };
  return (
    <View style={styles.fill}>
      <View style={styles.fill}>
      <CameraView ref={camera} style={StyleSheet.absoluteFill} facing="back" onCameraReady={() => setReady(true)} onMountError={(e) => setProblem(e.message)} />
      <View style={styles.guide} pointerEvents="none"><View style={styles.frame} /></View>
      </View>
      <View style={[styles.shoot, { paddingBottom: Math.max(bottom, 18) }]}>
        <T size="small" color="#fff" style={styles.tip}>{problem || "Fit the whole page in the frame"}</T>
        <Pressable accessibilityRole="button" accessibilityLabel="Take the photo" disabled={!ready || taking} onPress={shoot} style={({ pressed }) => [styles.ring, { opacity: !ready || taking ? 0.4 : pressed ? 0.7 : 1 }]}><View style={styles.shutter} /></Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  view: { flex: 1, backgroundColor: "#0b0d12", overflow: "hidden" },
  panel: { gap: 10, padding: 16, borderTopWidth: StyleSheet.hairlineWidth },
  lens: { position: "absolute", right: 12, top: 12, width: 36, height: 36, borderRadius: 11, backgroundColor: "#0b0d12b0", alignItems: "center", justifyContent: "center" },
  ask: { flex: 1, justifyContent: "center", padding: 24, gap: 14 },
  guide: { flex: 1, alignItems: "center", justifyContent: "center", padding: 16 },
  frame: { height: "100%", maxWidth: "88%", aspectRatio: 1000 / 1414, borderRadius: 14, borderWidth: 3, borderColor: "#6a89ff" },
  shoot: { alignItems: "center", gap: 12, paddingTop: 14 },
  tip: { textAlign: "center", paddingHorizontal: 16 },
  ring: { width: 74, height: 74, borderRadius: 37, borderWidth: 4, borderColor: "#fff", padding: 5 },
  shutter: { flex: 1, borderRadius: 30, backgroundColor: "#fff" },
});
