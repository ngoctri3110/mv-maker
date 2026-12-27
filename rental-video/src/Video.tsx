import React from "react";
import { Audio } from "@remotion/media";
import { AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Captions } from "./Captions";
import { Icon, IconName } from "./Icons";
import { BaseMap, Cam, centroid, MapData, Pill, project, Pt, ScreenPath } from "./Map";
import { CharId } from "./Chibi";
import { FxEvent, Reveal } from "./Fx";
import { C, clamp, fontFamily } from "./theme";
import { Duo } from "./Duo";
import { TimedScene } from "./timeline";

// Mọi thứ riêng của một căn (chữ, ảnh, mốc thời gian, camera) đến từ props.json do make.py dựng.
// Không sửa file này cho một căn cụ thể: sửa listing.json.

type Chip = { icon: IconName; text: string; at: number };
export type Section = {
  kind: "drama" | "chat" | "hook" | "area" | "photo" | "location" | "tiles" | "costs" | "end" | "area3d" | "city3d";
  clip?: string;
  accent?: string;
  reveal?: Reveal;
  look?: "duel" | "sad";
  warm?: number;
  door?: string;
  step?: string;
  kicker: string;
  title: string;
  tone?: string;
  start: number;
  end: number;
  lines: number[];
  photo?: string;
  pos?: string;
  zoom?: number;
  card?: "solar";
  layout?: "rows" | "grid";
  photos?: string[];
  photoSize?: [number, number];
  frame?: [number, number];
  moves?: { at: number; x: number; y: number; z: number }[];
  chat?: { name: string; sub?: string };
  bubbles?: { text: string; who: string; tone?: string; side: "left" | "right"; photo?: string; locked?: string; at: number }[];
  stamp?: { text: string; at: number; color?: string };
  stamps?: { text: string; at: number; color?: string; x?: number; y?: number; rot?: number }[];
  callouts?: { icon: IconName; text: string; x: number; y: number; at: number; side?: "left" | "right" }[];
  items?: { icon: IconName; text: string; at: number; tone?: string; bad?: boolean }[];
  rows?: { icon: IconName; name: string; price: string; unit?: string; at: number }[];
  badge?: { icon?: IconName; text: string; at: number };
  cta?: { icon?: IconName; title: string; sub?: string; address?: string };
  chips?: Chip[];
  lastLine?: number;
};
type LocEv = {
  draw: [number, number];
  ward: number;
  label: [number, number];
  pin: number;
  near: number;
  close: [number, number];
  poi: number;
  foot: [number, number];
  hiFrom: [number, number];
  hiTo: number;
  hiEnd: number;
  tintTo: number;
};
export type ListingProps = {
  style?: "duo";
  fx?: FxEvent[];
  cast?: Record<string, { char: CharId; side: "left" | "right" | "center" }>;
  counter?: string;
  totalFrames: number;
  lines: TimedScene[];
  sections: Section[];
  map: MapData;
  cams: [number, Cam][];
  loc: LocEv | null;
  tint: { from: number; to: number } | null;
  sfx: [string, number, number][];
  place: { pinLabel: string; wardLabel: string; street: string; nearLabel: string; nearIcon: string; areaName: string };
};

// ---------- chuyển động ----------
export const pop = (f: number, s: number, d = 9) =>
  interpolate(f, [s, s + d], [0, 1], { ...clamp, easing: Easing.out(Easing.back(1.8)) });
export const ease = (f: number, a: number, b: number) =>
  b <= a ? (f >= a ? 1 : 0) : interpolate(f, [a, b], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
export const fadeIO = (f: number, a: number, b: number, d = 8) =>
  b - a <= 2 * d ? 0 : interpolate(f, [a, a + d, b - d, b], [0, 1, 1, 0], clamp);
export const tone = (t?: string, dflt: string = C.accent) => (t && t in C ? C[t as keyof typeof C] : dflt);
const vis = (p: number) => Math.min(1, Math.max(0, p * 3));

export const camAt = (keys: [number, Cam][], f: number): Cam => {
  if (keys.length === 0) return { x: 0, y: 0, z: 0.3 };
  if (keys.length === 1) return keys[0][1];
  let i = 0;
  while (i < keys.length - 2 && f >= keys[i + 1][0]) i++;
  const [fa, a] = keys[i];
  const [fb, b] = keys[i + 1];
  const t = ease(f, fa, fb);
  const z = Math.exp(Math.log(a.z) + (Math.log(b.z) - Math.log(a.z)) * t);
  // tâm đi theo tỉ lệ zoom để không bị "trôi" khi phóng to
  const za = 1 / a.z, zb = 1 / b.z, zz = 1 / z;
  const k = Math.abs(zb - za) < 1e-9 ? t : (zz - za) / (zb - za);
  return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z };
};

