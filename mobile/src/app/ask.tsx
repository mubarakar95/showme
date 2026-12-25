import { useKeepAwake } from "expo-keep-awake";
import { router, useIsFocused } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, useWindowDimensions, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { nearest } from "@/lib/library";
import { Colours, mix, NIGHT, useSheet, useTheme } from "@/lib/theme";
import { called, useWriter, type Job } from "@/lib/writer";
import { EmbeddedPage } from "@/ui/EmbeddedPage";
import { Hand } from "@/ui/Hand";
import { Button, buzz, Icon, IconButton, Notice, T } from "@/ui/kit";
import { back, BAR } from "@/ui/Top";
import { TutorialCard } from "@/ui/TutorialCard";
import type { PageHandle } from "@/ui/usePage";

/** A tutorial being written: how far it is and the steps to read as soon as they are there, then the tutorial itself takes this screen's place. */
export default function Ask() {
  useKeepAwake(undefined, { suppressDeactivateWarnings: true });
  const inset = useSafeAreaInsets(), { width, height } = useWindowDimensions(), beside = width > height * 1.15, { job, write, stop } = useWriter(), here = useIsFocused(), slug = job?.state === "done" ? job.slug : undefined;
  const near = job?.state === "over" ? nearest(job.question) : undefined, busy = job?.state === "writing" || job?.state === "done", { paper, on, words } = useSheet(job?.question ?? "");
  useEffect(() => {
    if (!slug || !here) return;
    buzz("Success"); router.replace(`/tutorial/${slug}`); stop();
  }, [slug, here, stop]);

  return (
    <Colours of={words}>
      <View style={[styles.fill, { backgroundColor: words.bg }, beside && styles.across]}>
        {job && busy ? <Bench key={job.question} job={job} paper={paper} top={inset.top + BAR} round={words.dark} beside={beside} /> : !beside && <View style={{ height: inset.top + BAR }} />}
        <View style={styles.fill}>
        <ScrollView style={styles.fill} contentContainerStyle={[styles.body, beside && { paddingTop: inset.top + BAR }]}>
          {!job ? <><T size="display">Nothing is being written</T><Button title="Open the library" onPress={() => back("/")} /></> : (
            <>
              {busy && <Hand size={58} counting />}
              <T size="display" accessibilityRole="header">{called(job)}</T>
              {busy && <Phases job={job} />}
              {job.state === "refused" && <Notice title="Leave this one to a professional"><T size="small">{job.text}</T></Notice>}
              {job.state === "over" && <Notice icon="alert-circle" title="That didn't work"><T size="small">{job.text}</T></Notice>}
              {near && <View style={styles.near}><T size="head">The closest one in the library</T><TutorialCard tutorial={near} wide /></View>}
            </>
          )}
        </ScrollView>
        {job && job.state !== "done" && (
          <View style={[styles.controls, { paddingBottom: Math.max(inset.bottom, 16) }]}>
            {job.state === "over" && <Button title="Try again" icon="refresh" onPress={() => write(job.question)} style={styles.fill} />}
            <Button title={job.state === "writing" ? "Stop" : "Back to the library"} look="plain" onPress={() => { stop(); back("/"); }} style={styles.fill} />
          </View>
        )}
        </View>
        <Colours of={busy ? on : words}><View style={[styles.bar, { top: inset.top }]}><IconButton icon="chevron-back" label="Back" onPress={() => back("/")} /></View></Colours>
      </View>
    </Colours>
  );
}

