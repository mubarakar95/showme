import { Asset } from "expo-asset";
import { File } from "expo-file-system";
import { useEffect, useState } from "react";
import { Platform } from "react-native";

const PAGES = {
  stage: require("../../assets/pages/stage.html") as number,
  engine: require("../../assets/pages/engine.html") as number,
  writer: require("../../assets/pages/writer.html") as number,
};
export type PageName = keyof typeof PAGES;
export type PageHandle = { post: (message: object) => void };
export type PageProps = { page: PageName; onMessage: (message: any) => void; onError?: (why: string) => void };

const texts: Partial<Record<PageName, Promise<string>>> = {};

async function load(page: PageName) {
  const asset = Asset.fromModule(PAGES[page]);
  if (Platform.OS === "web") return (await fetch(asset.uri)).text();
  await asset.downloadAsync();
  return new File(asset.localUri ?? asset.uri).text();
}

/** The text of an embedded page (scripts/sync.mjs makes them), read once. */
export function usePage(page: PageName, onError?: (why: string) => void) {
  const [html, setHtml] = useState<string>();
  useEffect(() => {
    let here = true;
    (texts[page] ??= load(page)).then((t) => here && setHtml(t), (e) => { delete texts[page]; if (here) onError?.(String(e?.message ?? e)); });
    return () => { here = false; };
  }, [page]);
  return html;
}
