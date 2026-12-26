// Where the teacher's marks go. The engine places them on a page 1000 wide and 1414 high; on a photo that page lies at an angle.
import { homography } from "@/shared/homography";

export type Point = [number, number];
type Box = [number, number, number, number];
type Tone = "error" | "ok" | "hint";
export type Mark = { tone?: Tone } & (
  | { type: "circle"; box: Box }
  | { type: "highlight"; box: Box }
  | { type: "check"; at: Point }
  | { type: "arrow"; from: Point; to: Point }
  | { type: "ghost_ink"; text: string; at: Point; size: number }
  | { type: "note"; text: string; at: Point; target?: Point }
);
export type Line = { text: string; status: "ok" | "error" | "unreadable" | "start" | "unchecked" };
export type Overlay = { state: string; say: string; items: Mark[]; lines: Line[]; ask?: { line: number; options: string[] } };

export const PAGE: Point = [1000, 1414];
const CORNERS: Point[] = [[0, 0], [1000, 0], [1000, 1414], [0, 1414]];

/** A circle as a pen makes it: a little uneven, and not closed exactly. */
export function penCircle([x0, y0, x1, y1]: Box) {
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, rx = (x1 - x0) / 2 + 14, ry = (y1 - y0) / 2 + 8;
  return Array.from({ length: 41 }, (_, i) => {
    const t = (i / 40) * Math.PI * 2.15 - 0.3, w = 1 + 0.03 * Math.sin(i * 1.7);
    return `${i ? "L" : "M"}${(cx + rx * w * Math.cos(t)).toFixed(1)},${(cy + ry * w * Math.sin(t)).toFixed(1)}`;
  }).join(" ");
}

/** From the page to a photo: corners are fractions of the photo's size. */
export const perspective = (corners: Point[], [w, h]: Point) => homography(CORNERS, corners.map(([x, y]) => [x * w, y * h]));

export function through(H: number[], [x, y]: Point): Point {
  const [a, b, c, d, e, f, g, h] = H as [number, number, number, number, number, number, number, number], w = g * x + h * y + 1;
  return [(a * x + b * y + c) / w, (d * x + e * y + f) / w];
}

/** How to move a photo that is fitted into a view so that the page fills its width, from the top: what `transform` needs, about the centre. */
export function zoomTo(corners: Point[], [w, h]: Point, [vw, vh]: Point, most = 4) {
  const fit = Math.min(vw / w, vh / h), at = corners.map(([x, y]): Point => [(vw - w * fit) / 2 + x * w * fit, (vh - h * fit) / 2 + y * h * fit]);
  const xs = at.map((p) => p[0]), top = Math.min(...at.map((p) => p[1])), left = Math.min(...xs), right = Math.max(...xs);
  const scale = Math.max(1, Math.min(most, (0.96 * vw) / (right - left)));
  return { scale, x: scale * (vw / 2 - (left + right) / 2), y: scale === 1 ? 0 : 0.02 * vh - vh / 2 - scale * (top - vh / 2) };
}

/** SVG can't draw in perspective, but around one mark the page is as good as flat: the matrix that is right at that spot. */
export function flatAt(H: number[], at: Point): [number, number, number, number, number, number] {
  const p = through(H, at), dx = through(H, [at[0] + 1, at[1]]), dy = through(H, [at[0], at[1] + 1]);
  const a = dx[0] - p[0], b = dx[1] - p[1], c = dy[0] - p[0], d = dy[1] - p[1];
  return [a, b, c, d, p[0] - a * at[0] - c * at[1], p[1] - b * at[0] - d * at[1]];
}

export function middle(m: Mark): Point {
  if (m.type === "circle" || m.type === "highlight") return [(m.box[0] + m.box[2]) / 2, (m.box[1] + m.box[3]) / 2];
  if (m.type === "arrow") return [(m.from[0] + m.to[0]) / 2, (m.from[1] + m.to[1]) / 2];
  return m.at;
}

/** A smooth line through the points of a stroke, as the pad on the website draws it (web/pad.js). */
export function strokePath(pts: Point[]) {
  "worklet";
  const first = pts[0];
  if (!first) return "";
  if (pts.length < 3) { const e = pts[pts.length - 1]!; return `M${first[0]},${first[1]} L${e[0] + 0.1},${e[1]}`; }
  let d = `M${first[0]},${first[1]}`;
  for (let i = 1; i < pts.length; i++) {
    const p = pts[i - 1]!, q = pts[i]!;
    d += ` Q${p[0].toFixed(1)},${p[1].toFixed(1)} ${((p[0] + q[0]) / 2).toFixed(1)},${((p[1] + q[1]) / 2).toFixed(1)}`;
  }
  return d;
}
