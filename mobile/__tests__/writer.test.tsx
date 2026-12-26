import { act, fireEvent, render, screen } from "@testing-library/react-native";
import { Text } from "react-native";

import Library from "@/app/(tabs)/index";
import Ask from "@/app/ask";
import TutorialScreen from "@/app/tutorial/[slug]";
import type { Tutorial } from "@/lib/library";
import { useStore } from "@/lib/store";
import { useWritten } from "@/lib/written";
import { WriterProvider } from "@/lib/writer";

const mockPosted: any[] = [], mockRouter = { canGoBack: () => true, back: jest.fn(), push: jest.fn(), replace: jest.fn() };
let mockSay: (m: object) => void = () => {}, mockSlug = "";
jest.mock("@/ui/EmbeddedPage", () => {
  const { forwardRef, useImperativeHandle } = require("react");
  return { EmbeddedPage: forwardRef(({ page, onMessage }: any, ref: any) => { if (page !== "stage" || mockSlug) mockSay = onMessage; useImperativeHandle(ref, () => ({ post: (m: object) => mockPosted.push(m) })); return null; }) };
});
jest.mock("expo-router", () => ({ get router() { return mockRouter; }, useIsFocused: () => true, useLocalSearchParams: () => ({ slug: mockSlug }) }));

const step = (id: string, say: string, more = {}) => ({ id, say, uses: [], action: "remove", ...more });
const zip: Tutorial = { title: "Free a stuck zip", kind: "repair", intro: "In 3 minutes.", safety: [], source: "model", objects: [{ id: "bag", name: "bag" }], steps: [step("a", "Look at the teeth", { action: "check" }), step("b", "Pull the cloth out"), step("c", "Test it", { words: true })] };
const say = (m: object) => act(async () => mockSay(m)), press = (name: string | RegExp) => fireEvent.press(screen.getByRole("button", { name }));
const asks = () => mockPosted.filter((m) => m.type === "write"), saved = () => useWritten.getState().items;
const search = async (q: string) => { const box = screen.getByLabelText("What needs doing?"); await fireEvent.changeText(box, q); await fireEvent(box, "submitEditing"); };
const app = () => render(<WriterProvider><Library /><Text>--</Text><Ask /></WriterProvider>);
beforeEach(() => { mockPosted.length = 0; jest.clearAllMocks(); useWritten.setState({ items: [] }); useStore.setState({ progress: {}, last: null, voice: false, auto: false }); });

