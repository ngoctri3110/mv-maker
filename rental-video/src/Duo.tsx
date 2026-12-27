import React from "react";
import { AbsoluteFill, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame } from "remotion";
import { Captions } from "./Captions";
import { ArmPts, CharId, Chibi, mixPose, Mood, Pose, POSES } from "./Chibi";
import { Bokeh, Doors, Emote, FxLayer, Locked, Rays, revealStyle, shakeAt } from "./Fx";
import { Counter, faceState, Hallway, Silence, Split } from "./Drama";
import { Icon } from "./Icons";
import { C, clamp, fontFamily } from "./theme";
import { BaseMap, centroid, project } from "./Map";
import { camAt, ease, fadeIO, ListingProps, PhotoScene, pop, Section, Soundtrack, Stamp, tone } from "./Video";

// "duo" look: two chibi characters talk the viewer through the room; one card of content above them,
// pill captions and a step bar below. Chosen with "style": "duo" in listing.json.

const D = { bg: "#F3EEE3", ink: "#14202E", green: "#1C9A62", mint: "#4FE39A", yellow: "#FFCB57" };
const CARD_Y = 402; // top of the content card
const CARD_H = 675;
const FEET = 1412;
// three people: content moves up, the steps go to the very top and the cast stands below the photo
const TRIO = { up: -62, title: 184, steps: 88, feet: 1560, h: 410, caption: 1568 };
const isTrio = (P: ListingProps) => Object.values(P.cast ?? {}).some((c) => c.side === "center");
const shadow = "0 18px 44px rgba(20,32,46,0.18)";

const sectionAt = (P: ListingProps, f: number) => {
  let i = 0;
  while (i < P.sections.length - 1 && f >= P.sections[i + 1].start) i++;
  return i;
};
const isVideo = (s: Section) => s.kind === "area3d" || s.kind === "city3d";

const Backdrop: React.FC<{ P: ListingProps; f: number }> = ({ P, f }) => (
  <AbsoluteFill style={{ background: D.bg }}>
    {P.sections.map((s, i) => {
      const src = s.photo ?? s.photos?.[s.photos.length - 1];
      if (!src || f < s.start - 1 || f > s.end + 10) return null;
      const o = interpolate(f, [s.start, s.start + 10, s.end, s.end + 10], [i ? 0 : 1, 1, 1, 0], clamp);
      return <Img key={i} src={staticFile(`bg/${src.replace(/\.[^.]+$/, "")}.jpg`)} style={{ position: "absolute", width: 1080, height: 1920, opacity: o, transform: "scale(1.1)" }} />;
    })}
    <AbsoluteFill style={{ background: "linear-gradient(rgba(247,243,234,0.86), rgba(247,243,234,0.62) 45%, rgba(247,243,234,0.86))" }} />
  </AbsoluteFill>
);

