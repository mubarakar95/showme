import { router } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { FlatList, Keyboard, Platform, Pressable, ScrollView, StyleSheet, TextInput, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { addressOf, ask, find, GROUPS, inGroup, suggest, type Group, type Tutorial } from "@/lib/library";
import { useStore } from "@/lib/store";
import { Colours, FONT, useSheet, useTheme } from "@/lib/theme";
import { called, progress, useWriter, type Job } from "@/lib/writer";
import { before, useWritten } from "@/lib/written";
import { Brand, Hand } from "@/ui/Hand";
import { Button, Headline, Icon, IconButton, Notice, T, tap } from "@/ui/kit";
import { useBarRoom } from "@/ui/TabBar";
import { TutorialCard } from "@/ui/TutorialCard";

export default function Library() {
  const c = useTheme(), top = useSafeAreaInsets().top, room = useBarRoom(), { width } = useWindowDimensions(), columns = Math.max(2, Math.floor(width / 210));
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
    <View style={[styles.header, { paddingTop: top + 14 }]}>
      <Brand />
      <Headline>What needs doing?</Headline>
      <View style={[styles.search, { backgroundColor: c.surface }]}>
        <TextInput
          value={typed} onChangeText={type} onSubmitEditing={submit} returnKeyType="go" autoCorrect={false} maxLength={300} accessibilityLabel="What needs doing?"
          placeholder="My tap is dripping" placeholderTextColor={c.soft} selectionColor={c.accent} style={[styles.input, styles.plain, { color: c.text }]} maxFontSizeMultiplier={1.4}
        />
        {!!typed && <IconButton icon="close" label="Clear" onPress={() => type("")} />}
        <Button title="Show me" onPress={submit} style={styles.go} />
      </View>
      {!typed && <T soft style={styles.under}>Pick one below, or ask for anything else and it gets written for you.</T>}
      {!no && (suggested.length > 0 || novel) && (
        <View style={[styles.suggested, { backgroundColor: c.surface }]}>
          {suggested.map((t) => (
            <Pressable key={t.title} accessibilityRole="button" onPress={() => { tap(); open(t); }} style={({ pressed }) => [styles.row, pressed && { backgroundColor: c.sunk }]}>
              <T size="label" style={styles.fill}>{t.title}</T><Icon name="chevron-forward" size={18} />
            </Pressable>
          ))}
          {novel && (
            <Pressable accessibilityRole="button" accessibilityLabel={`Write it for me: ${typed.trim()}`} onPress={() => { tap(); submit(); }} style={({ pressed }) => [styles.row, styles.novel, pressed && { backgroundColor: c.sunk }]}>
              <Hand size={30} />
              <View style={styles.fill}>
                <T size="label">Write it for me</T>
                <T size="small" soft>A language model writes the steps in about a minute. Your question is sent to it.</T>
              </View>
            </Pressable>
          )}
        </View>
      )}
      {no && <Notice title={no.title}><T size="small">{no.text}</T></Notice>}
      {job && !typed && <Writing job={job} onPress={() => { if (job.state === "done") { stop(); router.push(`/tutorial/${job.slug}`); } else router.push("/ask"); }} />}
      {going && step !== undefined && !typed && <TutorialCard tutorial={going} at={step} />}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.groups} contentContainerStyle={styles.chips} keyboardShouldPersistTaps="handled">
        {[GROUPS[0], ...(mine.length ? [{ key: "mine", label: "Written for you" } as const] : []), ...GROUPS.slice(1)].map((g) => (
          <Pressable key={g.key} accessibilityRole="button" accessibilityState={{ selected: g.key === group }} onPress={() => { tap(); setGroup(g.key); }}
            style={[styles.chip, { backgroundColor: g.key === group ? c.accent : "transparent", borderColor: g.key === group ? c.accent : c.line }]}>
            <T size="label" color={g.key === group ? c.onAccent : c.text}>{g.label}</T>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );

  return (
    <FlatList
      key={columns} data={list} numColumns={columns} keyExtractor={addressOf} ListHeaderComponent={header} keyboardShouldPersistTaps="handled"
      renderItem={({ item }) => <View style={{ width: width / columns }}><TutorialCard tutorial={item} /></View>}
      contentContainerStyle={{ paddingBottom: room }} showsVerticalScrollIndicator={false} initialNumToRender={8}
    />
  );
}

/** The tutorial that is being written while you look around. */
function Writing({ job, onPress }: { job: Job; onPress: () => void }) {
  const { on, paper } = useSheet(called(job)), done = job.state === "done";
  return (
    <Colours of={on}>
      <Pressable accessibilityRole="button" accessibilityLiveRegion="polite" onPress={() => { tap(); onPress(); }} style={({ pressed }) => [styles.writing, { backgroundColor: paper, opacity: pressed ? 0.85 : 1 }]}>
        {job.state === "writing" ? <Hand size={40} counting /> : <Icon name={done ? "checkmark-circle" : "alert-circle"} size={30} color={done ? on.ok : on.error} />}
        <View style={styles.fill}>
          <T size="label" numberOfLines={2}>{called(job)}</T>
          <T size="small">{job.state === "writing" ? progress(job) : done ? "Ready to watch" : "That didn't work"}</T>
        </View>
        <Icon name="chevron-forward" size={20} />
      </Pressable>
    </Colours>
  );
}

const SIDE = 18;
const styles = StyleSheet.create({
  fill: { flex: 1 },
  header: { gap: 16, paddingBottom: 20, paddingHorizontal: SIDE },
  search: { minHeight: 64, borderRadius: 32, flexDirection: "row", alignItems: "center", gap: 4, paddingLeft: 22, paddingRight: 6, boxShadow: "0px 10px 28px rgba(19, 48, 44, 0.13)" },
  input: { flex: 1, minWidth: 0, fontFamily: FONT.text, fontSize: 18, paddingVertical: 14 },
  plain: Platform.select({ web: { outlineStyle: "none" } as object, default: {} }),
  go: { minHeight: 52, paddingHorizontal: 18, paddingVertical: 8 },
  suggested: { borderRadius: 26, overflow: "hidden" },
  row: { minHeight: 54, paddingHorizontal: 20, flexDirection: "row", alignItems: "center", gap: 8 },
  novel: { paddingVertical: 13, gap: 13 },
  under: { marginLeft: 2, maxWidth: 420 },
  writing: { minHeight: 76, borderRadius: 26, paddingHorizontal: 18, paddingVertical: 14, flexDirection: "row", alignItems: "center", gap: 14 },
  groups: { marginHorizontal: -SIDE, flexGrow: 0 },
  chips: { paddingHorizontal: SIDE, gap: 8 },
  chip: { minHeight: 46, borderRadius: 23, borderWidth: 2, paddingHorizontal: 18, justifyContent: "center" },
});