/** The things that are spoken of, turning round. Without a picture the words are enough. */
function Bench({ job, paper, top, round, beside }: { job: Job; paper: string; top: number; round: boolean; beside: boolean }) {
  const { width, height } = useWindowDimensions(), page = useRef<PageHandle>(null), [up, setUp] = useState(false), [name, setName] = useState(""), high = beside ? height : Math.min(width * 0.86 + top - BAR, height * 0.4), disc = beside ? Math.min(height * 0.8, width * 0.36) : Math.min(high - top * 0.6, width * 0.72);
  const text = useMemo(() => [job.question, job.title, ...(job.steps ?? [])].join(". "), [job.question, job.title, job.steps]);
  useEffect(() => { if (up) page.current?.post({ type: "table", title: job.question, text }); }, [up, text, job.question]);
  const onMessage = useCallback((m: { type: string; name?: string }) => { if (m.type === "up") setUp(true); else if (m.type === "on") setName(m.name ?? ""); }, []);
  return (
    <View style={[styles.bench, { height: high, backgroundColor: paper }, beside ? styles.beside : round && styles.round]} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <View style={[styles.disc, { width: disc, height: disc, borderRadius: disc / 2, bottom: beside ? (height - disc) / 2 : 6, backgroundColor: mix(paper, "#ffffff", 0.34) }]} />
      <View style={[styles.table, { top: beside ? 0 : top * 0.6 }]} pointerEvents="none"><EmbeddedPage ref={page} page="stage" onMessage={onMessage} /></View>
      {!!name && <View style={styles.tag}><T size="label" color={NIGHT.text}>{name}</T></View>}
    </View>
  );
}

/** How far it is, in three lines, with the steps under them. */
function Phases({ job }: { job: Job }) {
  const { steps, built = 0, of = 0 } = job, at = !steps ? 0 : built < of ? 1 : 2, [long, setLong] = useState(false);
  useEffect(() => { const t = setTimeout(() => setLong(true), 60_000); return () => clearTimeout(t); }, []);
  const note = long ? "Still writing. A long job, or a busy hour, can take two minutes." : "A language model does this, because it isn't in the library. It takes about a minute, and you can look at something else meanwhile.";
  return (
    <View style={styles.phases}>
      <Phase name="Writing the steps" at={at} i={0} note={steps ? `${steps.length} steps` : note} />
      <Phase name="Making the things" at={at} i={1} note={steps && of ? `${built} of ${of} done` : ""} />
      <Phase name="Setting the scene" at={at} i={2} note="" />
      {steps?.map((s, i) => <Animated.View key={i} entering={FadeInDown.delay(i * 60).duration(300)} style={styles.line}><T size="label" style={styles.number}>{i + 1}</T><T style={styles.fill}>{s}</T></Animated.View>)}
    </View>
  );
}

function Phase({ name, note, at, i }: { name: string; note: string; at: number; i: number }) {
  const c = useTheme(), done = i < at, now = i === at;
  return (
    <View style={[styles.phase, !done && !now && styles.later]} accessibilityLiveRegion={now ? "polite" : "none"}>
      <View style={styles.sign}>{done ? <Icon name="checkmark-circle" size={26} /> : now ? <ActivityIndicator color={c.text} /> : <Icon name="ellipse-outline" size={26} />}</View>
      <View style={styles.fill}><T size="head">{name}</T>{!!note && <T size="small">{note}</T>}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  body: { padding: 20, gap: 14, paddingBottom: 28 },
  bar: { position: "absolute", left: 0, height: BAR, justifyContent: "center", paddingHorizontal: 14 },
  bench: { overflow: "hidden", alignItems: "center" },
  across: { flexDirection: "row-reverse" },
  beside: { width: "46%" },
  round: { borderBottomLeftRadius: 28, borderBottomRightRadius: 28 },
  disc: { position: "absolute" },
  table: { position: "absolute", left: 0, right: 0, bottom: 0 },
  tag: { position: "absolute", bottom: 14, borderRadius: 20, paddingHorizontal: 16, paddingVertical: 9, backgroundColor: NIGHT.bg },
  phases: { gap: 10, marginTop: 6 },
  phase: { flexDirection: "row", gap: 12 },
  later: { opacity: 0.6 },
  sign: { width: 26, height: 26, alignItems: "center", justifyContent: "center" },
  line: { flexDirection: "row", gap: 8, marginLeft: 38 },
  number: { width: 22, lineHeight: 24 },
  near: { gap: 12, marginTop: 6 },
  controls: { flexDirection: "row", gap: 10, paddingHorizontal: 18, paddingTop: 10 },
});
