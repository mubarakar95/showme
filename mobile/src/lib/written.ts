import AsyncStorage from "@react-native-async-storage/async-storage";
import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

import type { Tutorial } from "./library";
import { useStore } from "./store";

/** A tutorial a language model wrote for you. It stays on the phone and plays without the internet. */
export type Written = Tutorial & { slug: string; question: string };

const MOST = 30;                                // the oldest go first: about 20 KB each, and Android gives an entry 2 MB

type State = {
  items: Written[];                             // the newest first
  keep: (question: string, tutorial: Tutorial) => string;
  picture: (slug: string, jpeg: string) => void;
  remove: (slug: string) => void;
};

export const useWritten = create<State>()(
  persist(
    (set, get) => ({
      items: [],
      keep: (question, tutorial) => {
        let n = Date.now();
        while (get().items.some((t) => t.slug === `mine-${n.toString(36)}`)) n += 1;
        const slug = `mine-${n.toString(36)}`;
        set((s) => ({ items: [{ ...tutorial, slug, question }, ...s.items].slice(0, MOST) }));
        return slug;
      },
      picture: (slug, jpeg) => set((s) => ({ items: s.items.map((t) => (t.slug === slug ? { ...t, picture: jpeg } : t)) })),
      remove: (slug) => { useStore.getState().finish(slug); set((s) => ({ items: s.items.filter((t) => t.slug !== slug) })); },
    }),
    { name: "showme-written", version: 1, storage: createJSONStorage(() => AsyncStorage), partialize: (s) => ({ items: s.items }) },
  ),
);

const same = (q: string) => q.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();

/** What was written for this very question before, so nobody waits for it twice. */
export const before = (question: string) => useWritten.getState().items.find((t) => same(t.question) === same(question));
