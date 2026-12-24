import { useKeepAwake } from "expo-keep-awake";
import { router, useIsFocused } from "expo-router";
import { useEffect } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { nearest } from "@/lib/library";
import { useTheme } from "@/lib/theme";
import { called, progress, useWriter } from "@/lib/writer";
import { Button, buzz, Notice, T } from "@/ui/kit";
import { back, Top } from "@/ui/Top";
import { TutorialCard } from "@/ui/TutorialCard";

/** A tutorial being written: the steps to read as soon as they are there, then the tutorial itself takes this screen's place. */
export default function Ask() {
  useKeepAwake(undefined, { suppressDeactivateWarnings: true });
  const c = useTheme(), inset = useSafeAreaInsets(), { job, write, stop } = useWriter(), here = useIsFocused(), slug = job?.state === "done" ? job.slug : undefined;
  const near = job?.state === "over" ? nearest(job.question) : undefined;
  useEffect(() => {
    if (!slug || !here) return;
    buzz("Success"); router.replace(`/tutorial/${slug}`); stop();
  }, [slug, here, stop]);

  return (
    <View style={[styles.fill, { backgroundColor: c.bg, paddingTop: inset.top }]}>
      <Top title="" to="/" />
      <ScrollView style={styles.fill} contentContainerStyle={styles.body}>
        {!job ? <><T size="title">Nothing is being written</T><Button title="Open the library" onPress={() => back("/")} /></> : (
          <>
            <T size="display" accessibilityRole="header">{called(job)}</T>
            {(job.state === "writing" || job.state === "done") && (
              <>
                <View style={styles.now} accessibilityLiveRegion="polite"><ActivityIndicator color={c.accent} /><T size="label" color={c.accent} style={styles.fill}>{progress(job)}</T></View>
                {job.steps ? (
                  <View style={styles.steps}>
                    {job.steps.map((s, i) => <View key={i} style={styles.line}><T size="label" color={c.soft} style={styles.number}>{i + 1}</T><T style={styles.fill}>{s}</T></View>)}
                  </View>
                ) : <T soft>This one isn't in the library, so a language model writes it. It takes about half a minute, and you can look at something else meanwhile.</T>}
              </>
            )}
            {job.state === "refused" && <Notice title="Leave this one to a professional"><T size="small" color={c.warnText}>{job.text}</T></Notice>}
            {job.state === "over" && <Notice icon="alert-circle" title="That didn't work"><T size="small" color={c.warnText}>{job.text}</T></Notice>}
            {near && <View style={styles.near}><T size="head">The closest one in the library</T><TutorialCard tutorial={near} wide /></View>}
          </>
        )}
      </ScrollView>
      {job && job.state !== "done" && (
        <View style={[styles.controls, { paddingBottom: Math.max(inset.bottom, 14), backgroundColor: c.surface, borderTopColor: c.line }]}>
          {job.state === "over" && <Button title="Try again" icon="refresh" onPress={() => write(job.question)} style={styles.fill} />}
          <Button title={job.state === "writing" ? "Stop" : "Back to the library"} look="plain" onPress={() => { stop(); back("/"); }} style={styles.fill} />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  body: { padding: 18, gap: 18, paddingBottom: 28 },
  now: { flexDirection: "row", alignItems: "center", gap: 11 },
  steps: { gap: 4 },
  line: { flexDirection: "row", gap: 12, paddingVertical: 8 },
  number: { width: 22, textAlign: "right", lineHeight: 23, fontVariant: ["tabular-nums"] },
  near: { gap: 10 },
  controls: { flexDirection: "row", gap: 10, paddingHorizontal: 16, paddingTop: 12, borderTopWidth: StyleSheet.hairlineWidth },
});
