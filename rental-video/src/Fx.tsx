import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, random, staticFile } from "remotion";
import { clamp, fontFamily } from "./theme";

// Effects of the duo style. All of them are pure functions of the frame, seeded with remotion's random().
export type FxEvent = { type: "confetti" | "sparkle" | "hearts" | "rays" | "petals" | "coins" | "shake" | "flash" | "dun"; at: number; x?: number; y?: number };
export type Reveal = { type: "whip" | "iris" | "flip" | "zoom" | "door" | "flash"; at: number };
const PAL = ["#FFCB57", "#4FE39A", "#FF7D9C", "#6FB4FF", "#B79BEB", "#FF8A5C"];
const out3 = Easing.out(Easing.cubic);
const tw = (f: number, a: number, b: number, e: (n: number) => number = out3) => interpolate(f, [a, b], [0, 1], { ...clamp, easing: e });

const Star: React.FC<{ s: number; c: string }> = ({ s, c }) => (
  <svg width={s} height={s} viewBox="-10 -10 20 20" style={{ display: "block" }}><path d="M0 -10 Q1.6 -1.6 10 0 Q1.6 1.6 0 10 Q-1.6 1.6 -10 0 Q-1.6 -1.6 0 -10Z" fill={c} /></svg>
);
export const Heart: React.FC<{ s: number; c?: string }> = ({ s, c = "#FF5C7F" }) => (
  <svg width={s} height={s} viewBox="0 0 24 24" style={{ display: "block" }}><path d="M12 21 C2 14 1 8 4 5 C7 2 11 4 12 7 C13 4 17 2 20 5 C23 8 22 14 12 21Z" fill={c} stroke="#fff" strokeWidth={1.6} /></svg>
);

export const Rays: React.FC<{ f: number; x: number; y: number; r: number; color?: string; o?: number }> = ({ f, x, y, r, color = "#FFE08A", o = 1 }) => (
  <svg width={r * 2} height={r * 2} viewBox="-100 -100 200 200" style={{ position: "absolute", left: x - r, top: y - r, opacity: o, transform: `rotate(${f * 0.9}deg)` }}>
    <defs><radialGradient id={`ry${x}${y}`} gradientUnits="userSpaceOnUse" cx={0} cy={0} r={100}><stop offset="0" stopColor={color} /><stop offset="1" stopColor={color} stopOpacity={0} /></radialGradient></defs>
    {Array.from({ length: 14 }, (_, k) => <path key={k} d="M0 0 L-9 -100 L9 -100Z" transform={`rotate(${(k * 360) / 14})`} fill={`url(#ry${x}${y})`} />)}
  </svg>
);

