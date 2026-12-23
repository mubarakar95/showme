import AsyncStorage from "@react-native-async-storage/async-storage";
import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

export type Hint = 0 | 1 | 2;

type State = {
  progress: Record<string, number>;       // tutorial -> the step you are on; gone once it is finished
  last: string | null;
  voice: boolean;
  auto: boolean;                          // move on by itself, or repeat the step until you say next
  hint: Hint;
  reach: (slug: string, step: number) => void;
  finish: (slug: string) => void;
  set: (s: Partial<Pick<State, "voice" | "auto" | "hint">>) => void;
};

export const useStore = create<State>()(
  persist(
    (set) => ({
      progress: {}, last: null, voice: false, auto: false, hint: 1,
      reach: (slug, step) => set((s) => ({ last: slug, progress: { ...s.progress, [slug]: step } })),
      finish: (slug) => set((s) => {
        const { [slug]: _, ...rest } = s.progress;
        return { progress: rest, last: s.last === slug ? null : s.last };
      }),
      set: (s) => set(s),
    }),
    { name: "showme", version: 1, storage: createJSONStorage(() => AsyncStorage) },
  ),
);
