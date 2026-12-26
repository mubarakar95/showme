import { flatAt, penCircle, perspective, strokePath, through, zoomTo, type Point } from "@/lib/marks";

const corners: Point[] = [[0.2, 0.1], [0.7, 0.15], [0.8, 0.9], [0.1, 0.85]], size: Point = [2000, 1500];
const near = (a: readonly number[], b: readonly number[], digits = 3) => a.forEach((v, i) => expect(v).toBeCloseTo(b[i]!, digits));

test("the page's corners land on the photo's", () => {
  const H = perspective(corners, size);
  ([[0, 0], [1000, 0], [1000, 1414], [0, 1414]] as Point[]).forEach((p, i) => near(through(H, p), [corners[i]![0] * 2000, corners[i]![1] * 1500]));
});

test("around a mark, its flat matrix agrees with the perspective", () => {
  const H = perspective(corners, size), at: Point = [400, 300], [a, b, c, d, e, f] = flatAt(H, at);
  const flat = ([x, y]: Point) => [a * x + c * y + e, b * x + d * y + f];
  near(flat(at), through(H, at));
  const far: Point = [520, 330], off = flat(far).map((v, i) => Math.abs(v - through(H, far)[i]!));
  expect(Math.max(...off)).toBeLessThan(12);                      // of 2000: a letter's width of a mark stays where it belongs
});

test("moving in fills the view with the page and never shrinks the photo", () => {
  const view: Point = [390, 340], z = zoomTo(corners, size, view), fit = Math.min(390 / 2000, 340 / 1500);
  const x = (u: number) => 195 + z.x + z.scale * ((390 - 2000 * fit) / 2 + u * 2000 * fit - 195);
  expect(x(0.8) - x(0.1)).toBeCloseTo(0.96 * 390, 3);
  expect((x(0.8) + x(0.1)) / 2).toBeCloseTo(195, 3);
  expect(zoomTo([[0, 0], [1, 0], [1, 1], [0, 1]], size, view)).toEqual({ scale: 1, x: 0, y: 0 });
});

test("strokes: nothing, a dot, a line", () => {
  expect(strokePath([])).toBe("");
  expect(strokePath([[5, 6]])).toBe("M5,6 L5.1,6");
  expect(strokePath([[0, 0], [10, 0], [20, 10]])).toContain("Q10.0,0.0 15.0,5.0");
  expect(penCircle([0, 0, 100, 50]).startsWith("M")).toBe(true);
});