const Burst: React.FC<{ e: FxEvent; f: number; k: number }> = ({ e, f, k }) => {
  const t = f - e.at;
  const x = e.x ?? 540, y = e.y ?? 740;
  if (t < 0) return null;
  if (e.type === "flash") return t < 16 ? <AbsoluteFill style={{ background: "#FFFDF2", opacity: interpolate(t, [0, 3, 16], [0, 0.95, 0], clamp) }} /> : null;
  if (e.type === "rays") return t < 75 ? <Rays f={f} x={x} y={y} r={900} o={interpolate(t, [0, 10, 50, 75], [0, 0.75, 0.6, 0], clamp)} /> : null;
  if (e.type === "sparkle") {
    if (t > 34) return null;
    return <>{Array.from({ length: 16 }, (_, i) => {
      const a = (i / 16) * Math.PI * 2 + random(`s${k}${i}`) * 0.4;
      const d = (110 + random(`d${k}${i}`) * 260) * tw(t, 0, 26);
      const s = 24 + random(`z${k}${i}`) * 44;
      return <div key={i} style={{ position: "absolute", left: x + Math.cos(a) * d - s / 2, top: y + Math.sin(a) * d * 0.8 - s / 2, opacity: interpolate(t, [0, 3, 18, 34], [0, 1, 1, 0], clamp), transform: `rotate(${t * 5}deg) scale(${1 - t / 60})` }}><Star s={s} c={["#FFCB57", "#FFFFFF", "#4FE39A"][i % 3]} /></div>;
    })}</>;
  }
  if (e.type === "hearts" || e.type === "petals") {
    const life = e.type === "hearts" ? 60 : 120;
    if (t > life + 40) return null;
    return <>{Array.from({ length: e.type === "hearts" ? 14 : 22 }, (_, i) => {
      const q = (t - random(`b${k}${i}`) * 36) / life;
      if (q <= 0 || q >= 1) return null;
      const s = 26 + random(`z${k}${i}`) * 34;
      if (e.type === "hearts")
        return <div key={i} style={{ position: "absolute", left: x + (random(`x${k}${i}`) - 0.5) * 260 + Math.sin(q * 7 + i) * 26, top: y - q * 520, opacity: Math.min(1, (1 - q) * 2.5), transform: `scale(${Math.min(1, q * 6)}) rotate(${Math.sin(q * 6 + i) * 16}deg)` }}><Heart s={s} c={["#FF5C7F", "#FF8FA6", "#FF6F61"][i % 3]} /></div>;
      return <div key={i} style={{ position: "absolute", left: random(`x${k}${i}`) * 1200 - 160 + q * 200 + Math.sin(q * 9 + i) * 34, top: 330 + q * 1050, width: s, height: s * 0.62, borderRadius: "80% 10% 80% 10%", background: ["#7CD7A0", "#A9E4B8", "#FFC3D2"][i % 3], opacity: Math.min(0.95, (1 - q) * 3), transform: `rotate(${q * 420 + i * 40}deg)` }} />;
    })}</>;
  }
  if (e.type === "confetti" || e.type === "coins") {
    if (t > 110) return null;
    const coin = e.type === "coins";
    return <>{Array.from({ length: coin ? 18 : 90 }, (_, i) => {
      // two cannons from the lower corners for confetti, one fountain for coins
      const left = i % 2 === 0;
      const sx = coin ? x : left ? -20 : 1100;
      const sy = coin ? y : 1250;
      const vx = coin ? (random(`v${k}${i}`) - 0.5) * 22 : (left ? 1 : -1) * (5 + random(`v${k}${i}`) * 24);
      const vy = coin ? -(14 + random(`w${k}${i}`) * 14) : -(24 + random(`w${k}${i}`) * 26);
      const drag = (1 - Math.pow(0.955, t)) / 0.045;
      const px = sx + vx * drag, py = sy + vy * drag + (coin ? 0.5 : 0.17) * t * t;
      if (py > 1500 && coin) return null;
      const w = 14 + random(`z${k}${i}`) * 16;
      return coin
        ? <div key={i} style={{ position: "absolute", left: px, top: py, width: 44, height: 44, borderRadius: 22, background: "#FFCB57", border: "5px solid #E9A21B", boxSizing: "border-box", transform: `scaleX(${Math.cos(t * 0.4 + i)})`, fontFamily, opacity: interpolate(t, [0, 2, 50, 70], [0, 1, 1, 0], clamp) }} />
        : <div key={i} style={{ position: "absolute", left: px, top: py, width: w, height: i % 3 ? w * 1.7 : w, borderRadius: i % 3 ? 3 : w, background: PAL[i % PAL.length], opacity: interpolate(t, [0, 2, 80, 110], [0, 1, 1, 0], clamp), transform: `rotate(${t * (6 + (i % 7)) + i * 30}deg) scaleY(${Math.cos(t * 0.25 + i)})` }} />;
    })}</>;
  }
  return null;
};

export const FxLayer: React.FC<{ fx: FxEvent[]; f: number; back?: boolean }> = ({ fx, f, back }) => (
  <AbsoluteFill style={{ overflow: "hidden" }}>
    {fx.map((e, k) => ((e.type === "rays") === !!back ? <Burst key={k} e={e} f={f} k={k} /> : null))}
  </AbsoluteFill>
);

// decaying camera shake
export const shakeAt = (fx: FxEvent[], f: number) => {
  let x = 0, y = 0;
  for (const e of fx) {
    const t = f - e.at;
    if (e.type !== "shake" || t < 0 || t > 12) continue;
    const a = 15 * Math.pow(1 - t / 12, 2);
    x += Math.sin(t * 2.6) * a; y += Math.cos(t * 3.3) * a;
  }
  return `translate(${x}px, ${y}px)`;
};

