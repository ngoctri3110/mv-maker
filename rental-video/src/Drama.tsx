import React from "react";
import { AbsoluteFill, interpolate, random } from "remotion";
import { CharId, Chibi, Mood, POSES } from "./Chibi";
import { clamp, fontFamily } from "./theme";
import { ease, ListingProps, pop, Section } from "./Video";

// Drama kit of the duo style: split-screen close-ups, the frozen silence, the complaint counter, the hallway.

export const lineIndex = (P: ListingProps, f: number) => {
  let i = 0;
  while (i < P.lines.length - 1 && f >= P.lines[i + 1].from - 5) i++;
  return i;
};
const SEED: Record<CharId, number> = { khach: 12, ban: 37, vy: 61, than: 44 };

// what a face does at frame f: shared by the actors on stage and the close-ups
export const faceState = (P: ListingProps, f: number, who: string, char: CharId) => {
  const i = lineIndex(P, f);
  const line = P.lines[i];
  const k = f - line.from;
  const talk = line.who === who;
  const speaking = talk && k >= 0 && k < line.dur;
  const dig = (n: number) => Number(line.mouth?.[n] ?? 0);
  const act = talk ? line : line.others?.[who] ?? line.other;
  return {
    i, line, k, talk, speaking, act, seed: SEED[char], mood: (act?.mood ?? "smile") as Mood,
    // two-frame smoothing keeps the lips readable instead of flickering
    mouth: speaking ? (dig(k - 1) + 2 * dig(k) + dig(k + 1)) / 36 : 0,
    blink: (f + SEED[char]) % 97 < 4 ? 1 : 0, // straight to closed: a half-shut eye reads as a scowl
  };
};

const Lines: React.FC<{ f: number; color: string; x: number; y: number }> = ({ f, color, x, y }) => {
  const g = Math.floor(f / 3); // redrawn on threes, like hand-inked manga lines
  return (
    <svg viewBox="0 0 900 540" width={900} height={540} style={{ position: "absolute", inset: 0 }}>
      {Array.from({ length: 46 }, (_, i) => {
        const a = (i / 46) * Math.PI * 2 + random(`a${g}${i}`) * 0.1;
        const r = 190 + random(`r${g}${i}`) * 110;
        const w = 0.012 + random(`w${g}${i}`) * 0.022;
        const p = (rad: number, an: number) => `${x + Math.cos(an) * rad} ${y + Math.sin(an) * rad}`;
        return <path key={i} d={`M${p(r, a)} L${p(1100, a - w)} L${p(1100, a + w)}Z`} fill={color} />;
      })}
    </svg>
  );
};

const LOOKS = {
  duel: { left: "#F0554F", right: "#5B3FA8", ink: ["#C5332F", "#432B86"] },
  sad: { left: "#6C8FC4", right: "#4B6BA6", ink: ["#5D80B6", "#3F5E98"] },
};

