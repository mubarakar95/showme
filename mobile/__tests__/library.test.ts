import { ask, find, GROUPS, inGroup, picture, slugOf, suggest, things, tutorials } from "@/lib/library";

test("every tutorial has an address of its own and a picture", () => {
  expect(tutorials.length).toBeGreaterThan(20);
  expect(new Set(tutorials.map((t) => slugOf(t.title))).size).toBe(tutorials.length);
  for (const t of tutorials) { expect(find(slugOf(t.title))).toBe(t); expect(picture(t)).toBeTruthy(); }
});

test("the groups hold every tutorial once", () => {
  const each = GROUPS.filter((g) => g.key !== "all").flatMap((g) => inGroup(g.key));
  expect(each.map((t) => t.title).sort()).toEqual(tutorials.map((t) => t.title).sort());
});

test.each([["my tap is dripping", "Fix a dripping tap"], ["how do I tie a bow tie?", "Tie a bow tie"], ["tie a tie", "Tie a tie"]])("%s finds %s", (q, title) => {
  expect(ask(q)).toMatchObject({ kind: "found", tutorial: { title } });
});

test("dangerous work is refused, and what isn't there is said to be missing", () => {
  expect(ask("rewire a socket")).toMatchObject({ kind: "refused", text: expect.stringContaining("qualified professional") });
  expect(ask("fix a gas leak").kind).toBe("refused");
  expect(ask("land a plane").kind).toBe("unknown");
});

test("typing suggests titles, and things to lay out are named once", () => {
  expect(suggest("t")).toEqual([]);
  expect(suggest("tie").slice(0, 2).every((t) => t.title.startsWith("Tie"))).toBe(true);
  expect(suggest("zzz")).toEqual([]);
  const names = things(find("change-the-batteries-in-a-remote")!);
  expect(new Set(names).size).toBe(names.length);
});
