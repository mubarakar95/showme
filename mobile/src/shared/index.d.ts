// Types of the files scripts/sync.mjs copies here.
declare module "@/shared/answer" {
  import type { Library, Tutorial } from "@/lib/library";
  export function answer(message: string, lib: Library, strict?: boolean): { reply: string; tutorial: Tutorial | null; suggestions: string[]; refused?: boolean };
}
declare module "@/shared/handwriting" {
  export const EXAMPLES: string[][];
  export function handwrite(text: string, x: number, y: number, size: number, random?: () => number): [number, number][][];
}
declare module "@/shared/homography" {
  export function homography(src: [number, number][], dst: [number, number][]): number[];
}
declare module "@/shared/pictures" { export const pictures: Record<string, number>; }
declare module "@/shared/papers" { export type Paper = { bg: string; sleeve: string; arrow: string; shadow: string }; export const paper: (title: string) => Paper; }
declare module "*.html" { const asset: number; export default asset; }
