import { router } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { ActivityIndicator, FlatList, Keyboard, Platform, Pressable, ScrollView, StyleSheet, TextInput, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { addressOf, ask, find, GROUPS, inGroup, suggest, type Group, type Tutorial } from "@/lib/library";
import { useStore } from "@/lib/store";
import { FONT, useTheme } from "@/lib/theme";
import { called, progress, useWriter, type Job } from "@/lib/writer";
import { before, useWritten } from "@/lib/written";
import { Icon, IconButton, Notice, T, tap } from "@/ui/kit";
import { TutorialCard } from "@/ui/TutorialCard";

export default function Library() {
  const c = useTheme(), top = useSafeAreaInsets().top, { width } = useWindowDimensions(), columns = Math.max(2, Math.floor(width / 230));
  const [typed, setTyped] = useState(""), [picked, setGroup] = useState<Group | "mine">("all"), [no, setNo] = useState<{ title: string; text: string } | null>(null);
  const mine = useWritten((s) => s.items), { job, write, stop } = useWriter(), group = picked === "mine" && !mine.length ? "all" : picked;
  const last = useStore((s) => s.last), step = useStore((s) => (s.last ? s.progress[s.last] : undefined)), going = last ? (mine.find((t) => t.slug === last) ?? find(last)) : undefined;
  const suggested = useMemo(() => suggest(typed), [typed]), novel = useMemo(() => typed.trim().length > 2 && ask(typed).kind === "unknown", [typed]);
  const list = useMemo<Tutorial[]>(() => (group === "mine" ? mine : group === "all" ? [...mine, ...inGroup("all")] : inGroup(group)), [group, mine]);

  const type = (s: string) => { setTyped(s); setNo(null); };
  const open = useCallback((t: Tutorial) => { Keyboard.dismiss(); setTyped(""); setNo(null); router.push(`/tutorial/${addressOf(t)}`); }, []);
  const submit = () => {
    const question = typed.trim();
    if (!question) return;
    const a = ask(question), again = a.kind === "unknown" ? before(question) : undefined;
    if (a.kind === "found") { open(a.tutorial); return; }
    if (again) { open(again); return; }
    Keyboard.dismiss();
    if (a.kind === "refused") setNo({ title: "Leave this one to a professional", text: a.text });
    else if (job?.state === "writing") setNo({ title: "One at a time", text: `I'm still writing “${job.question}”. Ask this again when it's done.` });
    else { setTyped(""); write(question); router.push("/ask"); }
  };

  const header = (
    <View style={[styles.header, { paddingTop: top + 18 }]}>
      <T size="display" accessibilityRole="header">What needs doing?</T>
      <View style={[styles.search, { backgroundColor: c.surface, borderColor: c.line }]}>
        <Icon name="search" size={20} color={c.soft} />
        <TextInput
          value={typed} onChangeText={type} onSubmitEditing={submit} returnKeyType="search" autoCorrect={false} maxLength={300} accessibilityLabel="What needs doing?"
          placeholder="My tap is dripping" placeholderTextColor={c.soft} selectionColor={c.accent} style={[styles.input, styles.plain, { color: c.text }]} maxFontSizeMultiplier={1.4}
        />
        {!!typed && <IconButton icon="close" label="Clear" onPress={() => type("")} />}
      </View>
      {!typed && <T size="small" soft style={styles.under}>Pick one below, or ask for anything else and it gets written for you.</T>}
      {!no && (suggested.length > 0 || novel) && (
        <View style={[styles.suggested, { backgroundColor: c.surface }]}>
          {suggested.map((t) => (
            <Pressable key={t.title} accessibilityRole="button" onPress={() => { tap(); open(t); }} style={({ pressed }) => [styles.row, pressed && { backgroundColor: c.sunk }]}>
              <T size="label" style={styles.fill}>{t.title}</T><Icon name="chevron-forward" size={18} color={c.soft} />
            </Pressable>
          ))}
          {novel && (
            <Pressable accessibilityRole="button" accessibilityLabel={`Write it for me: ${typed.trim()}`} onPress={() => { tap(); submit(); }} style={({ pressed }) => [styles.row, styles.novel, pressed && { backgroundColor: c.sunk }]}>
              <Icon name="create-outline" size={21} color={c.accent} />
              <View style={styles.fill}>
                <T size="label" color={c.accent}>Write it for me</T>
                <T size="small" soft>A language model writes the steps in about half a minute. Your question is sent to it.</T>
              </View>
            </Pressable>
          )}
        </View>
      )}
      {no && <Notice title={no.title}><T size="small" color={c.warnText}>{no.text}</T></Notice>}
      {job && !typed && <Writing job={job} onPress={() => { if (job.state === "done") { stop(); router.push(`/tutorial/${job.slug}`); } else router.push("/ask"); }} />}
      {going && step !== undefined && !typed && <TutorialCard tutorial={going} at={step} />}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.groups} contentContainerStyle={styles.chips} keyboardShouldPersistTaps="handled">
        {[GROUPS[0], ...(mine.length ? [{ key: "mine", label: "Written for you" } as const] : []), ...GROUPS.slice(1)].map((g) => (
          <Pressable key={g.key} accessibilityRole="button" accessibilityState={{ selected: g.key === group }} onPress={() => { tap(); setGroup(g.key); }}
            style={[styles.chip, { backgroundColor: g.key === group ? c.text : c.sunk }]}>
            <T size="label" color={g.key === group ? c.bg : c.text}>{g.label}</T>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );

  return (
    <FlatList
      key={columns} data={list} numColumns={columns} keyExtractor={addressOf} ListHeaderComponent={header} keyboardShouldPersistTaps="handled"
      renderItem={({ item }) => <View style={{ width: (width - 32 - 12 * (columns - 1)) / columns }}><TutorialCard tutorial={item} /></View>}
      columnWrapperStyle={styles.columns} contentContainerStyle={styles.list} showsVerticalScrollIndicator={false} initialNumToRender={8}
    />
  );
}

/** The tutorial that is being written while you look around. */
function Writing({ job, onPress }: { job: Job; onPress: () => void }) {
  const c = useTheme(), done = job.state === "done";
  return (
    <Pressable accessibilityRole="button" accessibilityLiveRegion="polite" onPress={() => { tap(); onPress(); }} style={({ pressed }) => [styles.writing, { backgroundColor: c.surface, opacity: pressed ? 0.8 : 1 }]}>
      {job.state === "writing" ? <ActivityIndicator color={c.accent} /> : <Icon name={done ? "checkmark-circle" : "alert-circle"} color={done ? c.ok : c.warnLine} />}
      <View style={styles.fill}>
        <T size="label" numberOfLines={2}>{called(job)}</T>
        <T size="small" soft>{job.state === "writing" ? progress(job) : done ? "Ready to watch" : "That didn't work"}</T>
      </View>
      <Icon name="chevron-forward" size={18} color={c.soft} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  list: { paddingHorizontal: 16, paddingBottom: 28 },
  columns: { gap: 12, marginBottom: 12 },
  header: { gap: 14, paddingBottom: 14 },
  search: { minHeight: 56, borderRadius: 16, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: 10, paddingLeft: 16, paddingRight: 5 },
  input: { flex: 1, minWidth: 0, fontFamily: FONT.medium, fontSize: 17, paddingVertical: 12 },
  plain: Platform.select({ web: { outlineStyle: "none" } as object, default: {} }),
  suggested: { borderRadius: 16, overflow: "hidden" },
  row: { minHeight: 50, paddingHorizontal: 16, flexDirection: "row", alignItems: "center", gap: 8 },
  novel: { paddingVertical: 11, gap: 12 },
  under: { marginTop: -4, marginLeft: 2 },
  writing: { minHeight: 64, borderRadius: 16, paddingHorizontal: 16, paddingVertical: 11, flexDirection: "row", alignItems: "center", gap: 13 },
  groups: { marginHorizontal: -16, flexGrow: 0 },
  chips: { paddingHorizontal: 16, gap: 8 },
  chip: { minHeight: 42, borderRadius: 21, paddingHorizontal: 16, justifyContent: "center" },
});
