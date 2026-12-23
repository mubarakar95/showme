import { memo } from "react";
import Svg, { G, Line, Path, Rect, Text } from "react-native-svg";

import { flatAt, middle, PAGE, penCircle, type Mark } from "@/lib/marks";
import { FONT, INK } from "@/lib/theme";

type Props = { items: Mark[]; view: [number, number]; H?: number[]; fit?: "xMidYMin" | "xMidYMid" };

/** What the coach draws on your page. `view` is the visible part in page units; with `H` it is a photo's pixels, seen through that perspective. */
export const Marks = memo(({ items, view, H, fit = "xMidYMin" }: Props) => (
  <Svg viewBox={`0 0 ${view[0]} ${view[1]}`} width="100%" height="100%" preserveAspectRatio={`${fit} meet`}>
    {items.map((m, i) => <G key={i} transform={H ? `matrix(${flatAt(H, middle(m)).map((v) => v.toFixed(5)).join(",")})` : undefined}><One m={m} /></G>)}
  </Svg>
));

function One({ m }: { m: Mark }) {
  const color = INK[m.tone ?? "hint"], pen = { stroke: color, strokeWidth: 6, strokeLinecap: "round", strokeLinejoin: "round", fill: "none" } as const;
  switch (m.type) {
    case "circle": return <Path d={penCircle(m.box)} {...pen} />;
    case "highlight": return <Rect x={m.box[0] - 6} y={m.box[1] - 6} width={m.box[2] - m.box[0] + 12} height={m.box[3] - m.box[1] + 12} rx={8} fill={color} opacity={0.18} />;
    case "check": return <Path d={`M${m.at[0]},${m.at[1]} l18,22 l40,-52`} {...pen} strokeWidth={9} />;
    case "arrow": {
      const a = Math.atan2(m.to[1] - m.from[1], m.to[0] - m.from[0]), head = (d: number) => `L${m.to[0] - 24 * Math.cos(a + d)},${m.to[1] - 24 * Math.sin(a + d)}`;
      return <G><Line x1={m.from[0]} y1={m.from[1]} x2={m.to[0]} y2={m.to[1]} {...pen} /><Path d={`M${m.to[0]},${m.to[1]} ${head(0.5)} M${m.to[0]},${m.to[1]} ${head(-0.5)}`} {...pen} /></G>;
    }
    case "ghost_ink": return <Text x={m.at[0]} y={m.at[1]} fontSize={m.size} fontFamily={FONT.hand} fill={color} opacity={0.7}>{m.text}</Text>;
    case "note": {
      const w = m.text.length * 17.5 + 34, y = m.at[1] - 28;                  // the engine leaves 19 units a letter free
      return (
        <G>
          {m.target && <Line x1={m.at[0]} y1={m.at[1]} x2={m.target[0]} y2={m.target[1]} stroke={color} strokeWidth={3} strokeDasharray="9 7" />}
          <Rect x={m.at[0]} y={y} width={w} height={56} rx={14} fill={color} />
          <Text x={m.at[0] + w / 2} y={y + 39} fontSize={32} fontFamily={FONT.semibold} fill="#fff" textAnchor="middle">{m.text}</Text>
        </G>
      );
    }
  }
}

/** A sheet of ruled paper, as much of it as fits. */
export const Paper = memo(({ height }: { height: number }) => (
  <Svg viewBox={`0 0 ${PAGE[0]} ${height}`} width="100%" height="100%" preserveAspectRatio="xMidYMin meet">
    <Rect width={PAGE[0]} height={height} fill={INK.paper} />
    {Array.from({ length: Math.max(0, Math.ceil((height - 150) / 110)) }, (_, i) => <Rect key={i} y={150 + i * 110} width={PAGE[0]} height={2} fill={INK.rule} />)}
  </Svg>
));
