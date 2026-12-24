import { useKeepAwake } from "expo-keep-awake";
import { router, useLocalSearchParams } from "expo-router";
import * as Speech from "expo-speech";
import { useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, useWindowDimensions, View } from "react-native";
import Animated, { FadeIn, FadeOut } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { find, things, type Tutorial } from "@/lib/library";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import { clock, useCountdown } from "@/lib/useCountdown";
import { usePlayer } from "@/lib/usePlayer";
import { useWritten } from "@/lib/written";
import { EmbeddedPage } from "@/ui/EmbeddedPage";
import { Button, buzz, Icon, IconButton, Notice, T, tap } from "@/ui/kit";
import { Poster } from "@/ui/Poster";

export default function TutorialScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>(), written = useWritten((s) => s.items.find((t) => t.slug === slug)), tutorial = written ?? find(slug), top = useSafeAreaInsets().top;
  if (tutorial) return <Player key={slug} slug={slug} tutorial={tutorial} />;
  return <View style={[styles.lost, { paddingTop: top + 40 }]}><T size="title">This tutorial isn't here</T><Button title="Open the library" onPress={() => router.replace("/")} /></View>;
}

const leave = () => (router.canGoBack() ? router.back() : router.replace("/"));

function Player({ slug, tutorial }: { slug: string; tutorial: Tutorial }) {
  useKeepAwake(undefined, { suppressDeactivateWarnings: true });
  const c = useTheme(), inset = useSafeAreaInsets(), { width, height } = useWindowDimensions(), { voice, auto, set, reach, finish } = useStore();
  const [left] = useState(() => useStore.getState().progress[slug] ?? 0), [begun, setBegun] = useState(false), [listed, setListed] = useState(false);
  const { page, onMessage, broke, at, scene, last, go, play, setAuto } = usePlayer(tutorial, left, auto);
  const step = tutorial.steps[at.step]!, following = tutorial.steps[at.step + 1], wait = step.wait_s && step.wait_s <= 7200 ? step.wait_s : 0;
  const timer = useCountdown(() => { buzz("Success"); if (useStore.getState().voice) Speech.speak("Time's up."); });
  const finished = begun && at.done;

  useEffect(() => { if (begun && !at.done) reach(slug, at.step); }, [begun, at.step, at.done, slug, reach]);
  useEffect(() => {
    if (!begun || !voice) return;
    Speech.stop(); Speech.speak(step.say);
    return () => { Speech.stop(); };
  }, [begun, voice, step]);

  const begin = (from: number) => { setBegun(true); go(from); play(true); };
  const next = () => {
    if (at.step < last) { go(at.step + 1); play(true); return; }
    finish(slug); buzz("Success"); leave();
  };
  const stage = Math.min(width, (height * 0.5 * 16) / 9);

  return (
    <View style={[styles.fill, { backgroundColor: c.bg, paddingTop: inset.top }]}>
      <View style={styles.bar}>
        <IconButton icon="chevron-back" label="Back" onPress={leave} />
        <T size="head" numberOfLines={1} style={styles.name}>{begun ? tutorial.title : ""}</T>
        {begun && <IconButton icon={voice ? "volume-high" : "volume-mute"} label="Read the steps aloud" on={voice} onPress={() => set({ voice: !voice })} />}
        {begun && <IconButton icon="repeat" label="Repeat each step until I tap next" on={!auto} onPress={() => { set({ auto: !auto }); setAuto(!auto); }} />}
      </View>

      {!tutorial.plain && <View style={[styles.stage, { width: stage, height: (stage * 9) / 16 }]}>
        <EmbeddedPage ref={page} page="stage" onMessage={onMessage} onError={broke} />
        {(!begun || scene !== "drawn") && (
          <Animated.View exiting={FadeOut.duration(250)} style={StyleSheet.absoluteFill}>
            <Poster tutorial={tutorial} style={StyleSheet.absoluteFill} />
            {begun && <View style={styles.loading}><T size="small" color="#fff">{scene === "loading" ? "Setting the scene…" : "This phone can't draw the scene. Follow the words."}</T></View>}
          </Animated.View>
        )}
      </View>}

      <ScrollView style={styles.fill} contentContainerStyle={styles.body}>
        {!begun ? <Before tutorial={tutorial} /> : (
          <>
            <Progress tutorial={tutorial} step={at.step} p={at.p} go={go} />
            <Animated.View key={at.step} entering={FadeIn.duration(180)} style={styles.step}>
              <T size="label" color={c.accent}>Step {at.step + 1} of {last + 1}</T>
              <T size="title" accessibilityLiveRegion="polite">{step.say}</T>
              {!!step.tip && <T soft>{step.tip}</T>}
            </Animated.View>
            {(wait > 0 || timer.left !== null) && (
              <View style={[styles.timer, { backgroundColor: c.surface }]}>
                <T size="title" style={styles.clock} accessibilityLabel={`${timer.left ?? wait} seconds`}>{clock(timer.left ?? Math.round(wait))}</T>
                {timer.left === null ? <Button title="Start timer" icon="timer-outline" look="plain" onPress={() => timer.start(wait)} /> : <Button title="Stop timer" look="plain" onPress={timer.stop} />}
              </View>
            )}
            <Pressable accessibilityRole="button" accessibilityState={{ expanded: listed }} onPress={() => { tap(); setListed(!listed); }} style={styles.more}>
              <T size="small" soft style={styles.fill} numberOfLines={listed ? 1 : 2}>{listed ? "All steps" : following ? `Then: ${following.say}` : "This is the last step."}</T>
              <Icon name={listed ? "chevron-up" : "list"} size={20} color={c.soft} />
            </Pressable>
            {listed && <Steps tutorial={tutorial} step={at.step} go={go} />}
          </>
        )}
      </ScrollView>

      <View style={[styles.controls, { paddingBottom: Math.max(inset.bottom, 14), backgroundColor: c.surface, borderTopColor: c.line }]}>
        {!begun ? (
          <>
            {left > 0 && <Button title="Start again" look="plain" onPress={() => begin(0)} />}
            <Button title={left > 0 ? `Carry on from step ${left + 1}` : "Start"} icon="play" onPress={() => begin(left)} style={styles.fill} />
          </>
        ) : (
          <>
            <IconButton icon="play-skip-back" label="Previous step" disabled={at.step === 0} onPress={() => { go(at.step - 1); play(true); }} />
            <IconButton icon={at.playing ? "pause" : "play"} label={at.playing ? "Pause" : "Play"} disabled={scene !== "drawn"} onPress={() => play(!at.playing)} />
            <Button title={at.step < last ? "Next step" : "Finish"} icon={at.step < last ? "arrow-forward" : "checkmark"} onPress={next} style={styles.fill} hint={finished ? "Goes back to the library" : undefined} />
          </>
        )}
      </View>
    </View>
  );
}