const Title: React.FC<{ P: ListingProps; f: number }> = ({ P, f }) => {
  const i = sectionAt(P, f);
  const s = P.sections[i];
  const words = s.title.split(" ");
  // words of `accent` are green
  const at = s.accent ? s.title.slice(0, s.title.indexOf(s.accent)).split(" ").length - 1 : -1;
  const len = s.accent ? s.accent.split(" ").length : 0;
  const p0 = i === 0 ? 1 : ease(f, s.start, s.start + 8);
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: isTrio(P) ? TRIO.title : 216, display: "flex", flexDirection: "column", alignItems: "center", fontFamily }}>
      <div style={{ textAlign: "center" }}>
        <div style={{ fontWeight: 800, fontSize: 29, letterSpacing: 3, color: D.green, opacity: p0 }}>{s.kicker}</div>
        <div style={{ marginTop: 6, display: "flex", justifyContent: "center", gap: 16, fontWeight: 900, fontSize: 68, lineHeight: 1.15, letterSpacing: -1, whiteSpace: "nowrap" }}>
          {words.map((w, k) => {
            const p = i === 0 ? 1 : ease(f, s.start + 2 + k * 3, s.start + 12 + k * 3);
            return (
              <span key={k} style={{ color: k >= at && k < at + len ? D.green : D.ink, opacity: p, transform: `translateY(${(1 - p) * 22}px)` }}>
                {w}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
};

const Card: React.FC<{ src: string; x: number; y: number; w: number; h?: number; style?: React.CSSProperties }> = ({ src, x, y, w, h, style }) => (
  <div style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 30, overflow: "hidden", border: "9px solid #fff", boxSizing: "border-box", boxShadow: shadow, ...style }}>
    <Img src={staticFile(`img/${src}`)} style={{ width: "100%", height: h ? "100%" : undefined, objectFit: "cover", display: "block" }} />
  </div>
);

const Hook: React.FC<{ s: Section; f: number }> = ({ s, f }) => {
  const o = interpolate(f, [s.end - 6, s.end], [1, 0], clamp);
  if (o <= 0) return null;
  const ph = s.photos ?? [];
  const gap = (s.end - s.start - 12) / Math.max(1, ph.length);
  const rot = [-2.5, 2.5, -1.5, 2, 0];
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {ph.map((src, k) => {
        const p = k === 0 ? 1 : ease(f, k * gap, k * gap + 9);
        return p > 0 ? <Card key={k} src={src} x={90 + (1 - p) * 900} y={CARD_Y} w={900} style={{ transform: `rotate(${rot[k % 5] + (1 - p) * 10}deg)` }} /> : null;
      })}
      {s.stamp ? <Stamp f={f} at={s.stamp.at} text={s.stamp.text} color={tone(s.stamp.color, C.hot)} x={560} y={820} rot={-5} /> : null}
    </AbsoluteFill>
  );
};

// opening without room photos: the district map, one red cross per ward "already visited"
const MapHook: React.FC<{ P: ListingProps; s: Section; f: number }> = ({ P, s, f }) => {
  const o = interpolate(f, [s.end, s.end + 10], [1, 0], clamp);
  if (o <= 0 || !P.map) return null;
  // smaller and higher than the map look, so the characters do not cover the lower wards
  const c0 = camAt(P.cams, Math.min(f, s.end));
  const cam = { x: c0.x, y: c0.y + 75 / c0.z, z: c0.z * 0.88 };
  const z = 1 + 0.05 * ease(f, 0, s.end);
  const wards = P.map.wards.filter((w) => w.gv);
  const gap = ((s.end - s.start) * 0.62) / Math.max(1, wards.length);
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: "50% 40%" }}>
        <BaseMap map={P.map} cam={cam} outline={1} tint={1} hi={0} dim={0} />
        {wards.map((w, k) => {
          const [x, y] = project(centroid(w), cam);
          const p = pop(f, 4 + k * gap, 9);
          return (
            <div key={w.name} style={{ position: "absolute", left: x, top: y, transform: `translate(-50%, -50%) scale(${p})`, display: "flex", flexDirection: "column", alignItems: "center", gap: 6, fontFamily }}>
              <div style={{ borderRadius: 50, border: "6px solid #fff", display: "flex", boxShadow: shadow }}><Mark bad size={70} /></div>
              <div style={{ padding: "3px 14px", borderRadius: 14, background: D.ink, color: "#fff", fontWeight: 800, fontSize: 24, whiteSpace: "nowrap" }}>{w.name}</div>
            </div>
          );
        })}
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(rgba(243,238,227,0.96) 17%, rgba(243,238,227,0) 26%, rgba(243,238,227,0) 60%, rgba(243,238,227,0.9) 78%)" }} />
    </AbsoluteFill>
  );
};