test("what the library doesn't have is written, can be read meanwhile, and is kept", async () => {
  await app();
  await search("my zip is stuck");
  expect(mockRouter.push).toHaveBeenCalledWith("/ask");
  await say({ type: "up" });
  expect(asks()).toEqual([{ type: "write", message: "my zip is stuck", writer: expect.stringMatching(/^https:\/\//) }]);
  expect(screen.getAllByText("Writing the steps").length).toBe(2);              // on its own screen, and in the library
  await say({ type: "progress", title: zip.title, steps: zip.steps.map((s) => s.say), built: 0, of: 2 });
  expect(screen.getByText("Pull the cloth out")).toBeTruthy();
  await say({ type: "progress", built: 1, of: 2 });
  expect(screen.getByText("Making the things, 1 of 2 done")).toBeTruthy(); expect(screen.getByText("1 of 2 done")).toBeTruthy();
  await say({ type: "written", reply: { reply: "Here's how", tutorial: zip } });
  expect(saved()).toMatchObject([{ title: zip.title, question: "my zip is stuck", slug: expect.stringMatching(/^mine-/) }]);
  expect(mockRouter.replace).toHaveBeenCalledWith(`/tutorial/${saved()[0]!.slug}`);
  expect(screen.getByRole("button", { name: "Written for you" })).toBeTruthy();
});

test("the same question again opens what was written, without asking the model", async () => {
  const slug = useWritten.getState().keep("my zip is stuck", zip);
  await app();
  await search(" My zip is stuck?");
  expect(mockRouter.push).toHaveBeenCalledWith(`/tutorial/${slug}`);
  expect(asks()).toEqual([]);
});

test("the library answers what it has, and mains and gas never reach the model", async () => {
  await app();
  await search("my tap is dripping");
  expect(mockRouter.push).toHaveBeenCalledWith("/tutorial/fix-a-dripping-tap");
  await search("rewire a socket");
  expect(screen.getByText("Leave this one to a professional")).toBeTruthy();
  expect(mockRouter.push).toHaveBeenCalledTimes(1);
});

test("one question at a time: the second one keeps its words", async () => {
  await app();
  await search("my zip is stuck"); await search("clean my glasses");
  expect(screen.getByText(/I'm still writing “my zip is stuck”/)).toBeTruthy();
  expect(screen.getByLabelText("What needs doing?").props.value).toBe("clean my glasses");
  await press("Stop"); await search("clean my glasses"); await say({ type: "up" });
  expect(asks().map((m) => m.message)).toEqual(["clean my glasses"]);
});

test("when it can't be written it says why, offers the closest one, and tries again", async () => {
  await app();
  await search("my kitchen tap drips at night"); await say({ type: "up" }); await say({ type: "trouble", why: "day" });
  expect(screen.getByText(/free allowance for new tutorials is used up/)).toBeTruthy();
  expect(screen.getByText("The closest one in the library")).toBeTruthy();
  await press("Try again"); await say({ type: "up" });
  expect(asks()).toHaveLength(2);
  await say({ type: "trouble", why: "failed" });
  expect(screen.getByText(/Check your internet connection/)).toBeTruthy();
});

test("what the model refuses is refused, and silence doesn't last for ever", async () => {
  jest.useFakeTimers();
  await app();
  await search("make a firework"); await say({ type: "up" }); await say({ type: "written", reply: { reply: "That is not safe at home.", tutorial: null, refused: true } });
  expect(screen.getByText("That is not safe at home.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  await press("Back to the library"); await search("my zip is stuck");
  await act(async () => { jest.advanceTimersByTime(121_000); });
  expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy();
  jest.useRealTimers();
});

test("a written tutorial says so, gets its picture from the scene, and can be removed", async () => {
  jest.useFakeTimers();
  mockSlug = useWritten.getState().keep("my zip is stuck", zip);
  await render(<TutorialScreen />);
  expect(screen.getByText("Written by a language model")).toBeTruthy();
  expect(screen.getByText(/Step 3 couldn't be drawn/)).toBeTruthy();
  await say({ type: "up" }); await say({ type: "ready", drawn: true });
  expect(mockPosted.at(-1)).toEqual({ type: "picture", step: 1, p: 0.6 });           // the first step that does something
  await say({ type: "picture", jpeg: "data:image/jpeg;base64,x" });
  expect(saved()[0]!.picture).toBe("data:image/jpeg;base64,x");
  await press("Remove this tutorial");
  expect(saved()).toHaveLength(1);
  await press("Tap again to remove it"); await act(async () => { jest.advanceTimersByTime(500); });
  expect(saved()).toHaveLength(0);
  jest.useRealTimers();
});

test("one that couldn't be drawn is followed in words, without a scene", async () => {
  mockSlug = useWritten.getState().keep("fold a boat", { ...zip, plain: true });
  mockSay = () => { throw new Error("no scene"); };
  await render(<TutorialScreen />);
  expect(screen.getByText(/words only/)).toBeTruthy();
  await press("Start"); await press("Next step"); await press("Next step");
  expect(screen.getByText("Test it")).toBeTruthy();
  await press("Finish");
  expect(mockRouter.back).toHaveBeenCalled();
});

test("only the newest thirty are kept", () => {
  for (let i = 0; i < 33; i++) useWritten.getState().keep(`question ${i}`, zip);
  expect(saved()).toHaveLength(30);
  expect(saved()[0]!.question).toBe("question 32");
  expect(new Set(saved().map((t) => t.slug)).size).toBe(30);
});
