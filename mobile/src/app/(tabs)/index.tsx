import { router } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { FlatList, Keyboard, Platform, Pressable, ScrollView, StyleSheet, TextInput, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { ask, find, GROUPS, inGroup, slugOf, suggest, type Answer, type Group, type Tutorial } from "@/lib/library";
import { useStore } from "@/lib/store";
import { FONT, useTheme } from "@/lib/theme";
import { Icon, IconButton, Notice, T, tap } from "@/ui/kit";
import { TutorialCard } from "@/ui/TutorialCard";

export default function Library() {
  const c = useTheme(), top = useSafeAreaInsets().top, { width } = useWindowDimensions(), columns = Math.max(2, Math.floor(width / 230));
  const [typed, setTyped] = useState(""), [group, setGroup] = useState<Group>("all"), [answer, setAnswer] = useState<Answer | null>(null);
  const last = useStore((s) => s.last), step = useStore((s) => (s.last ? s.progress[s.last] : undefined)), going = last ? find(last) : undefined;
  const suggested = useMemo(() => suggest(typed), [typed]);
  const list = useMemo(() => inGroup(group), [group]);

  const open = useCallback((t: Tutorial) => { Keyboard.dismiss(); setTyped(""); setAnswer(null); router.push(`/tutorial/${slugOf(t.title)}`); }, []);
  const submit = () => {
    if (!typed.trim()) return;
    const a = ask(typed);
    if (a.kind === "found") open(a.tutorial); else { Keyboard.dismiss(); setAnswer(a); }
  };
  const type = (s: string) => { setTyped(s); setAnswer(null); };

  const header = (
    <View style={[styles.header, { paddingTop: top + 18 }]}>
      <T size="display" accessibilityRole="header">What needs doing?</T>
      <View style={[styles.search, { backgroundColor: c.surface, borderColor: c.line }]}>
        <Icon name="search" size={20} color={c.soft} />
        <TextInput
          value={typed} onChangeText={type} onSubmitEditing={submit} returnKeyType="search" autoCorrect={false} accessibilityLabel="What needs doing?"
          placeholder="My tap is dripping" placeholderTextColor={c.soft} selectionColor={c.accent} style={[styles.input, styles.plain, { color: c.text }]} maxFontSizeMultiplier={1.4}
        />
        {!!typed && <IconButton icon="close" label="Clear" onPress={() => type("")} />}
      </View>
      {!answer && suggested.length > 0 && (
        <View style={[styles.suggested, { backgroundColor: c.surface }]}>
          {suggested.map((t) => (
            <Pressable key={t.title} accessibilityRole="button" onPress={() => { tap(); open(t); }} style={({ pressed }) => [styles.row, pressed && { backgroundColor: c.sunk }]}>
              <T size="label" style={styles.fill}>{t.title}</T><Icon name="chevron-forward" size={18} color={c.soft} />
            </Pressable>
          ))}
        </View>
      )}
      {answer && answer.kind !== "found" && (
        <Notice icon={answer.kind === "refused" ? "warning" : "help-circle"} title={answer.kind === "refused" ? "Leave this one to a professional" : "Not in the library"}>
          <T size="small" color={c.warnText}>{answer.text}</T>
        </Notice>
      )}
      {going && step !== undefined && !typed && <TutorialCard tutorial={going} at={step} />}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.groups} contentContainerStyle={styles.chips} keyboardShouldPersistTaps="handled">
        {GROUPS.map((g) => (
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
      key={columns} data={list} numColumns={columns} keyExtractor={(t) => t.title} ListHeaderComponent={header} keyboardShouldPersistTaps="handled"
      renderItem={({ item }) => <View style={{ width: (width - 32 - 12 * (columns - 1)) / columns }}><TutorialCard tutorial={item} /></View>}
      columnWrapperStyle={styles.columns} contentContainerStyle={styles.list} showsVerticalScrollIndicator={false} initialNumToRender={8}
    />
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
  groups: { marginHorizontal: -16, flexGrow: 0 },
  chips: { paddingHorizontal: 16, gap: 8 },
  chip: { minHeight: 42, borderRadius: 21, paddingHorizontal: 16, justifyContent: "center" },
});