// ---------- khung chung ----------
const Header: React.FC<{ f: number; sections: Section[] }> = ({ f, sections }) => {
  let i = 0;
  while (i < sections.length - 1 && f >= sections[i + 1].start) i++;
  const s = sections[i];
  const t = pop(f, s.start + 2, 10);
  return (
    <div style={{ position: "absolute", left: 56, right: 56, top: 168, fontFamily }}>
      <div
        style={{
          display: "inline-flex", alignItems: "center", gap: 12, background: C.ink, color: "#fff", fontWeight: 800,
          fontSize: 26, letterSpacing: 3, padding: "8px 18px", borderRadius: 8, opacity: t,
          transform: `translateX(${(1 - t) * -30}px)`,
        }}
      >
        <span style={{ width: 12, height: 12, borderRadius: 6, background: C.accent }} />
        {s.kicker}
      </div>
      <div
        style={{
          marginTop: 16, fontWeight: 900, fontSize: 78, lineHeight: 1.08, color: C.ink, letterSpacing: -1,
          WebkitTextStroke: "14px #FFFFFF", paintOrder: "stroke fill", opacity: t, transform: `translateY(${(1 - t) * 26}px)`,
        }}
      >
        {s.title}
      </div>
      <div style={{ display: "flex", gap: 8, marginTop: 18 }}>
        {sections.map((_, k) => (
          <div
            key={k}
            style={{
              width: k === i ? 54 : 22, height: 9, borderRadius: 5,
              background: k < i ? C.ink : k === i ? C.accent : "rgba(21,23,28,0.18)",
            }}
          />
        ))}
      </div>
    </div>
  );
};

const ChipCard: React.FC<{ f: number; from: number; to: number; chips: Chip[]; tone?: string }> = ({ f, from, to, chips, tone: tn = C.accent }) => {
  const o = fadeIO(f, from, to, 7);
  if (o <= 0) return null;
  return (
    <div
      style={{
        position: "absolute", left: 44, right: 44, top: 1432, minHeight: 120, padding: "18px 22px",
        background: "rgba(255,255,255,0.96)", borderRadius: 26, borderTop: `8px solid ${tn}`,
        boxShadow: "0 12px 40px rgba(0,0,0,0.16)", display: "flex", flexWrap: "wrap", gap: 14, alignContent: "flex-start",
        opacity: o, transform: `translateY(${(1 - o) * 30}px)`, fontFamily,
      }}
    >
      {chips.map((c, k) => {
        const p = pop(f, c.at, 8);
        return (
          <div
            key={k}
            style={{
              display: "flex", alignItems: "center", gap: 10, padding: "8px 16px 8px 10px", background: "#F3F4F6",
              borderRadius: 14, fontWeight: 800, fontSize: 31, color: C.ink, opacity: vis(p), transform: `scale(${0.6 + 0.4 * p})`,
            }}
          >
            <Icon name={c.icon} size={38} />
            {c.text}
          </div>
        );
      })}
    </div>
  );
};

const Photo: React.FC<{
  src: string; x: number; y: number; w: number; h: number; pos?: string; zoom?: number; rot?: number;
  children?: React.ReactNode; style?: React.CSSProperties; view?: string;
}> = ({ src, x, y, w, h, pos = "50% 50%", zoom = 1, rot = 0, children, style, view }) => (
  <div
    style={{
      position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 30, overflow: "hidden",
      border: "10px solid #FFFFFF", boxShadow: "0 24px 60px rgba(0,0,0,0.28)", transform: `rotate(${rot}deg)`, ...style,
    }}
  >
    <div style={{ position: "absolute", inset: 0, transform: view ?? `scale(${zoom})`, transformOrigin: view ? "0 0" : "50% 45%" }}>
      <Img src={staticFile(`img/${src}`)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: pos }} />
      {children}
    </div>
  </div>
);