function Before({ tutorial }: { tutorial: Tutorial }) {
  const c = useTheme();
  return (
    <>
      <View style={styles.step}><T size="display" accessibilityRole="header">{tutorial.title}</T><T soft>{tutorial.intro}</T></View>
      {tutorial.source === "model" && <Notice icon="information-circle" title="Written by a language model"><T size="small" color={c.warnText}>{care(tutorial)}</T></Notice>}
      {tutorial.safety.length > 0 && (
        <Notice title="Before you start">{tutorial.safety.map((s) => <T key={s} size="small" color={c.warnText} style={styles.safe}>{s}</T>)}</Notice>
      )}
      <View style={styles.step}>
        <T size="head">You'll need</T>
        <View style={styles.things}>{things(tutorial).map((n) => <View key={n} style={[styles.thing, { backgroundColor: c.sunk }]}><T size="small">{n}</T></View>)}</View>
      </View>
      <View style={styles.step}><T size="head">{tutorial.steps.length} steps</T><Steps tutorial={tutorial} /></View>
      {tutorial.slug && <Remove slug={tutorial.slug} />}
    </>
  );
}

/** What to be careful about in a tutorial that nobody has checked. */
function care(t: Tutorial) {
  const words = t.steps.flatMap((s, i) => (s.words ? [i + 1] : [])), last = words.at(-1);
  const drawn = t.plain ? " It couldn't be drawn well enough to help, so it is in words only."
    : words.length === 1 ? ` Step ${last} couldn't be drawn and is in words only.`
    : words.length ? ` Steps ${words.slice(0, -1).join(", ")} and ${last} couldn't be drawn and are in words only.` : "";
  return `Check each step against your own situation.${drawn}`;
}

