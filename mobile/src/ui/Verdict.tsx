import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";

import { LABEL, type useChecker } from "@/lib/engine";
import type { Hint } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import { Button, Choice, Icon, T, type IconName } from "./kit";

const HINTS: { key: Hint; label: string }[] = [{ key: 0, label: "Marks" }, { key: 1, label: "Nudge" }, { key: 2, label: "Show me" }];
const FACE: Record<string, IconName> = { error: "alert-circle", next: "arrow-forward-circle", solved: "checkmark-circle", unclear: "help-circle", unsupported: "help-circle", unsure: "help-circle" };

/** What the checker says about the page: the verdict, the hint, and every line as it was read, so a misreading shows. */
export function Verdict({ checker, idle }: { checker: ReturnType<typeof useChecker>; idle: string }) {
  const c = useTheme(), { status, retry, overlay, busy, error, hint, setHint, answer } = checker, state = overlay?.state ?? "waiting";
  const tone = state === "error" ? c.error : state === "solved" || state === "next" ? c.ok : c.soft;
  if (status.kind === "failed") return (
    <View style={styles.box}>
      <T size="head">The checker couldn't start</T><T size="small" soft>It needs the internet the first time you use it. ({status.text})</T><Button title="Try again" icon="refresh" onPress={retry} />
    </View>
  );
  const starting = status.kind !== "ready", waiting = !overlay || state === "waiting";
  return (
    <View style={styles.box}>
      <View style={styles.row} accessibilityLiveRegion="polite">
        {starting || busy ? <ActivityIndicator color={c.text} /> : <Icon name={FACE[state] ?? "pencil"} color={tone} size={24} />}
        <T size="head" color={starting || busy || waiting ? c.text : tone} style={styles.fill}>{starting ? "Getting the checker ready" : busy ? "Reading your working" : error ? "Something went wrong" : waiting ? "Waiting for your working" : LABEL[state] ?? "Ready"}</T>
      </View>
      <T style={styles.say}>{starting ? `${status.text} You can start writing.` : error ? error : waiting ? idle : overlay.say}</T>
      {!waiting && (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.strip} contentContainerStyle={styles.lines}>
          {overlay.lines.map((l, i) => (
            <View key={i} style={[styles.line, { backgroundColor: c.sunk }]} accessible accessibilityLabel={`Line ${i + 1}, read as ${l.text}: ${l.status === "error" ? "wrong" : l.status}`}>
              {l.status === "ok" && <Icon name="checkmark" size={16} color={c.ok} />}{l.status === "error" && <Icon name="close" size={16} color={c.error} />}
              <T size="small">{l.text || "?"}</T>
            </View>
          ))}
        </ScrollView>
      )}
      {!waiting && !busy && overlay.ask && (
        <View style={styles.ask}>
          {overlay.ask.options.map((o) => <Button key={o} title={overlay.ask!.options.length > 1 ? o : "Yes"} onPress={() => answer(overlay.ask!.line, o)} />)}
          <Button title={overlay.ask.options.length > 1 ? "Neither" : "No"} look="plain" onPress={() => answer(overlay.ask!.line, null)} />
        </View>
      )}
      <Choice label="How much help" options={HINTS} value={hint} onChange={setHint} />
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  box: { gap: 10 },
  row: { flexDirection: "row", alignItems: "center", gap: 9, minHeight: 26 },
  say: { minHeight: 46 },
  strip: { marginHorizontal: -18, flexGrow: 0 },
  ask: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  lines: { gap: 7, paddingHorizontal: 18 },
  line: { flexDirection: "row", alignItems: "center", gap: 5, borderRadius: 17, paddingHorizontal: 13, minHeight: 34 },
});
