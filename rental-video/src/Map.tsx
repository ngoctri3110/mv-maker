import React, { useMemo } from "react";
import { C, fontFamily } from "./theme";

export type Pt = [number, number];
export type Cam = { x: number; y: number; z: number }; // tâm (mét) và số px trên 1 mét
export type Ward = { name: string; gv: boolean; rings: Pt[][]; tint?: string };
export type Poi = { name: string; label: string; chip: string; icon: string; p: Pt; km: number };
export type MapData = {
  pinWard: string | null;
  wards: Ward[];
  roads: { c: number; p: Pt[] }[];
  water: Pt[][];
  street: Pt[][];
  pois: Poi[];
  near: Poi | null;
};

export const W = 1080;
export const H = 1920;

export const project = (p: Pt, cam: Cam): Pt => [W / 2 + (p[0] - cam.x) * cam.z, H / 2 + (p[1] - cam.y) * cam.z];

const line = (pts: Pt[]) => "M" + pts.map((p) => `${p[0]} ${p[1]}`).join("L");
const ring = (pts: Pt[]) => line(pts) + "Z";

export const centroid = (w: Ward): Pt => {
  const r = w.rings.reduce((a, b) => (b.length > a.length ? b : a));
  let ax = 0, ay = 0, A = 0;
  for (let i = 0; i < r.length; i++) {
    const [x1, y1] = r[i];
    const [x2, y2] = r[(i + 1) % r.length];
    const c = x1 * y2 - x2 * y1;
    A += c;
    ax += (x1 + x2) * c;
    ay += (y1 + y2) * c;
  }
  return [ax / (3 * A), ay / (3 * A)];
};

export type MapState = {
  map: MapData;
  cam: Cam;
  outline: number; // 0..1 độ đậm đường biên khu vực
  tint: number; // màu từng phường
  hi: number; // tô nổi phường có phòng
  dim: number; // 0..1 phủ trắng (cảnh ảnh)
};

/** Nền bản đồ OSM: vẽ bằng viewBox nên zoom chỉ đổi viewBox, nét giữ nguyên độ dày. */
export const BaseMap: React.FC<MapState> = ({ map, cam, outline, tint, hi, dim }) => {
  const { wards, pinWard } = map;
  const gvWards = wards.filter((w) => w.gv);
  const d = useMemo(() => {
    const byClass = ["", "", "", ""];
    for (const r of map.roads) byClass[r.c] += line(r.p);
    return {
      roads: byClass,
      water: map.water.map(line).join(""),
      other: wards.filter((w) => !w.gv).map((w) => w.rings.map(ring).join("")).join(""),
    };
  }, [map, wards]);
  const vw = W / cam.z;
  const vh = H / cam.z;
  const ns = { vectorEffect: "non-scaling-stroke" as const, fill: "none" };
  const widths = [11, 9, 6, 4];
  return (
    <svg width={W} height={H} viewBox={`${cam.x - vw / 2} ${cam.y - vh / 2} ${vw} ${vh}`} style={{ position: "absolute", inset: 0 }}>
      <rect x={cam.x - vw} y={cam.y - vh} width={vw * 2} height={vh * 2} fill={C.land} />
      <path d={d.water} {...ns} stroke={C.water} strokeWidth={7} strokeLinecap="round" />
      <path d={d.other} {...ns} stroke="#BFC5CC" strokeWidth={2} strokeDasharray="8 8" />
      {/* Đường biên quận: vẽ nét dày dưới, rồi tô nền phường lên trên che các cạnh chung bên trong */}
      <g opacity={outline}>
        {gvWards.map((w) => (
          <path key={`o${w.name}`} d={w.rings.map(ring).join("")} vectorEffect="non-scaling-stroke" fill={C.land} stroke={C.ink} strokeWidth={9} strokeLinejoin="round" />
        ))}
        {gvWards.map((w) => (
          <path key={`f${w.name}`} d={w.rings.map(ring).join("")} fill="#FFFDF4" fillOpacity={0.7} />
        ))}
      </g>
      {gvWards.map((w) => (
        <path
          key={`t${w.name}`}
          d={w.rings.map(ring).join("")}
          vectorEffect="non-scaling-stroke"
          fill={w.tint ?? C.accent}
          fillOpacity={0.22 * tint + (w.name === pinWard ? 0.1 * hi : 0)}
          stroke="#FFFFFF"
          strokeOpacity={tint}
          strokeWidth={3}
        />
      ))}
      {d.roads.map((p, i) => (
        <path key={`e${i}`} d={p} {...ns} stroke={C.roadEdge} strokeWidth={widths[i] + 3} strokeLinecap="round" strokeLinejoin="round" />
      ))}
      {d.roads.map((p, i) => (
        <path key={`r${i}`} d={p} {...ns} stroke={i < 2 ? "#FFF6DD" : C.road} strokeWidth={widths[i]} strokeLinecap="round" strokeLinejoin="round" />
      ))}
      {gvWards
        .filter((w) => w.name === pinWard)
        .map((w) => (
          <path key="hi" d={w.rings.map(ring).join("")} vectorEffect="non-scaling-stroke" fill="none" stroke={C.accentDeep} strokeOpacity={hi} strokeWidth={6} strokeDasharray="14 8" />
        ))}
      <rect x={cam.x - vw} y={cam.y - vh} width={vw * 2} height={vh * 2} fill="#FFFFFF" opacity={dim} />
    </svg>
  );
};