function Remove({ slug }: { slug: string }) {
  const [sure, setSure] = useState(false);
  const go = () => { leave(); setTimeout(() => useWritten.getState().remove(slug), 400); };       // once this screen is out of sight
  return <Button title={sure ? "Tap again to remove it" : "Remove this tutorial"} icon="trash-outline" look="plain" onPress={sure ? go : () => setSure(true)} />;
}

function Steps({ tutorial, step, go }: { tutorial: Tutorial; step?: number; go?: (i: number) => void }) {
  const c = useTheme();
  return (
    <View>
      {tutorial.steps.map((s, i) => (
        <Pressable key={s.id} disabled={!go} accessibilityRole={go ? "button" : "text"} accessibilityState={{ selected: i === step }} onPress={() => { tap(); go?.(i); }} style={[styles.line, i === step && { backgroundColor: c.tint }]}>
          <T size="label" color={i === step ? c.accent : c.soft} style={styles.number}>{i + 1}</T><T style={styles.fill}>{s.say}</T>
        </Pressable>
      ))}
    </View>
  );
}

function Progress({ tutorial, step, p, go }: { tutorial: Tutorial; step: number; p: number; go: (i: number) => void }) {
  const c = useTheme();
  return (
    <View style={styles.progress} accessibilityRole="progressbar" accessibilityLabel="Steps" accessibilityValue={{ min: 1, max: tutorial.steps.length, now: step + 1 }}>
      {tutorial.steps.map((s, i) => (
        <Pressable key={s.id} accessible={false} onPress={() => { tap(); go(i); }} hitSlop={{ top: 14, bottom: 14 }} style={[styles.part, { backgroundColor: i < step ? c.accent : c.line }]}>
          {i === step && <View style={[styles.part, { backgroundColor: c.accent, width: `${Math.max(6, 100 * p)}%`, flex: undefined }]} />}
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  lost: { flex: 1, padding: 24, gap: 20 },
  bar: { flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 12, paddingVertical: 7 },
  name: { flex: 1, marginLeft: 4 },
  stage: { alignSelf: "center", backgroundColor: "#cfc9bd", overflow: "hidden" },
  loading: { position: "absolute", left: 12, bottom: 12, backgroundColor: "#0f121acc", borderRadius: 10, paddingHorizontal: 12, paddingVertical: 7 },
  body: { padding: 18, gap: 20, paddingBottom: 28 },
  step: { gap: 7 },
  safe: { marginTop: 2 },
  things: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 3 },
  thing: { borderRadius: 9, paddingHorizontal: 11, paddingVertical: 6 },
  timer: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", borderRadius: 16, paddingLeft: 18, padding: 10 },
  clock: { fontVariant: ["tabular-nums"] },
  more: { flexDirection: "row", alignItems: "center", gap: 10, minHeight: 44 },
  line: { flexDirection: "row", gap: 12, paddingVertical: 9, paddingHorizontal: 8, marginHorizontal: -8, borderRadius: 10 },
  number: { width: 22, textAlign: "right", lineHeight: 23, fontVariant: ["tabular-nums"] },
  progress: { flexDirection: "row", gap: 4 },
  part: { flex: 1, height: 5, borderRadius: 3, overflow: "hidden" },
  controls: { flexDirection: "row", alignItems: "center", gap: 10, paddingHorizontal: 16, paddingTop: 12, borderTopWidth: StyleSheet.hairlineWidth },
});
