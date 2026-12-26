import { act, renderHook } from "@testing-library/react-native";
import type { PropsWithChildren } from "react";

import { EngineProvider, useChecker } from "@/lib/engine";

const mockPosted: any[] = [];
let mockSay: (m: object) => void = () => {};
jest.mock("@/ui/EmbeddedPage", () => {
  const { forwardRef, useImperativeHandle } = require("react");
  return { EmbeddedPage: forwardRef(({ onMessage }: any, ref: any) => { mockSay = onMessage; useImperativeHandle(ref, () => ({ post: (m: object) => mockPosted.push(m) })); return null; }) };
});

const wrapper = ({ children }: PropsWithChildren) => <EngineProvider>{children}</EngineProvider>;
const say = (m: object) => act(async () => mockSay(m)), pads = () => mockPosted.filter((m) => m.type === "pad").map((m) => m.n);
const overlay = (state: string) => ({ state, say: state, items: [], lines: [] });
beforeEach(() => { mockPosted.length = 0; });

test("a page written while the checker loads is read once it is ready, and only the newest one", async () => {
  const { result } = await renderHook(useChecker, { wrapper });
  expect(result.current.status.kind).toBe("starting");
  await act(async () => { result.current.check({ type: "pad", n: 1 }); result.current.check({ type: "pad", n: 2 }); });
  expect(pads()).toEqual([]);
  await say({ type: "ready" });
  expect(pads()).toEqual([2]);
  expect(result.current.busy).toBe(true);
});

test("one page at a time: what was written meanwhile goes next, skipping what is out of date", async () => {
  const { result } = await renderHook(useChecker, { wrapper });
  await say({ type: "ready" });
  await act(async () => [1, 2, 3].forEach((n) => result.current.check({ type: "pad", n })));
  expect(pads()).toEqual([1]);
  await say({ type: "reply", overlay: overlay("next") });
  expect(pads()).toEqual([1, 3]);
  expect(result.current.busy).toBe(true);
  await say({ type: "reply", overlay: overlay("solved") });
  expect(result.current).toMatchObject({ busy: false, overlay: { state: "solved" } });
});

test("a page the checker has just seen elsewhere gets its answer by asking again", async () => {
  const { result } = await renderHook(useChecker, { wrapper });
  await say({ type: "ready" });
  await act(async () => result.current.check({ type: "photo" }));
  mockPosted.length = 0;
  await say({ type: "reply", size: [20, 10], page: { corners: [[0, 0], [1, 0], [1, 1], [0, 1]] } });
  expect(mockPosted).toEqual([{ type: "hint", level: 1 }]);
  await say({ type: "reply", hint: 1, overlay: overlay("error") });
  expect(result.current).toMatchObject({ busy: false, overlay: { state: "error" }, size: [20, 10] });
});

test("an error is shown and the next page still goes through", async () => {
  const { result } = await renderHook(useChecker, { wrapper });
  await say({ type: "ready" });
  await act(async () => result.current.check({ type: "pad", n: 1 }));
  await say({ type: "reply", error: "out of ink" });
  expect(result.current).toMatchObject({ busy: false, error: "out of ink" });
  await act(async () => result.current.check({ type: "pad", n: 2 }));
  expect(pads()).toEqual([1, 2]);
});

test("a checker that can't start can be tried again", async () => {
  const { result } = await renderHook(useChecker, { wrapper });
  await act(async () => result.current.check({ type: "pad", n: 7 }));
  await say({ type: "failed", why: "offline" });
  expect(result.current.status).toEqual({ kind: "failed", text: "offline" });
  await act(async () => result.current.retry());
  await say({ type: "ready" });
  expect(pads()).toEqual([7]);
});

test("a line that may be misread is asked about, and the answer goes back to the checker", async () => {
  const { result } = await renderHook(useChecker, { wrapper });
  await say({ type: "ready" });
  await act(async () => result.current.check({ type: "pad", n: 1 }));
  await say({ type: "reply", overlay: { ...overlay("unsure"), ask: { line: 1, options: ["2x=9", "2x=8"] } } });
  await act(async () => result.current.answer(1, "2x=8"));
  expect(mockPosted.at(-1)).toEqual({ type: "answer", line: 1, text: "2x=8" });
  await say({ type: "reply", hint: 1, overlay: overlay("solved") });
  expect(result.current).toMatchObject({ busy: false, overlay: { state: "solved" } });
});