export const Stamp: React.FC<{ f: number; at: number; text: string; color: string; x: number; y: number; rot?: number }> = ({ f, at: a, text, color, x, y, rot = -8 }) => {
  const p = interpolate(f, [a, a + 6], [2.2, 1], { ...clamp, easing: Easing.out(Easing.quad) });
  return (
    <div
      style={{
        position: "absolute", left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${p})`,
        opacity: f >= a ? 1 : 0, padding: "10px 30px", border: `8px solid ${color}`, borderRadius: 18, color,
        background: "rgba(255,255,255,0.92)", fontFamily, fontWeight: 900, fontSize: 64, letterSpacing: 2, whiteSpace: "nowrap",
      }}
    >
      {text}
    </div>
  );
};

const Tile: React.FC<{ icon: IconName; text: string; s: number; x: number; y: number; w: number; h: number; iconSize: number; tone: string; row?: boolean }> = ({
  icon, text, s, x, y, w, h, iconSize, tone: tn, row,
}) => (
  <div
    style={{
      position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 30, background: "#FFFFFF",
      boxShadow: "0 16px 40px rgba(0,0,0,0.14)", borderLeft: row ? `14px solid ${tn}` : undefined,
      borderTop: row ? undefined : `14px solid ${tn}`, display: "flex", flexDirection: row ? "row" : "column",
      alignItems: "center", justifyContent: row ? "flex-start" : "center", gap: row ? 36 : 24, padding: row ? "0 40px" : 20,
      boxSizing: "border-box", fontFamily, fontWeight: 900, fontSize: 46, color: C.ink, textAlign: row ? "left" : "center",
      lineHeight: 1.12, opacity: vis(s), transform: `translateX(${(1 - s) * 120}px) scale(${0.85 + 0.15 * s})`,
    }}
  >
    <Icon name={icon} size={iconSize} />
    <div>{text}</div>
  </div>
);

const PinMark: React.FC<{ f: number; pin: Pt; drop?: number; opacity?: number }> = ({ f, pin, drop = 0, opacity = 1 }) => {
  const pulse = (f % 40) / 40;
  return (
    <>
      <div
        style={{
          position: "absolute", left: pin[0] - 40, top: pin[1] - 40, width: 80, height: 80, borderRadius: 40,
          border: `5px solid ${C.hot}`, opacity: (1 - pulse) * opacity, transform: `scale(${0.4 + pulse * 1.4})`,
        }}
      />
      <div style={{ position: "absolute", left: pin[0] - 45, top: pin[1] - 100 + drop, opacity }}>
        <Icon name="pin" size={90} />
        <div style={{ position: "absolute", left: 26, top: 14, width: 38, height: 38 }}>
          <Icon name="home" size={38} />
        </div>
      </div>
    </>
  );
};

// ---------- cảnh ----------
type SceneP = { f: number; s: Section; P: ListingProps; cam: Cam };
const lineAt = (P: ListingProps, i: number, p: number) => Math.round(P.lines[i].from + P.lines[i].dur * p);

const HOOK_LAYOUT = [
  { dx: -250, dy: 70, r: -13 },
  { dx: 250, dy: 70, r: 13 },
  { dx: -130, dy: 20, r: -6 },
  { dx: 130, dy: 20, r: 6 },
  { dx: 0, dy: 0, r: 0 },
];
const HookScene: React.FC<SceneP> = ({ f, s, P }) => {
  const o = fadeIO(f, s.start - 10, s.end + 4);
  if (o <= 0) return null;
  const photos = (s.photos ?? []).slice(-5);
  const layout = HOOK_LAYOUT.slice(5 - photos.length);
  const li = s.lines[s.lines.length - 1];
  const squeeze = s.lines.length > 1 ? ease(f, lineAt(P, li, 0), lineAt(P, li, 0.3)) : 0;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {photos.map((src, k) => {
        const c = layout[k];
        const p = pop(f, 6 + k * 7, 10);
        const spread = 1 - 0.25 * squeeze;
        return (
          <Photo key={k} src={src} x={540 - 210 + c.dx * spread} y={470 + c.dy + (1 - p) * 500} w={420} h={580} rot={c.r * spread} style={{ opacity: p > 0 ? 1 : 0 }} />
        );
      })}
      {s.stamp ? <Stamp f={f} at={s.stamp.at} text={s.stamp.text} color={tone(s.stamp.color, C.hot)} x={540} y={1150} rot={-5} /> : null}
    </AbsoluteFill>
  );
};

// Khung chat điện thoại: mỗi câu thoại là một bong bóng, tin cũ trôi lên khi tin mới tới
const ChatScene: React.FC<SceneP> = ({ f, s }) => {
  const o = s.start === 0 ? interpolate(f, [s.end - 8, s.end], [1, 0], clamp) : fadeIO(f, s.start, s.end);
  if (o <= 0) return null;
  const bubbles = s.bubbles ?? [];
  return (
    <AbsoluteFill style={{ opacity: o, fontFamily }}>
      <div
        style={{
          position: "absolute", left: 80, top: 430, width: 920, height: 790, borderRadius: 44, background: "#FFFFFF", overflow: "hidden",
          boxShadow: "0 24px 60px rgba(0,0,0,0.24)", display: "flex", flexDirection: "column",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 20, padding: "20px 32px", borderBottom: "3px solid #E9ECF0", background: "#fff", zIndex: 1 }}>
          <div style={{ width: 72, height: 72, borderRadius: 36, background: tone(s.tone), display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontWeight: 900, fontSize: 38 }}>
            {(s.chat?.name ?? "").trim().split(/\s+/).pop()?.[0]?.toUpperCase()}
          </div>
          <div>
            <div style={{ fontWeight: 900, fontSize: 38, color: C.ink, lineHeight: 1.1 }}>{s.chat?.name}</div>
            {s.chat?.sub ? <div style={{ fontWeight: 700, fontSize: 25, color: C.dim }}>{s.chat.sub}</div> : null}
          </div>
        </div>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "flex-end", padding: "0 32px 28px", background: "#F3F5F8" }}>
          {bubbles.map((b, k) => {
            if (f < b.at - 4 && !(k === 0 && s.start === 0)) return null;
            const p = k === 0 && s.start === 0 ? 1 : pop(f, b.at - 4, 10);
            const right = b.side === "right";
            return (
              <div
                key={k}
                style={{
                  flexShrink: 0, alignSelf: right ? "flex-end" : "flex-start", maxWidth: 700, marginTop: 20, padding: b.photo ? 14 : "18px 28px",
                  borderRadius: 34, borderBottomRightRadius: right ? 8 : 34, borderBottomLeftRadius: right ? 34 : 8,
                  background: right ? tone(b.tone) : "#FFFFFF", color: right ? "#fff" : C.ink, boxShadow: "0 6px 18px rgba(0,0,0,0.08)",
                  fontWeight: 700, fontSize: 37, lineHeight: 1.25, opacity: vis(p), transform: `scale(${0.7 + 0.3 * p})`,
                  transformOrigin: right ? "right bottom" : "left bottom",
                }}
              >
                {b.photo ? <Img src={staticFile(`img/${b.photo}`)} style={{ width: 560, height: 220, objectFit: "cover", borderRadius: 24, display: "block", marginBottom: 12 }} /> : null}
                <div style={{ padding: b.photo ? "0 14px 6px" : 0 }}>{b.text}</div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const AreaOverlay: React.FC<SceneP> = ({ f, s, P, cam }) => {
  const o = fadeIO(f, s.start, s.end);
  if (o <= 0) return null;
  const t0 = lineAt(P, s.lines[0], 0.15);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {P.map.wards
        .filter((w) => w.gv)
        .map((w, k) => {
          const [x, y] = project(centroid(w), cam);
          return (
            <Pill key={w.name} x={x} y={y} scale={pop(f, t0 + k * 5)} size={24}>
              {w.name}
            </Pill>
          );
        })}
    </AbsoluteFill>
  );
};

// Khung ảnh chuẩn của các cảnh ảnh: 900x850 tại (90, 420)
export const PhotoScene: React.FC<SceneP & { cy?: number }> = ({ f, s, cy = 845 }) => {
  const [PW, PH] = s.frame ?? [900, 850];
  const o = fadeIO(f, s.start, s.end);
  if (o <= 0 || !s.photo) return null;
  const pos = s.pos ?? "50% 50%";
  const [px, py] = pos.split(/\s+/).map((v) => parseFloat(v) / 100);
  const [iw, ih] = s.photoSize ?? [PW, PH];
  const sc = Math.max(PW / iw, PH / ih);
  const P2 = (x: number, y: number): Pt => [x * iw * sc - (iw * sc - PW) * px, y * ih * sc - (ih * sc - PH) * py];
  const z0 = s.zoom ?? 1;
  // camera trong ảnh: đi lần lượt qua các điểm `moves`, không lộ mép ảnh
  let v = { x: PW / 2, y: PH / 2, z: z0 + 0.06 * ease(f, s.start, s.end) };
  for (const m of s.moves ?? []) {
    const [mx, my] = P2(m.x, m.y);
    const t = ease(f, m.at - 6, m.at + 26);
    v = { x: v.x + (mx - v.x) * t, y: v.y + (my - v.y) * t, z: v.z + (m.z - v.z) * t };
  }
  const edge = (c: number, size: number) => Math.min(0, Math.max(size - size * v.z, size / 2 - c * v.z));
  const view = s.moves ? `translate(${edge(v.x, PW)}px, ${edge(v.y, PH)}px) scale(${v.z})` : undefined;
  const pz = view ? 1 / v.z : 1;
  return (
    <AbsoluteFill style={{ opacity: o, transform: `translateY(${(1 - o) * 40}px)` }}>
      <Photo src={s.photo} x={540 - PW / 2} y={cy - PH / 2} w={PW} h={PH} pos={pos} zoom={z0 + 0.06 * ease(f, s.start, s.end)} view={view}>
        {(s.callouts ?? []).map((it) => {
          const p = P2(it.x, it.y);
          const side = it.side ?? (it.x < 0.5 ? "left" : "right");
          const sp = pop(f, it.at);
          return (
            <React.Fragment key={it.text}>
              <div
                style={{
                  position: "absolute", left: p[0] - 16, top: p[1] - 16, width: 32, height: 32, borderRadius: 16,
                  background: C.accent, border: "5px solid #fff", transform: `scale(${sp * pz})`,
                }}
              />
              <Pill x={p[0] + (side === "left" ? 30 : -30) * pz} y={p[1] < 90 ? p[1] + 50 * pz : p[1] - 50 * pz} anchor={side} scale={sp * pz} size={30}>
                <Icon name={it.icon} size={40} />
                {it.text}
              </Pill>
            </React.Fragment>
          );
        })}
      </Photo>
      {(s.stamps ?? []).map((st, k) => (
        <Stamp key={k} f={f} at={st.at} text={st.text} color={tone(st.color, C.hot)} x={st.x ?? 540} y={st.y ?? 640 + k * 470} rot={st.rot ?? (k % 2 ? 6 : -8)} />
      ))}
      {s.card === "solar" ? <SolarCard f={f} at={s.start + 26} /> : null}
    </AbsoluteFill>
  );
};

const SolarCard: React.FC<{ f: number; at: number }> = ({ f, at: a }) => {
  const s = pop(f, a, 12);
  return (
    <div
      style={{
        position: "absolute", left: 110, top: 880, width: 380, height: 360, borderRadius: 30, background: "rgba(255,255,255,0.95)",
        boxShadow: "0 18px 40px rgba(0,0,0,0.25)", transform: `scale(${s})`, transformOrigin: "left bottom",
      }}
    >
      <div style={{ position: "absolute", left: 210, top: 20, transform: `rotate(${f * 1.5}deg)` }}>
        <Icon name="sun" size={140} />
      </div>
      <div style={{ position: "absolute", left: 30, top: 110 }}>
        <Icon name="solar" size={210} />
      </div>
      {[0, 1, 2].map((k) => {
        const t = ((f + k * 15) % 45) / 45;
        return (
          <div key={k} style={{ position: "absolute", left: 300 - k * 20, top: 160 + t * 120, opacity: 1 - t }}>
            <Icon name="drop" size={36} />
          </div>
        );
      })}
    </div>
  );
};

const km = (v: number) => v.toFixed(1).replace(".", ",");

const LocationOverlay: React.FC<SceneP> = ({ f, s, P, cam }) => {
  const L = P.loc;
  const o = fadeIO(f, s.start, s.end, 6);
  if (o <= 0 || !L) return null;
  const { map, place } = P;
  const pin = project([0, 0], cam);
  const drop = interpolate(f, [L.pin, L.pin + 10], [-300, 0], { ...clamp, easing: Easing.bounce });
  const close = 1 - ease(f, L.close[0], L.close[1]);
  // nhãn tên đường: đoạn cách ghim 250-650 m, ưu tiên phía dưới ghim (nhãn địa chỉ nằm phía trên)
  let best: [Pt, Pt] | null = null;
  let bs = -1e9;
  for (const ln of map.street)
    for (let k = 1; k < ln.length; k++) {
      const m: Pt = [(ln[k][0] + ln[k - 1][0]) / 2, (ln[k][1] + ln[k - 1][1]) / 2];
      const d = Math.hypot(m[0], m[1]);
      const sc = (d >= 250 && d <= 650 ? 1000 : -Math.abs(d - 450)) + m[1];
      if (sc > bs) {
        bs = sc;
        best = [ln[k - 1], ln[k]];
      }
    }
  let label: React.ReactNode = null;
  if (best && place.street) {
    const ang = (Math.atan2(best[1][1] - best[0][1], best[1][0] - best[0][0]) * 180) / Math.PI;
    const angN = ang > 90 ? ang - 180 : ang < -90 ? ang + 180 : ang;
    const lab = project([(best[0][0] + best[1][0]) / 2, (best[0][1] + best[1][1]) / 2], cam);
    label = (
      <div
        style={{
          position: "absolute", left: lab[0], top: lab[1], transform: `translate(-50%,-50%) rotate(${angN}deg) translateY(-30px)`,
          fontFamily, fontWeight: 900, fontSize: 30, color: C.accentDeep, WebkitTextStroke: "8px #fff", paintOrder: "stroke fill",
          whiteSpace: "nowrap", opacity: ease(f, L.label[0], L.label[1]) * close,
        }}
      >
        {place.street}
      </div>
    );
  }
  const pw = map.wards.find((w) => w.name === map.pinWard && w.gv) ?? map.wards.find((w) => w.name === map.pinWard);
  const wardPos = pw ? project(centroid(pw), cam) : pin;
  // nhãn mốc: quay về phía giữa khung, tách dọc để không đè nhau
  const pois = map.pois.map((p, n) => {
    const [x, y] = project(p.p, cam);
    return { p, n, x, y, side: (x > pin[0] ? "right" : "left") as "left" | "right", ly: y };
  });
  // nhãn địa chỉ phía trên ghim là vật cản: nhãn mốc nào chạm nó thì đẩy xuống dưới
  const tagY = pin[1] - 140;
  const tagHalf = place.pinLabel.length * 9 + 40;
  for (const q of pois) {
    const w = (q.p.label.length + 10) * 15 + 90;
    const x0 = q.side === "right" ? q.x - 34 - w : q.x + 34;
    if (x0 < pin[0] + tagHalf && x0 + w > pin[0] - tagHalf && Math.abs(q.ly - tagY) < 64) q.ly = Math.max(q.ly, pin[1] + 40);
  }
  for (const side of ["left", "right"]) {
    const g = pois.filter((q) => q.side === side).sort((a, b) => a.ly - b.ly);
    for (let k = 1; k < g.length; k++) if (g[k].ly - g[k - 1].ly < 66) g[k].ly = g[k - 1].ly + 66;
  }
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <ScreenPath pts={map.street} cam={cam} progress={ease(f, L.draw[0], L.draw[1])} color={C.accentDeep} width={9} casing="#FFFFFF" />
      {pois.map((q) => {
        const s0 = L.poi + q.n * 10;
        return <ScreenPath key={q.n} pts={[[[0, 0], q.p.p]]} cam={cam} progress={ease(f, s0, s0 + 14)} color={C.blue} width={5} dash="14 10" />;
      })}
      {label}
      {place.wardLabel ? (
        <Pill x={wardPos[0]} y={wardPos[1] + 120 * cam.z} scale={pop(f, L.ward) * close} size={28} color={C.accentDeep}>
          {place.wardLabel}
        </Pill>
      ) : null}
      {map.near && place.nearLabel
        ? (() => {
            const c = project(map.near.p, cam);
            return (
              <Pill x={c[0] + 44} y={c[1] + 60} anchor="left" scale={pop(f, L.near) * close} size={24} color={C.dim}>
                <Icon name={place.nearIcon as IconName} size={30} />
                {place.nearLabel}
              </Pill>
            );
          })()
        : null}
      {pois.map((q) => {
        const sc = pop(f, L.poi + q.n * 10 + 12);
        return (
          <React.Fragment key={q.n}>
            <div
              style={{
                position: "absolute", left: q.x - 11, top: q.y - 11, width: 22, height: 22, borderRadius: 11, background: C.blue,
                border: "4px solid #fff", transform: `scale(${sc})`,
              }}
            />
            <Pill x={q.x + (q.side === "right" ? -34 : 34)} y={q.ly} anchor={q.side} scale={sc} size={28}>
              <Icon name={q.p.icon as IconName} size={36} />
              {q.p.label} · {km(q.p.km)} km
            </Pill>
          </React.Fragment>
        );
      })}
      {f >= L.pin ? (
        <>
          <PinMark f={f} pin={pin} drop={drop} />
          <Pill x={pin[0]} y={pin[1] - 140 + drop} bg={C.hot} color="#FFFFFF" size={30} scale={pop(f, L.pin + 2)}>
            {place.pinLabel}
          </Pill>
        </>
      ) : null}
      {map.pois.length ? (
        <div
          style={{
            position: "absolute", left: 50, right: 50, top: 1250, textAlign: "right", fontFamily, fontWeight: 600, fontSize: 20,
            color: C.dim, opacity: ease(f, L.foot[0], L.foot[1]),
          }}
        >
          Khoảng cách đường chim bay, ước tính
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const TilesScene: React.FC<SceneP> = ({ f, s, P }) => {
  const o = fadeIO(f, s.start, s.end);
  if (o <= 0) return null;
  const items = s.items ?? [];
  const n = items.length;
  const tag = s.lines.some((i) => P.lines[i].who) ? 60 : 0; // chừa chỗ cho nhãn tên người nói
  const tones = [C.blue, C.green, C.hot, C.accent, C.purple, C.pink];
  if (s.layout === "grid") {
    const rowsN = Math.ceil(n / 2);
    const h = rowsN === 1 ? 740 : (780 - tag - 40 * (rowsN - 1)) / rowsN;
    return (
      <AbsoluteFill style={{ opacity: o }}>
        {items.map((it, k) => (
          <Tile key={k} icon={it.icon} text={it.text} s={pop(f, it.at, 10)} x={k % 2 ? 560 : 60} y={470 + Math.floor(k / 2) * (h + 40)} w={460} h={h}
            iconSize={rowsN === 1 ? 300 : rowsN === 2 ? 170 : 110} tone={tone(it.tone, tones[k % tones.length])} />
        ))}
      </AbsoluteFill>
    );
  }
  const h = n <= 3 ? 245 : (830 - tag - 30 * (n - 1)) / n;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {items.map((it, k) => (
        <Tile key={k} icon={it.icon} text={it.text} s={pop(f, it.at, 10)} x={70} y={450 + k * (h + 30)} w={940} h={h}
          iconSize={Math.min(170, h - 60)} tone={tone(it.tone, tones[k % tones.length])} row />
      ))}
    </AbsoluteFill>
  );
};

const CostScene: React.FC<SceneP> = ({ f, s }) => {
  const o = fadeIO(f, s.start, s.end);
  if (o <= 0) return null;
  const rows = s.rows ?? [];
  const rh = rows.length <= 3 ? 150 : 118;
  const fp = s.badge ? pop(f, s.badge.at, 10) : 0;
  return (
    <AbsoluteFill style={{ opacity: o, fontFamily }}>
      <div
        style={{
          position: "absolute", left: 70, top: 440, width: 940, padding: "24px 36px", boxSizing: "border-box", borderRadius: 32,
          background: "#FFFFFF", boxShadow: "0 16px 40px rgba(0,0,0,0.14)",
        }}
      >
        {rows.map((r, k) => {
          const sp = pop(f, r.at, 9);
          return (
            <div
              key={k}
              style={{
                display: "flex", alignItems: "center", gap: 26, height: rh, borderBottom: k < rows.length - 1 ? "3px dashed #E2E5EA" : "none",
                opacity: vis(sp), transform: `translateX(${(1 - sp) * 80}px)`,
              }}
            >
              <Icon name={r.icon} size={rh * 0.6} />
              <div style={{ fontWeight: 800, fontSize: 44, color: C.dim, flex: 1 }}>{r.name}</div>
              <div style={{ fontWeight: 900, fontSize: 62, color: C.ink }}>{r.price}</div>
              <div style={{ fontWeight: 700, fontSize: 32, color: C.dim, width: 130 }}>{r.unit ?? ""}</div>
            </div>
          );
        })}
      </div>
      {s.badge ? (
        <div
          style={{
            position: "absolute", left: 540, top: 440 + 48 + rows.length * rh + 130, transform: `translate(-50%,-50%) rotate(-4deg) scale(${fp})`,
            display: "flex", alignItems: "center", gap: 24, padding: "22px 44px", borderRadius: 30, background: C.hot, color: "#fff",
            fontWeight: 900, fontSize: 66, whiteSpace: "nowrap", boxShadow: "0 18px 40px rgba(232,69,60,0.4)",
          }}
        >
          <div style={{ background: "#fff", borderRadius: 20, padding: 6 }}>
            <Icon name={s.badge.icon ?? "check"} size={100} />
          </div>
          {s.badge.text}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

const EndScene: React.FC<SceneP> = ({ f, s, P, cam }) => {
  const o = fadeIO(f, s.start, P.totalFrames + 20);
  if (o <= 0) return null;
  const last = s.lastLine ?? s.start;
  const photoO = s.photo && last - 4 > s.start + 8 ? interpolate(f, [s.start, s.start + 8, last - 4, last + 6], [0, 1, 1, 0], clamp) : 0;
  const pin = project([0, 0], cam);
  const cs = pop(f, last + 4, 12);
  const cta = s.cta;
  return (
    <AbsoluteFill style={{ opacity: o, fontFamily }}>
      {s.photo ? (
        <Photo src={s.photo} x={90} y={420} w={900} h={850} pos={s.pos ?? "50% 50%"} zoom={1 + 0.06 * ease(f, s.start, last)} style={{ opacity: photoO }} />
      ) : null}
      {photoO < 1 ? <PinMark f={f} pin={pin} opacity={1 - photoO} /> : null}
      {cta ? (
        <div
          style={{
            position: "absolute", left: 70, right: 70, top: 860, padding: "34px 40px", borderRadius: 34, background: "#FFFFFF",
            boxShadow: "0 20px 50px rgba(0,0,0,0.2)", transform: `scale(${cs})`, display: "flex", flexDirection: "column", gap: 18,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
            <Icon name={cta.icon ?? "chat"} size={110} />
            <div>
              <div style={{ fontWeight: 900, fontSize: 64, color: C.ink, lineHeight: 1 }}>{cta.title}</div>
              {cta.sub ? <div style={{ fontWeight: 700, fontSize: 34, color: C.dim, marginTop: 8 }}>{cta.sub}</div> : null}
            </div>
          </div>
          {cta.address ? (
            <div style={{ display: "flex", alignItems: "center", gap: 14, background: "#FFF4DA", borderRadius: 18, padding: "14px 18px" }}>
              <Icon name="pin" size={44} />
              <div style={{ fontWeight: 800, fontSize: 33, color: C.ink }}>{cta.address}</div>
            </div>
          ) : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// a 3D clip (area3d tour / city3d block map) rendered by make.py into public/clipN.mp4, silent
const Clip3DScene: React.FC<SceneP> = ({ f, s }) => {
  if (!s.clip || f < s.start - 2 || f > s.end + 10) return null;
  // the first section is the thumbnail: no fade-in on frame 0
  const o = s.start === 0 ? interpolate(f, [s.end, s.end + 10], [1, 0], clamp) : interpolate(f, [s.start, s.start + 8, s.end, s.end + 10], [0, 1, 1, 0], clamp);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <Sequence from={s.start} durationInFrames={s.end - s.start + 10} layout="none">
        <OffthreadVideo src={staticFile(s.clip)} muted style={{ width: 1080, height: 1920 }} />
      </Sequence>
      {s.stamp ? <Stamp f={f} at={s.stamp.at} text={s.stamp.text} color={tone(s.stamp.color, C.hot)} x={540} y={1150} rot={-5} /> : null}
    </AbsoluteFill>
  );
};

export const Soundtrack: React.FC<{ P: ListingProps }> = ({ P }) => (
  <>
    <Audio
      src={staticFile("audio/music.wav")}
      loop
      loopVolumeCurveBehavior="extend"
      volume={(af) => 0.16 * interpolate(af, [0, 15, P.totalFrames - 40, P.totalFrames - 1], [0, 1, 1, 0], clamp)
        * (P.lines.some((l) => l.pause && af >= l.from + l.dur - 2 && af < l.from + l.dur + l.pause * 30) ? 0 : 1)}
    />
    {P.sfx.map(([name, from, v], i) => (
      <Sequence key={i} from={from} durationInFrames={60} layout="none">
        <Audio src={staticFile(`audio/${name}.wav`)} volume={v} />
      </Sequence>
    ))}
    {P.lines.map((s) => (
      <Sequence key={s.id} from={s.from} durationInFrames={s.dur + 4} layout="none">
        <Audio src={staticFile(s.audio)} />
      </Sequence>
    ))}
  </>
);

// ---------- ráp ----------
const DIMMED = new Set(["chat", "hook", "photo", "tiles", "costs"]);
const dimFor = (P: ListingProps, g: number) => {
  if (g < 6) return 0;
  const s = P.sections.find((x) => g >= x.start && g < x.end) ?? P.sections[P.sections.length - 1];
  if (s.kind === "end") return g >= (s.lastLine ?? s.start) ? 0.25 : s.photo ? 0.75 : 0.25;
  return DIMMED.has(s.kind) ? 0.72 : 0;
};

const SCENES: Record<Section["kind"], React.FC<SceneP>> = {
  chat: ChatScene,
  drama: ChatScene,
  hook: HookScene,
  area: AreaOverlay,
  photo: PhotoScene,
  location: LocationOverlay,
  tiles: TilesScene,
  costs: CostScene,
  end: EndScene,
  area3d: Clip3DScene,
  city3d: Clip3DScene,
};

export const Listing: React.FC<ListingProps> = (P) => {
  const f = useCurrentFrame();
  if (!P.lines) {
    return <AbsoluteFill style={{ background: C.land, fontFamily, fontSize: 40, padding: 80 }}>Chạy python make.py build &lt;slug&gt;</AbsoluteFill>;
  }
  if (P.style === "duo") return <Duo {...P} />;
  const cam = camAt(P.cams, f);
  let dim = 0;
  for (let k = 0; k < 10; k++) dim += dimFor(P, f - k) / 10;
  const L = P.loc;
  const outline = ease(f, 4, 40);
  const tint = P.tint ? fadeIO(f, P.tint.from, P.tint.to, 12) : 0;
  const hi = L ? ease(f, L.hiFrom[0], L.hiFrom[1]) * (1 - ease(f, L.hiTo, L.hiEnd)) : 0;
  return (
    <AbsoluteFill style={{ background: C.land }}>
      {P.map ? <BaseMap map={P.map} cam={cam} outline={outline} tint={tint} hi={hi} dim={dim} /> : null}
      {P.sections.map((s, i) => {
        const Scene = SCENES[s.kind];
        return Scene ? <Scene key={i} f={f} s={s} P={P} cam={cam} /> : null;
      })}
      <Header f={f} sections={P.sections} />
      {P.sections.map((s, i) =>
        s.chips?.length ? (
          <ChipCard key={i} f={f} from={Math.max(s.start, Math.min(...s.chips.map((x) => x.at)) - 8)} to={s.end} chips={s.chips} tone={tone(s.tone)} />
        ) : null,
      )}
      <Captions scenes={P.lines} />
      {P.map ? (
        <div style={{ position: "absolute", right: 24, bottom: 14, fontFamily, fontSize: 18, color: "rgba(21,23,28,0.45)" }}>
          © OpenStreetMap contributors
        </div>
      ) : null}
      <Soundtrack P={P} />
    </AbsoluteFill>
  );
};