export const Split: React.FC<{ P: ListingProps; s: Section; f: number; y: number }> = ({ P, s, f, y }) => {
  if (f < s.start || f > s.end + 6) return null;
  const cast = P.cast ?? {};
  const names = Object.keys(cast);
  const sides = [names.find((n) => cast[n].side === "left"), names.find((n) => cast[n].side === "right")];
  const sad = s.look === "sad";
  const L = LOOKS[sad ? "sad" : "duel"];
  const inP = ease(f, s.start, s.start + 10);
  const out = interpolate(f, [s.end - 2, s.end + 6], [1, 0], clamp);
  const warm = sad && s.warm ? ease(f, s.warm, s.warm + 16) : 0;
  const emblem = pop(f, s.start + 10, 10);
  const quiet = P.lines.find((l) => l.pause && f >= l.from + l.dur && f < l.from + l.dur + l.pause * 30);
  return (
    <div style={{ position: "absolute", left: 90, top: y, width: 900, height: 540, borderRadius: 30, overflow: "hidden", border: "9px solid #fff", boxSizing: "border-box", boxShadow: "0 18px 44px rgba(20,32,46,0.28)", opacity: out * inP, background: "#14202E" }}>
      {sides.map((who, k) => {
        if (!who) return null;
        const a = faceState(P, f, who, cast[who].char);
        const other = a.line.who !== who && sides.includes(a.line.who);
        const x = k ? 672 : 222;
        const push = quiet ? (f - a.line.from - a.line.dur) * 0.004 : 0;
        const z = (a.talk ? 1.08 : other ? 0.95 : 1) + push;
        const shake = a.speaking && !sad ? Math.sin(f * 1.8) * 7 * a.mouth : 0;
        return (
          <div key={who} style={{ position: "absolute", inset: 0, clipPath: k ? "polygon(57% 0, 100% 0, 100% 100%, 45% 100%)" : "polygon(0 0, 55.6% 0, 43.6% 100%, 0 100%)", transform: `translateX(${(1 - inP) * (k ? 600 : -600)}px)` }}>
            <div style={{ position: "absolute", inset: 0, background: k ? L.right : L.left }} />
            {sad ? null : <Lines f={quiet ? 0 : f} color={L.ink[k]} x={x} y={270} />}
            {warm ? <div style={{ position: "absolute", inset: 0, background: k ? "#FFB05C" : "#FF9AA8", opacity: warm }} /> : null}
            <div style={{ position: "absolute", left: x - 300 + shake, top: -76, width: 600, height: 945, transform: `scale(${z})`, transformOrigin: "50% 36%" }}>
              <Chibi who={cast[who].char} uid={`c${k}`} flip={k === 1} mood={a.mood} arms={POSES.idle} mouth={a.mouth} blink={a.mood === "happy" ? 0 : a.blink} look={k ? -3 : 3} tilt={(k ? -1 : 1) * (sad ? 3 : 4) + (a.speaking ? Math.sin(f / 5) * 2 : 0)} sway={Math.sin(f / 15) * 2} />
            </div>
            {other && !warm ? <div style={{ position: "absolute", inset: 0, background: "rgba(16,16,40,0.2)" }} /> : null}
          </div>
        );
      })}
      {sad ? Array.from({ length: 34 }, (_, i) => {
        const yy = ((f * (15 + random(`v${i}`) * 9) + random(`y${i}`) * 900) % 700) - 90;
        return <div key={i} style={{ position: "absolute", left: random(`x${i}`) * 940 - yy * 0.12, top: yy, width: 4, height: 56, borderRadius: 3, background: "rgba(225,240,255,0.5)", transform: "rotate(7deg)", opacity: 1 - warm }} />;
      }) : null}
      <svg viewBox="-60 -60 120 120" width={190} height={190} style={{ position: "absolute", left: 351, top: 172, transform: `scale(${emblem * (1 + 0.05 * Math.sin(f / 4))}) rotate(${sad ? Math.sin(f / 9) * 4 : -8}deg)` }}>
        {sad ? (
          <g stroke="#fff" strokeWidth={5} strokeLinejoin="round" fill={warm > 0.5 ? "#FF5C7F" : "#7F8FB8"}>
            <path d="M0 46 C-46 16 -50 -14 -34 -28 C-20 -40 -4 -30 0 -16 L-9 0 L8 14 Z" transform={`translate(${-7 * (1 - warm)} 0) rotate(${-9 * (1 - warm)})`} />
            <path d="M0 46 C46 16 50 -14 34 -28 C20 -40 4 -30 0 -16 L-9 0 L8 14 Z" transform={`translate(${7 * (1 - warm)} 0) rotate(${9 * (1 - warm)})`} />
          </g>
        ) : (
          <g>
            <path d="M0 -58 L13 -32 L42 -42 L34 -13 L58 0 L34 13 L42 42 L13 32 L0 58 L-13 32 L-42 42 L-34 13 L-58 0 L-34 -13 L-42 -42 L-13 -32Z" fill="#FFD23F" stroke="#fff" strokeWidth={4} />
            <text y={14} textAnchor="middle" fontFamily={fontFamily} fontWeight={900} fontSize={40} fill="#14202E">VS</text>
          </g>
        )}
      </svg>
    </div>
  );
};