const Mark: React.FC<{ bad?: boolean; size?: number }> = ({ bad, size = 40 }) => (
  <svg viewBox="0 0 40 40" width={size} height={size} style={{ flexShrink: 0 }}>
    <circle cx={20} cy={20} r={20} fill={bad ? "#F0635A" : D.mint} />
    <path d={bad ? "M13 13 L27 27 M27 13 L13 27" : "M11 21 L18 28 L30 13"} fill="none" stroke={bad ? "#fff" : D.ink} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

// items as white cards: up to 4 in one column, more in two columns
const Items: React.FC<{ s: Section; f: number }> = ({ s, f }) => {
  const items = s.items ?? [];
  const o = fadeIO(f, s.start, s.end + 4);
  if (o <= 0 || !items.length) return null;
  const cols = items.length > 4 ? 2 : 1;
  const rows = Math.ceil(items.length / cols);
  const h = Math.min(170, (505 - 18 * (rows - 1)) / rows);
  const w = cols === 2 ? 439 : 800;
  const x0 = cols === 2 ? 90 : 140;
  return (
    <AbsoluteFill style={{ opacity: o, fontFamily }}>
      {items.map((it, k) => {
        const p = pop(f, it.at, 10);
        return (
          <div
            key={k}
            style={{
              position: "absolute", left: x0 + (k % cols) * (w + 22), top: CARD_Y + 6 + Math.floor(k / cols) * (h + 18), width: w, height: h, boxSizing: "border-box",
              display: "flex", alignItems: "center", gap: 24, padding: "0 28px", borderRadius: 28, background: "#fff", boxShadow: shadow,
              fontWeight: 900, fontSize: cols === 2 ? 42 : 48, color: D.ink, opacity: Math.min(1, p * 2), transform: `perspective(900px) rotateX(${(1 - p) * -80}deg) scale(${0.8 + 0.2 * p}) translateX(${it.bad && f >= it.at ? Math.sin((f - it.at) * 1.7) * 14 * Math.max(0, 1 - (f - it.at) / 14) : 0}px)`,
            }}
          >
            {it.bad ? null : <Icon name={it.icon} size={h * 0.62} />}
            {it.bad ? <Mark bad size={66} /> : null}
            <div style={{ flex: 1, lineHeight: 1.1 }}>{it.text}</div>
            {it.bad ? null : <Mark size={cols === 2 ? 38 : 48} />}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const Talk: React.FC<{ s: Section; f: number }> = ({ s, f }) => {
  const shot = (s.bubbles ?? []).find((b) => b.photo);
  if (f < s.start || f > s.end + 4) return null;
  const p = shot ? ease(f, shot.at + 4, shot.at + 16) : 0;
  return (
    <>
      <div style={{ opacity: 1 - p }}><Items s={s} f={f} /></div>
      {shot?.photo && shot.locked && p > 0 ? <Locked src={shot.photo} f={f} at={shot.at} x={90} y={CARD_Y} w={900} h={CARD_H} label={shot.locked} style={{ transform: `perspective(1800px) rotateX(${(1 - p) * 70}deg)`, opacity: Math.min(1, p * 2) * interpolate(f, [s.end - 4, s.end + 4], [1, 0], clamp) }} /> : null}
      {shot?.photo && !shot.locked && p > 0 ? <Card src={shot.photo} x={90} y={CARD_Y + (1 - p) * 260} w={900} style={{ opacity: p * interpolate(f, [s.end - 4, s.end + 4], [1, 0], clamp) }} /> : null}
    </>
  );
};

const Clip: React.FC<{ s: Section; f: number }> = ({ s, f }) => {
  if (!s.clip || f < s.start - 2 || f > s.end + 10) return null;
  // the 9:16 clip is shown through the content card (its middle band)
  return (
    <div style={{ position: "absolute", left: 90, top: CARD_Y, width: 900, height: CARD_H, boxSizing: "border-box", borderRadius: 30, overflow: "hidden", border: "9px solid #fff", boxShadow: shadow, opacity: interpolate(f, [s.start, s.start + 8, s.end, s.end + 10], [0, 1, 1, 0], clamp) }}>
      <Sequence from={s.start} durationInFrames={s.end - s.start + 10} layout="none">
        <OffthreadVideo src={staticFile(s.clip)} muted style={{ position: "absolute", left: 0, top: -385, width: 882, height: 1568 }} />
      </Sequence>
    </div>
  );
};

const End: React.FC<{ s: Section; f: number; photos: string[] }> = ({ s, f, photos }) => {
  if (f < s.start) return null;
  const last = s.lastLine ?? s.start;
  const t = ease(f, last - 4, last + 10);
  const c = pop(f, last + 6, 12);
  const pulse = 1 + 0.02 * Math.sin(Math.max(0, f - last - 20) / 7);
  return (
    <AbsoluteFill style={{ fontFamily }}>
      {s.photo && t < 1 ? <Card src={s.photo} x={90} y={CARD_Y} w={900} h={s.frame?.[1]} style={{ opacity: ease(f, s.start, s.start + 8) * (1 - t), transform: `scale(${1 - 0.1 * t})` }} /> : null}
      {photos.slice(0, 3).map((src, k) => {
        const p = pop(f, last + k * 4, 10);
        return p > 0 ? <Card key={k} src={src} x={90 + k * 306} y={CARD_Y + 10} w={288} h={s.frame ? 270 : undefined} style={{ borderWidth: 6, borderRadius: 22, opacity: Math.min(1, p * 2), transform: `scale(${0.7 + 0.3 * p})` }} /> : null;
      })}
      {s.cta && c > 0 ? (
        <div style={{ position: "absolute", left: 0, right: 0, top: 690, display: "flex", flexDirection: "column", alignItems: "center", gap: s.frame ? 11 : 20, opacity: Math.min(1, c * 2), transform: `scale(${0.8 + 0.2 * c})` }}>
          <div style={{ display: "flex", alignItems: "center", gap: 20, padding: "20px 52px", borderRadius: 60, background: D.mint, color: D.ink, fontWeight: 900, fontSize: 62, boxShadow: shadow, transform: `scale(${pulse})`, position: "relative" }}>
            <div style={{ position: "absolute", inset: 0, borderRadius: 60, border: `8px solid ${D.mint}`, opacity: 1 - (Math.max(0, f - last) % 36) / 36, transform: `scale(${1 + (Math.max(0, f - last) % 36) / 160}, ${1 + (Math.max(0, f - last) % 36) / 60})` }} />
            <div style={{ position: "absolute", inset: 0, borderRadius: 60, overflow: "hidden" }}><div style={{ position: "absolute", top: -60, bottom: -60, width: 60, left: ((Math.max(0, f - last) * 16) % 1100) - 120, background: "rgba(255,255,255,0.32)", transform: "rotate(18deg)" }} /></div>
            <Icon name={s.cta.icon ?? "chat"} size={76} />
            {s.cta.title}
          </div>
          {s.cta.sub ? <div style={{ padding: "14px 34px", borderRadius: 22, background: D.ink, color: "#fff", fontWeight: 800, fontSize: 36 }}>{s.cta.sub}</div> : null}
          {s.cta.address ? <div style={{ whiteSpace: "pre-line", lineHeight: 1.2, textAlign: "center", fontWeight: 800, fontSize: 31, color: D.ink }}>{s.cta.address}</div> : null}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// check pills between the two characters
const Checks: React.FC<{ s: Section; f: number }> = ({ s, f }) => {
  if (!s.chips?.length || f < s.start || f > s.end + 2) return null;
  const o = interpolate(f, [s.end - 5, s.end + 2], [1, 0], clamp);
  return (
    <div style={{ position: "absolute", left: 300, width: 430, top: CARD_Y + CARD_H + 24, height: 300, display: "flex", flexDirection: "column", alignItems: "center", gap: 10, opacity: o, fontFamily }}>
      {s.chips.map((c, k) => {
        const p = pop(f, c.at, 9);
        return p > 0 ? (
          <div key={k} style={{ display: "flex", alignItems: "center", gap: 11, padding: "8px 18px 8px 9px", borderRadius: 30, background: "#fff", boxShadow: "0 6px 18px rgba(20,32,46,0.14)", fontWeight: 800, fontSize: 29, color: D.ink, whiteSpace: "nowrap", opacity: Math.min(1, p * 2), transform: `scale(${0.7 + 0.3 * p})` }}>
            <Mark size={32} />
            {c.text}
          </div>
        ) : null;
      })}
    </div>
  );
};

type Act = { mood: Mood; arms: ArmPts; pose: Pose; talk: boolean };
const actOf = (P: ListingProps, who: string, i: number): Act => {
  const l = P.lines[i];
  const talk = l?.who === who;
  const a = talk ? l : l?.others?.[who] ?? l?.other;
  const pose = (a?.pose ?? (talk ? "open" : "idle")) as Pose;
  return { mood: (a?.mood ?? "smile") as Mood, pose, arms: POSES[pose] ?? POSES.idle, talk };
};

const Actor: React.FC<{ P: ListingProps; f: number; who: string; char: CharId; side: "left" | "right" | "center"; show: number; trio: boolean }> = ({ P, f, who, char, side, show, trio }) => {
  const { i, k, speaking, mouth, blink, seed, act: say } = faceState(P, f, who, char);
  const now = actOf(P, who, i);
  const was = i ? actOf(P, who, i - 1) : now;
  const t = i ? ease(f, P.lines[i].from - 5, P.lines[i].from + 5) : 1;
  const act = t > 0.5 ? now : was;
  const line = P.lines[i];
  const size = 0.86 + 0.14 * ((was.talk ? 1 : 0) + ((now.talk ? 1 : 0) - (was.talk ? 1 : 0)) * t);
  const h = (trio ? TRIO.h : 480) * size;
  const feet = trio ? TRIO.feet : FEET;
  const w = (h * 400) / 630;
  const cx = side === "left" ? (trio ? 172 : 180) : side === "center" ? 520 : trio ? 868 : 862;
  const wave = Math.sin((f + seed) / 9);
  const hop = i && now.talk && !was.talk ? Math.sin(Math.PI * interpolate(f, [line.from - 5, line.from + 7], [0, 1], clamp)) * 16 : 0;
  let arms = mixPose(was.arms, now.arms, t);
  if (act.pose === "wave") arms = { ...arms, inner: [arms.inner[0], [arms.inner[1][0] + Math.sin(f / 3) * 12, arms.inner[1][1]]] };
  else if (now.talk && act.pose !== "phone" && act.pose !== "think") arms = { ...arms, inner: [arms.inner[0], [arms.inner[1][0], arms.inner[1][1] + Math.sin(f / 6) * 5]] };
  return (
    <>
    <div
      style={{
        position: "absolute", left: cx - w / 2, top: feet - h - hop + (1 - show) * 90, width: w, height: h, opacity: show, transformOrigin: "50% 100%",
        transform: `scale(${1 - wave * 0.004}, ${1 + wave * 0.008})`, // in front of a tall photo a white edge keeps the figures readable
        filter: trio ? "drop-shadow(0 0 2px #fff) drop-shadow(0 0 3px #fff) drop-shadow(0 6px 8px rgba(20,32,46,0.3))" : "drop-shadow(0 6px 8px rgba(20,32,46,0.18))",
      }}
    >
      <Chibi
        who={char} uid={`a${char}`} flip={side === "right"} mood={act.mood} arms={arms} mouth={mouth} blink={act.mood === "happy" && !speaking ? 0 : blink}
        front={act.pose === "phone" || act.pose === "think" || (char === "than" && (act.pose === "wave" || act.pose === "point"))} finger={act.pose === "point" || act.pose === "clipboard"}
        prop={act.pose === "phone" ? "phone" : act.pose === "clipboard" ? "clipboard" : undefined}
        tilt={Math.sin((f + seed * 3) / 26) * 1.6 + (speaking ? Math.sin(f / 8) * 1.2 : 0)} sway={Math.sin((f + seed) / 17) * 2} look={side === "left" ? 2.5 : side === "center" ? 0 : -2.5}
      />
    </div>
    {say?.emote && show > 0.9 ? <Emote kind={say.emote} t={k - 3} x={cx + (side === "left" ? 1 : -1) * w * 0.44} y={feet - h + 26} /> : null}
    </>
  );
};

const Cast: React.FC<{ P: ListingProps; f: number }> = ({ P, f }) => {
  const cast = P.cast ?? {};
  const trio = isTrio(P);
  return (
    <>
      {(["left", "right", "center"] as const).map((side) => {
        const names = Object.keys(cast).filter((n) => cast[n].side === side);
        // who stands here: the character of this side in each section, else whoever stood there before (or comes next)
        const turns: { who: string; from: number }[] = [];
        for (const s of P.sections) {
          const who = s.lines.map((i) => P.lines[i].who ?? "").find((n) => names.includes(n));
          if (who && turns[turns.length - 1]?.who !== who) turns.push({ who, from: turns.length || side === "center" ? s.start : -99 });
        }
        return turns.map((t, k) => {
          const end = turns[k + 1]?.from ?? 1e9;
          if (f < t.from || f >= end + 8) return null;
          const show = ease(f, t.from + (k || t.from > 0 ? 6 : 0), t.from + (k || t.from > 0 ? 18 : 1)) * (1 - ease(f, end - 2, end + 8));
          const age = f - t.from;
          // whoever steps in later makes an entrance
          return (
            <React.Fragment key={t.who + k}>
              {(k || t.from > 0) && age < 80 ? <Rays f={f} x={side === "left" ? 180 : side === "center" ? 520 : 862} y={trio ? TRIO.feet - 200 : 1200} r={330} color="#FFD25E" o={interpolate(age, [6, 16, 56, 80], [0, 1, 0.9, 0], clamp)} /> : null}
              <Actor P={P} f={f} who={t.who} char={cast[t.who].char} side={side} show={show} trio={trio} />
            </React.Fragment>
          );
        });
      })}
    </>
  );
};

const Bubble: React.FC<{ P: ListingProps; f: number }> = ({ P, f }) => {
  const l = P.lines.find((x) => x.bubble && f >= x.from && f < x.from + x.dur + 4);
  if (!l) return null;
  const left = P.cast?.[l.who ?? ""]?.side !== "right";
  const p = pop(f, l.from + 2, 9);
  return (
    <div style={{ position: "absolute", left: 318, width: 400, top: 1120, display: "flex", justifyContent: left ? "flex-start" : "flex-end" }}>
      <div style={{ padding: "18px 26px", background: "#fff", borderRadius: 28, borderBottomLeftRadius: left ? 4 : 28, borderBottomRightRadius: left ? 28 : 4, boxShadow: shadow, fontFamily, fontWeight: 900, fontSize: 40, lineHeight: 1.18, color: D.ink, whiteSpace: "pre-line", opacity: Math.min(1, p * 2), transform: `scale(${0.6 + 0.4 * p})`, transformOrigin: left ? "0 100%" : "100% 100%" }}>
        {l.bubble}
      </div>
    </div>
  );
};

const Steps: React.FC<{ P: ListingProps; f: number }> = ({ P, f }) => {
  const names = P.sections.map((s) => s.step ?? "").filter((n, i, a) => n && a.indexOf(n) === i);
  if (!names.length) return null;
  const cur = names.indexOf(P.sections[sectionAt(P, f)].step ?? "");
  const own = P.sections.filter((s) => s.step === names[cur]);
  const prog = own.length ? interpolate(f, [own[0].start, own[own.length - 1].end], [0, 1], clamp) : 0;
  return (
    <div style={{ position: "absolute", left: 100, width: 880, top: isTrio(P) ? TRIO.steps : 1530, height: 56, borderRadius: 28, background: "rgba(255,255,255,0.95)", boxShadow: "0 6px 20px rgba(20,32,46,0.12)", display: "flex", fontFamily }}>
      {names.map((n, k) => (
        <div key={n} style={{ flex: 1, position: "relative", display: "flex", alignItems: "center", justifyContent: "center", borderRadius: 28, background: k === cur ? D.ink : undefined, color: k === cur ? "#fff" : k < cur ? D.ink : "#7A828C", fontWeight: 800, fontSize: 25 }}>
          {k < cur ? <span style={{ color: D.green, marginRight: 6 }}>✓</span> : null}
          {n}
          {k === cur ? <div style={{ position: "absolute", left: 30, bottom: 6, height: 4, borderRadius: 2, width: `calc((100% - 60px) * ${prog})`, background: D.mint }} /> : null}
        </div>
      ))}
    </div>
  );
};

export const Duo: React.FC<ListingProps> = (P) => {
  const f = useCurrentFrame();
  const gallery = P.sections.filter((s) => s.kind === "photo" && s.photo).map((s) => s.photo as string);
  const picks = [gallery[0], gallery[1], gallery[gallery.length - 1]].filter((x, i, a) => x && a.indexOf(x) === i);
  const cam = { x: 0, y: 0, z: 1 };
  const fx = P.fx ?? [];
  const trio = isTrio(P);
  const opens = P.sections.some((s) => s.kind === "hook" && s.door) ? P.sections.find((s) => s.reveal?.type === "door")?.reveal?.at : undefined;
  return (
    <AbsoluteFill style={{ background: D.bg }}>
      <Backdrop P={P} f={f} />
      <Bokeh f={f} />
      {opens ? <Hallway f={f} until={opens} /> : null}
      <FxLayer fx={fx} f={f} back />
      <AbsoluteFill style={{ transform: `translateY(${trio ? TRIO.up : 0}px) ${shakeAt(fx, f)}` }}>
      {P.sections.map((s, i) => {
        if (s.kind === "drama") return <Split key={i} P={P} s={s} f={f} y={CARD_Y + 130} />;
        if (s.kind === "hook" && s.door) return null; // the door itself is drawn by the photo section that opens it
        if (s.kind === "hook") return s.photos?.length ? <Hook key={i} s={s} f={f} /> : <MapHook key={i} P={P} s={s} f={f} />;
        if (s.kind === "chat") return <Talk key={i} s={s} f={f} />;
        if (s.kind === "tiles") return <Items key={i} s={s} f={f} />;
        if (s.kind === "photo") {
          const door = s.reveal?.type === "door";
          const h = s.frame?.[1] ?? CARD_H;
          const shut = P.sections.find((x) => x.kind === "hook" && x.door);
          return (
            <React.Fragment key={i}>
              {door && f < s.start + 7 ? null : (
                <AbsoluteFill style={{ transform: `perspective(1800px) rotateY(${Math.sin(f / 38) * 2.2}deg) rotateX(${Math.cos(f / 47) * 1.4}deg)`, transformOrigin: "540px 740px" }}>
                  <AbsoluteFill style={revealStyle(s.reveal, f)}>
                    <PhotoScene f={f} s={s} P={P} cam={cam} cy={CARD_Y + h / 2} />
                  </AbsoluteFill>
                </AbsoluteFill>
              )}
              {door && s.reveal ? <Doors f={f} from={shut ? shut.start - 99 : s.start} at={s.reveal.at} x={78} y={CARD_Y - 12} w={924} h={h + 24} label={s.door ?? shut?.door} /> : null}
            </React.Fragment>
          );
        }
        if (isVideo(s)) return <Clip key={i} s={s} f={f} />;
        if (s.kind === "end") return <End key={i} s={s} f={f} photos={picks} />;
        return null;
      })}
      </AbsoluteFill>
      <Title P={P} f={f} />
      <Cast P={P} f={f} />
      {P.sections.map((s, i) => (s.kind === "end" ? null : <Checks key={i} s={s} f={f} />))}
      <FxLayer fx={fx} f={f} />
      <Bubble P={P} f={f} />
      <Counter P={P} f={f} y={CARD_Y + (trio ? TRIO.up + 56 : 0)} />
      <Silence P={P} f={f} />
      <Captions scenes={P.lines} pill top={trio ? TRIO.caption : undefined} />
      <Steps P={P} f={f} />
      {P.map ? <div style={{ position: "absolute", left: 0, right: 0, textAlign: "center", top: 1600, fontFamily, fontWeight: 700, fontSize: 18, color: "rgba(20,32,46,0.55)" }}>Bản đồ: © OpenStreetMap contributors</div> : null}
      <Soundtrack P={P} />
    </AbsoluteFill>
  );
};
