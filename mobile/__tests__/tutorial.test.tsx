import { act, fireEvent, render, screen } from "@testing-library/react-native";

import TutorialScreen from "@/app/tutorial/[slug]";
import { find } from "@/lib/library";
import { useStore } from "@/lib/store";

const mockPosted: any[] = [], mockBack = jest.fn();
let mockSay: (m: object) => void = () => {};
jest.mock("@/ui/EmbeddedPage", () => {
  const { forwardRef, useImperativeHandle } = require("react");
  return { EmbeddedPage: forwardRef(({ onMessage }: any, ref: any) => { mockSay = onMessage; useImperativeHandle(ref, () => ({ post: (m: object) => mockPosted.push(m) })); return null; }) };
});
jest.mock("expo-router", () => ({ router: { canGoBack: () => true, back: () => mockBack(), replace: jest.fn() }, useLocalSearchParams: () => ({ slug: "boil-an-egg" }) }));

const egg = find("boil-an-egg")!, n = egg.steps.length, say = (m: object) => act(async () => mockSay(m)), press = (name: string | RegExp) => fireEvent.press(screen.getByRole("button", { name }));
beforeEach(() => { mockPosted.length = 0; mockBack.mockClear(); useStore.setState({ progress: {}, last: null, voice: false, auto: false }); });

test("safety and what you need come first; starting shows step 1 and remembers it", async () => {
  await render(<TutorialScreen />);
  expect(screen.getByText("You'll need")).toBeTruthy();
  await press("Start");
  expect(screen.getByText(`Step 1 of ${n}`)).toBeTruthy();
  expect(screen.getByText(egg.steps[0]!.say)).toBeTruthy();
  expect(useStore.getState()).toMatchObject({ last: "boil-an-egg", progress: { "boil-an-egg": 0 } });
});

test("the words don't wait for the picture, which catches up when it is there", async () => {
  await render(<TutorialScreen />);
  await press("Start"); await press("Next step"); await press("Next step");
  expect(screen.getByText(`Step 3 of ${n}`)).toBeTruthy();
  mockPosted.length = 0;
  await say({ type: "up" });
  expect(mockPosted[0]).toMatchObject({ type: "load", step: 2, auto: false });
  await say({ type: "ready", drawn: true });
  expect(mockPosted.slice(1)).toEqual([{ type: "go", step: 2 }, { type: "play" }]);
  await say({ type: "at", step: 3, p: 0.1, playing: true, done: false });          // moving on by itself
  expect(screen.getByText(`Step 4 of ${n}`)).toBeTruthy();
});

test("carries on where you stopped, and forgets it once you finish", async () => {
  useStore.setState({ last: "boil-an-egg", progress: { "boil-an-egg": n - 1 } });
  await render(<TutorialScreen />);
  await press(`Carry on from step ${n}`);
  expect(screen.getByText(`Step ${n} of ${n}`)).toBeTruthy();
  await press("Finish");
  expect(mockBack).toHaveBeenCalled();
  expect(useStore.getState()).toMatchObject({ last: null, progress: {} });
});

test("a step that waits has a timer that keeps time", async () => {
  jest.useFakeTimers();
  const i = egg.steps.findIndex((s) => s.wait_s), s = egg.steps[i]!.wait_s!;
  useStore.setState({ progress: { "boil-an-egg": i } });
  await render(<TutorialScreen />);
  await press(/Carry on/); await press("Start timer");
  await act(async () => { jest.advanceTimersByTime(61_000); });
  const left = s - 61;
  expect(screen.getByText(`${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`)).toBeTruthy();
  await act(async () => { jest.advanceTimersByTime(s * 1000); });
  expect(screen.getByRole("button", { name: "Start timer" })).toBeTruthy();
  jest.useRealTimers();
});