/** Đường vẽ dần trong hệ px màn hình (để nét đứt và độ dài vẽ đúng). */
export const ScreenPath: React.FC<{
  pts: Pt[][];
  cam: Cam;
  progress: number;
  color: string;
  width: number;
  dash?: string;
  casing?: string;
}> = ({ pts, cam, progress, color, width, dash, casing }) => {
  const paths = pts.map((ps) => ps.map((p) => project(p, cam)));
  if (progress <= 0) return null;
  return (
    <svg width={W} height={H} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
      {paths.map((ps, i) => {
        let L = 0;
        for (let k = 1; k < ps.length; k++) L += Math.hypot(ps[k][0] - ps[k - 1][0], ps[k][1] - ps[k - 1][1]);
        const dd = line(ps);
        const drawn = { strokeDasharray: `${L} ${L}`, strokeDashoffset: L * (1 - progress) };
        return (
          <g key={i}>
            {casing ? <path d={dd} fill="none" stroke={casing} strokeWidth={width + 6} strokeLinecap="round" strokeLinejoin="round" style={drawn} /> : null}
            {dash ? (
              <mask id={`m${i}${color.slice(1)}`}>
                <path d={dd} fill="none" stroke="#fff" strokeWidth={width + 8} strokeLinecap="round" style={drawn} />
              </mask>
            ) : null}
            <path
              d={dd}
              fill="none"
              stroke={color}
              strokeWidth={width}
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={dash}
              mask={dash ? `url(#m${i}${color.slice(1)})` : undefined}
              style={dash ? undefined : drawn}
            />
          </g>
        );
      })}
    </svg>
  );
};

export const Pill: React.FC<{
  x: number;
  y: number;
  children: React.ReactNode;
  color?: string;
  bg?: string;
  scale?: number;
  anchor?: "left" | "right" | "center";
  size?: number;
}> = ({ x, y, children, color = C.ink, bg = "#FFFFFF", scale = 1, anchor = "center", size = 30 }) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      transform: `translate(${anchor === "center" ? "-50%" : anchor === "right" ? "-100%" : "0"}, -50%) scale(${scale})`,
      transformOrigin: anchor === "left" ? "left center" : anchor === "right" ? "right center" : "center",
      display: "flex",
      alignItems: "center",
      gap: 10,
      padding: "8px 18px",
      borderRadius: 999,
      background: bg,
      color,
      fontFamily,
      fontWeight: 800,
      fontSize: size,
      whiteSpace: "nowrap",
      boxShadow: "0 6px 18px rgba(0,0,0,0.18)",
      border: `3px solid ${color === "#FFFFFF" ? bg : color}`,
    }}
  >
    {children}
  </div>
);