// slow floating lights behind everything
export const Bokeh: React.FC<{ f: number }> = ({ f }) => (
  <AbsoluteFill style={{ overflow: "hidden" }}>
    {Array.from({ length: 16 }, (_, i) => {
      const s = 26 + random(`bs${i}`) * 90;
      const y = 1920 - ((f * (0.6 + random(`bv${i}`) * 1.2) + random(`by${i}`) * 2000) % 2100);
      return <div key={i} style={{ position: "absolute", left: random(`bx${i}`) * 1080 - s / 2 + Math.sin(f / 50 + i) * 24, top: y, width: s, height: s, borderRadius: s, background: ["#FFE3A1", "#C9F2DA", "#FFFFFF", "#E3D8FA"][i % 4], opacity: 0.4 }} />;
    })}
  </AbsoluteFill>
);

// how the content card of a section arrives
export const revealStyle = (r: Reveal | undefined, f: number): React.CSSProperties => {
  if (!r || r.type === "door") return {};
  const t = f - r.at;
  if (t >= 20) return {};
  const p = tw(t, 0, 16);
  if (r.type === "whip") return { transform: `translateX(${(1 - p) * 1050}px) skewX(${(1 - p) * -14}deg)`, filter: p < 0.9 ? `blur(${(1 - p) * 14}px)` : undefined };
  if (r.type === "iris") return { clipPath: `circle(${p * 900}px at 540px 740px)` };
  if (r.type === "flip") return { transform: `perspective(1800px) rotateY(${(1 - p) * -95}deg)`, transformOrigin: "540px 740px" };
  if (r.type === "zoom") return { transform: `scale(${1 + (1 - p) * 0.9})`, transformOrigin: "540px 740px", filter: p < 0.9 ? `blur(${(1 - p) * 16}px)` : undefined };
  return { transform: `scale(${1.25 - 0.25 * p})`, transformOrigin: "540px 740px" };
};

// double door over the content card: rattles while shut, swings open at `at`
export const Doors: React.FC<{ f: number; from: number; at: number; x: number; y: number; w: number; h: number; label?: string }> = ({ f, from, at, x, y, w, h, label }) => {
  if (f < from || f > at + 40) return null;
  const p = tw(f, at, at + 26, Easing.inOut(Easing.cubic));
  const near = interpolate(f, [at - 26, at], [0, 1], clamp);
  const jig = f < at ? Math.sin(f * 1.9) * 3.5 * near : 0;
  const glow = f < at ? 0.35 + 0.65 * near : 1;
  const leaf = (left: boolean) => (
    <div
      style={{
        position: "absolute", [left ? "left" : "right"]: 0, top: 0, width: w / 2, height: h, transformOrigin: left ? "0 50%" : "100% 50%", boxSizing: "border-box",
        transform: `rotateY(${(left ? -1 : 1) * (p * 108 + near * 3)}deg)`, background: "linear-gradient(90deg, #A8562F, #C06A3C 45%, #A24F2A)", border: "10px solid #7A3719",
        borderRadius: left ? "24px 0 0 24px" : "0 24px 24px 0", backfaceVisibility: "visible",
      }}
    >
      {[0.07, 0.54].map((t) => (
        <div key={t} style={{ position: "absolute", left: 52, right: 52, top: `${t * 100}%`, height: "38%", borderRadius: 14, border: "7px solid #8A4220", background: "linear-gradient(160deg, #B9653A, #D07C4B)", boxShadow: "inset 0 6px 14px rgba(70,25,5,0.4)" }} />
      ))}
      <div style={{ position: "absolute", [left ? "right" : "left"]: 14, top: "46%", width: 24, height: 80, borderRadius: 14, background: "linear-gradient(#FFE59A, #E2A32B)", border: "4px solid #8A5A12" }} />
    </div>
  );
  return (
    <div style={{ position: "absolute", left: x + jig, top: y, width: w, height: h, opacity: tw(f, from, from + 6) * interpolate(f, [at + 28, at + 40], [1, 0], clamp) }}>
      {/* until the leaves move, a plain warm light stands behind them, so nothing of the room leaks out */}
      <div style={{ position: "absolute", inset: 4, borderRadius: 26, background: "radial-gradient(#FFFFFF, #FFE9A8 60%, #FFD36B)", opacity: interpolate(f, [at + 4, at + 24], [1, 0], clamp) }} />
      <div style={{ position: "absolute", inset: 0, perspective: 1500 }}>{leaf(true)}{leaf(false)}</div>
      {f < at + 8 ? <div style={{ position: "absolute", left: w / 2 - 5, top: 14, width: 10, height: h - 28, background: "#FFF6CF", boxShadow: `0 0 ${50 * glow}px ${22 * glow}px rgba(255,226,140,0.95)`, opacity: glow * interpolate(f, [at, at + 8], [1, 0], clamp) }} /> : null}
      {label ? <div style={{ position: "absolute", left: 0, right: 0, top: 70, display: "flex", justifyContent: "center", opacity: interpolate(f, [at - 2, at + 5], [1, 0], clamp) }}><div style={{ padding: "12px 34px", borderRadius: 18, background: "#fff", border: "6px solid #E2A32B", fontFamily, fontWeight: 900, fontSize: 42, color: "#14202E", transform: `rotate(${Math.sin(f / 5) * 2.5}deg)` }}>{label}</div></div> : null}
    </div>
  );
};