// the whole picture freezes and drains of colour while the music is off
export const Silence: React.FC<{ P: ListingProps; f: number }> = ({ P, f }) => {
  const l = P.lines.find((x) => x.pause && f >= x.from + x.dur && f < x.from + x.dur + x.pause * 30);
  if (!l) return null;
  const t = f - l.from - l.dur;
  const n = (l.pause ?? 0) * 30;
  const o = interpolate(t, [0, 5, n - 3, n], [0, 1, 1, 0], clamp);
  return (
    <AbsoluteFill style={{ backdropFilter: `grayscale(${o})`, background: `radial-gradient(circle at 50% 36%, rgba(0,0,0,0) 30%, rgba(8,8,24,${0.62 * o}) 100%)` }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: 985, textAlign: "center", fontFamily, fontWeight: 900, fontSize: 150, lineHeight: 1, letterSpacing: 18, color: "#fff", WebkitTextStroke: "16px #14202E", paintOrder: "stroke fill" }}>
        {".".repeat(Math.min(3, 1 + Math.floor(t / 10)))}
      </div>
    </AbsoluteFill>
  );
};

// "Bạn thân chê ×3": goes up on every line with `count`
export const Counter: React.FC<{ P: ListingProps; f: number; y: number }> = ({ P, f, y }) => {
  const hits = P.lines.filter((l) => l.count && f >= l.from + 4);
  const cur = P.sections.find((s) => f >= s.start && f < s.end);
  if (!hits.length || !P.counter || !cur || cur.kind !== "photo" || P.sections.some((s) => s.kind === "drama" && s.end <= f) || (cur.reveal?.type === "door" && f < cur.reveal.at + 26)) return null;
  const last = hits[hits.length - 1];
  const t = f - last.from - 4;
  const p = interpolate(t, [0, 7], [hits.length > 1 ? 1.7 : 0, 1], clamp);
  return (
    <div style={{ position: "absolute", right: 62, top: y - 34, display: "flex", alignItems: "center", gap: 14, padding: "10px 14px 10px 26px", borderRadius: 40, background: "#F0554F", border: "6px solid #fff", boxShadow: "0 10px 26px rgba(20,32,46,0.3)", fontFamily, fontWeight: 900, fontSize: 32, color: "#fff", transform: `rotate(${4 + Math.sin(t * 1.5) * 5 * Math.max(0, 1 - t / 14)}deg)` }}>
      {P.counter}
      <div style={{ minWidth: 62, height: 62, borderRadius: 31, background: "#FFD23F", color: "#14202E", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 42, transform: `scale(${p})` }}>{hits.length}</div>
    </div>
  );
};

// outside the flat: wall, floor and a lamp behind the shut door
export const Hallway: React.FC<{ f: number; until: number }> = ({ f, until }) => {
  if (f > until + 20) return null;
  return (
    <AbsoluteFill style={{ opacity: interpolate(f, [until, until + 20], [1, 0], clamp), background: "linear-gradient(#EFE0CB, #E3CFB4)" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1226, bottom: 0, background: "linear-gradient(#B98458, #D9B48C 30%, #EAD7BD)" }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 1204, height: 24, background: "#8C5A36" }} />
      <div style={{ position: "absolute", left: 140, right: 140, top: 1234, height: 84, borderRadius: 14, background: "#7C8F6B", border: "6px solid #66785A" }} />
      <div style={{ position: "absolute", left: 40, top: 240, width: 1000, height: 900, background: "radial-gradient(rgba(255,244,205,0.95), rgba(255,244,205,0) 65%)" }} />
    </AbsoluteFill>
  );
};