// a photo that is still a secret
export const Locked: React.FC<{ src: string; f: number; at: number; x: number; y: number; w: number; h: number; label: string; style?: React.CSSProperties }> = ({ src, f, at, x, y, w, h, label, style }) => {
  const t = f - at;
  const beat = 1 + 0.05 * Math.sin(t / 4);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, boxSizing: "border-box", borderRadius: 30, overflow: "hidden", border: "9px solid #fff", boxShadow: "0 18px 44px rgba(20,32,46,0.22)", ...style }}>
      <Img src={staticFile(`img/${src}`)} style={{ width: "100%", height: "100%", objectFit: "cover", filter: "blur(34px) saturate(1.3)", transform: "scale(1.2)" }} />
      <div style={{ position: "absolute", inset: 0, background: "rgba(20,32,46,0.34)" }} />
      <div style={{ position: "absolute", top: -200, bottom: -200, width: 130, left: ((t * 22) % 1700) - 300, background: "rgba(255,255,255,0.34)", transform: "rotate(18deg)" }} />
      <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 26, paddingBottom: 60, transform: `scale(${beat})` }}>
        <svg width={150} height={160} viewBox="0 0 60 64" style={{ transform: `rotate(${Math.sin(t / 2.2) * (t % 40 < 14 ? 9 : 0)}deg)` }}>
          <path d="M16 30 V20 a14 14 0 0 1 28 0 V30" fill="none" stroke="#fff" strokeWidth={7} strokeLinecap="round" />
          <rect x={8} y={28} width={44} height={33} rx={9} fill="#FFCB57" stroke="#fff" strokeWidth={3} />
          <circle cx={30} cy={42} r={4.5} fill="#14202E" /><path d="M30 44 V52" stroke="#14202E" strokeWidth={4} strokeLinecap="round" />
        </svg>
        <div style={{ fontFamily, fontWeight: 900, fontSize: 52, color: "#fff", textShadow: "0 4px 16px rgba(0,0,0,0.4)" }}>{label}</div>
      </div>
    </div>
  );
};

// comic emote above a head
export const Emote: React.FC<{ kind: string; t: number; x: number; y: number }> = ({ kind, t, x, y }) => {
  if (t < 0 || t > 46) return null;
  const p = interpolate(t, [0, 8], [0, 1], { ...clamp, easing: Easing.out(Easing.back(3)) });
  const c = kind === "?" ? "#2F7DE1" : "#F0635A";
  return (
    <div style={{ position: "absolute", left: x - 50, top: y - 50 - Math.abs(Math.sin(t / 5)) * 10, width: 100, height: 100, display: "flex", alignItems: "center", justifyContent: "center", opacity: interpolate(t, [36, 46], [1, 0], clamp), transform: `scale(${p}) rotate(${Math.sin(t / 4) * 9}deg)`, fontFamily, fontWeight: 900, fontSize: 104, color: c, WebkitTextStroke: "14px #fff", paintOrder: "stroke fill" }}>
      {kind === "heart" ? <Heart s={84} /> : kind === "star" ? <Star s={96} c="#FFCB57" /> : kind}
    </div>
  );
};
