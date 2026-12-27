import React from "react";

// Original chibi characters drawn as layered SVG so they can blink, talk and gesture.
// viewBox 0 0 400 600, feet at y = 586. Everything is a pure function of its props (no CSS animation).

export type CharId = "khach" | "ban" | "vy" | "than";
export type Mood = "smile" | "happy" | "worried" | "wow" | "angry" | "smug" | "sad";
export type Pose = "idle" | "point" | "wave" | "think" | "cheer" | "open" | "hip" | "phone" | "clipboard";
type P2 = [number, number];
export type ArmPts = { inner: [P2, P2]; outer: [P2, P2] }; // [elbow, hand], inner = the arm on the right half

const IDLE_IN: [P2, P2] = [[282, 366], [264, 408]];
const IDLE_OUT: [P2, P2] = [[118, 366], [136, 408]];
export const POSES: Record<Pose, ArmPts> = {
  idle: { inner: IDLE_IN, outer: IDLE_OUT },
  point: { inner: [[300, 362], [338, 312]], outer: IDLE_OUT },
  wave: { inner: [[312, 356], [336, 292]], outer: IDLE_OUT },
  think: { inner: [[286, 388], [226, 300]], outer: [[122, 388], [196, 392]] },
  cheer: { inner: [[314, 350], [332, 288]], outer: [[86, 350], [68, 288]] },
  open: { inner: [[298, 378], [338, 356]], outer: [[102, 378], [62, 356]] },
  hip: { inner: [[312, 358], [262, 396]], outer: IDLE_OUT },
  phone: { inner: [[326, 350], [312, 250]], outer: IDLE_OUT },
  clipboard: { inner: [[300, 362], [338, 312]], outer: [[116, 382], [168, 378]] },
};
const mix = (a: P2, b: P2, t: number): P2 => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
export const mixPose = (a: ArmPts, b: ArmPts, t: number): ArmPts => ({
  inner: [mix(a.inner[0], b.inner[0], t), mix(a.inner[1], b.inner[1], t)],
  outer: [mix(a.outer[0], b.outer[0], t), mix(a.outer[1], b.outer[1], t)],
});

const LINE = "#4B2A20";
// big head, short body: the body is squashed toward the feet and the head grows from the chin
const BODY = "translate(0 70.3) scale(1 0.88)";
const HEAD = (tilt: number) => `translate(0 35) rotate(${tilt} 200 290) translate(200 290) scale(1.15) translate(-200 -290)`;
const LOOK = {
  khach: { skin: "#FFE3D0", shade: "#F6BFA2", hairA: "#A8653F", hairB: "#6E3A24", hairL: "#D99A68", hairO: "#4A2417", iris: ["#4A2412", "#B86B32"], sleeve: "#B79BEB", sleeveD: "#9478CF" },
  ban: { skin: "#FBD6B8", shade: "#EBAF88", hairA: "#4A4F63", hairB: "#262A3A", hairL: "#7F88A6", hairO: "#1B1E2B", iris: ["#26180F", "#7A5232"], sleeve: "#5DA3EE", sleeveD: "#3B80CC" },
  vy: { skin: "#FFE6D5", shade: "#F7C3AA", hairA: "#4B3340", hairB: "#2A1A25", hairL: "#8E6476", hairO: "#21131C", iris: ["#3A1D14", "#A4582E"], sleeve: "#3DBB86", sleeveD: "#259467" },
  than: { skin: "#FFE0CA", shade: "#F3B795", hairA: "#D05468", hairB: "#8A2740", hairL: "#F59AA6", hairO: "#4C1122", iris: ["#1F3A36", "#4FA08A"], sleeve: "#FFB642", sleeveD: "#E3911F" },
} as const;

const Arm: React.FC<{ s: P2; pts: [P2, P2]; c: (typeof LOOK)[CharId]; finger?: boolean }> = ({ s, pts, c, finger }) => {
  const [e, h] = pts;
  const dx = h[0] - e[0], dy = h[1] - e[1];
  const n = Math.hypot(dx, dy) || 1;
  const u: P2 = [dx / n, dy / n];
  const cuff: P2 = [h[0] - u[0] * 13, h[1] - u[1] * 13];
  const ang = (Math.atan2(u[1], u[0]) * 180) / Math.PI;
  const d = `M${s[0]} ${s[1]} Q${e[0]} ${e[1]} ${cuff[0]} ${cuff[1]}`;
  return (
    <g strokeLinecap="round" strokeLinejoin="round" fill="none">
      <g transform={`translate(${h[0]} ${h[1]}) rotate(${ang}) scale(1.35)`}>
        {finger ? <rect x={6} y={-13} width={27} height={11} rx={5.5} fill={c.skin} stroke={LINE} strokeWidth={3.6} /> : null}
        <path d="M-12 -12 C-2 -18 15 -16 17 -3 C19 10 8 16 -3 14 L-12 11Z" fill={c.skin} stroke={LINE} strokeWidth={3.6} />
        {finger ? null : <path d="M0 -14 C6 -24 16 -20 11 -10" fill={c.skin} stroke={LINE} strokeWidth={3.6} />}
        <path d="M8 -1 L15 0 M7 6 L13 7" stroke={c.shade} strokeWidth={2.6} />
      </g>
      <path d={d} stroke={LINE} strokeWidth={39} />
      <path d={d} stroke={c.sleeve} strokeWidth={32} />
      <path d={d} stroke={c.sleeveD} strokeWidth={9} opacity={0.45} transform="translate(4 9)" />
      <path
        d={`M${cuff[0] - u[1] * 15} ${cuff[1] + u[0] * 15} L${cuff[0] + u[1] * 15} ${cuff[1] - u[0] * 15}`}
        stroke={LINE} strokeWidth={3} opacity={0.55}
      />
    </g>
  );
};

const Eye: React.FC<{ x: number; id: string; c: (typeof LOOK)[CharId]; mood: Mood; blink: number; lash: boolean; out: 1 | -1; look: number }> = ({ x, id, c, mood, blink, lash, out, look }) => {
  const y = 208;
  if (mood === "happy" && blink < 2)
    return (
      <g fill="none" stroke={c.hairO} strokeWidth={7} strokeLinecap="round">
        <path d={`M${x - 21} ${y + 8} Q${x} ${y - 24} ${x + 21} ${y + 8}`} />
        {lash ? <path d={`M${x + out * 20} ${y + 4} l${out * 9} -5`} strokeWidth={5} /> : null}
      </g>
    );
  const open = Math.max(0.06, 1 - blink);
  const k = mood === "wow" ? 1.1 : lash ? 1 : 0.9;
  // heavy lids: level when smug, sloping to the nose when angry
  const lid = mood === "smug" || mood === "angry";
  const tiltLid = mood === "angry" ? -out * 8 : 0;
  if (open < 0.3)
    return <path d={`M${x - 21} ${y + 6} Q${x} ${y + 19} ${x + 21} ${y + 6}`} fill="none" stroke={c.hairO} strokeWidth={6.5} strokeLinecap="round" />;
  return (
    <g transform={`translate(${x} ${y + 26}) scale(${k} ${k * open}) translate(${-x} ${-y - 26})`}>
      <clipPath id={`${id}c`}>
        <path d={`M${x - 24} ${y - 2} C${x - 20} ${y - 32} ${x + 20} ${y - 32} ${x + 24} ${y - 2} C${x + 24} ${y + 20} ${x + 12} ${y + 30} ${x} ${y + 30} C${x - 12} ${y + 30} ${x - 24} ${y + 20} ${x - 24} ${y - 2}Z`} />
      </clipPath>
      <linearGradient id={`${id}g`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={c.iris[0]} />
        <stop offset="0.45" stopColor={c.iris[0]} />
        <stop offset="1" stopColor={c.iris[1]} />
      </linearGradient>
      <g clipPath={`url(#${id}c)`}>
        <rect x={x - 30} y={y - 40} width={60} height={80} fill="#fff" />
        <ellipse cx={x + look} cy={y + 2} rx={19.5} ry={27} fill={`url(#${id}g)`} />
        <ellipse cx={x + look} cy={y + 2} rx={9} ry={14} fill="#1C0E0A" opacity={0.75} />
        <ellipse cx={x + look} cy={y + 20} rx={12} ry={7} fill="#FFD9A0" opacity={0.42} />
        <rect x={x - 30} y={y - 34} width={60} height={16} fill="#5B3040" opacity={0.28} />
        <ellipse cx={x + look - 7} cy={y - 10 + (lid ? 9 : 0)} rx={7.6} ry={lid ? 6 : 9} fill="#fff" />
        <circle cx={x + look + 8} cy={y + 11} r={4.2} fill="#fff" opacity={0.95} />
        {mood === "sad" ? <ellipse cx={x} cy={y + 25} rx={20} ry={8} fill="#BFE6FF" opacity={0.9} /> : null}
        {lid ? <path d={`M${x - 32} ${y - 44} H${x + 32} V${y - 12 + tiltLid} L${x - 32} ${y - 12 - tiltLid}Z`} fill={c.skin} /> : null}
      </g>
      {lid ? <path d={`M${x - 26} ${y - 11 - tiltLid * 0.8} L${x + 26} ${y - 11 + tiltLid * 0.8}`} stroke={c.hairO} strokeWidth={7.5} strokeLinecap="round" /> : null}
      {lid ? null : <path d={`M${x - 25} ${y - 1} C${x - 20} ${y - 33} ${x + 20} ${y - 33} ${x + 25} ${y - 1}`} fill="none" stroke={c.hairO} strokeWidth={lash ? 7.5 : 6.5} strokeLinecap="round" />}
      {lash ? (
        <path d={`M${x + out * 23} ${y - 9} l${out * 11} -7 M${x + out * 25} ${y - 1} l${out * 9} -2`} stroke={c.hairO} strokeWidth={4.6} strokeLinecap="round" />
      ) : null}
    </g>
  );
};

const Mouth: React.FC<{ id: string; mood: Mood; m: number }> = ({ id, mood, m }) => {
  const x = 200, y = 250;
  if (m < 0.12) {
    if (mood === "worried") return <path d={`M${x - 13} ${y + 6} Q${x - 6} ${y - 3} ${x} ${y + 3} T${x + 13} ${y + 3}`} fill="none" stroke={LINE} strokeWidth={4} strokeLinecap="round" />;
    if (mood === "angry" || mood === "sad") return <path d={`M${x - 14} ${y + 8} Q${x} ${y - 6} ${x + 14} ${y + 8}`} fill="none" stroke={LINE} strokeWidth={4.4} strokeLinecap="round" />;
    if (mood === "smug") return <path d={`M${x - 14} ${y + 4} Q${x + 4} ${y + 9} ${x + 17} ${y - 5}`} fill="none" stroke={LINE} strokeWidth={4.4} strokeLinecap="round" />;
    if (mood === "wow") return <ellipse cx={x} cy={y + 4} rx={8} ry={9} fill="#A63A3A" stroke={LINE} strokeWidth={3.6} />;
    if (mood === "happy") m = 0.5;
    else return <path d={`M${x - 15} ${y - 1} Q${x} ${y + 14} ${x + 15} ${y - 1}`} fill="none" stroke={LINE} strokeWidth={4} strokeLinecap="round" />;
  }
  const down = mood === "worried" || mood === "sad" || mood === "angry";
  const w = (mood === "worried" || mood === "sad" ? 13 : mood === "wow" ? 13 : 18) - m * 2;
  const d = 9 + m * 19;
  const top = down ? -6 : 3;
  const path = `M${x - w} ${y - 2} Q${x} ${y - 2 + top} ${x + w} ${y - 2} C${x + w} ${y + d * 0.8} ${x + w * 0.5} ${y + d} ${x} ${y + d} C${x - w * 0.5} ${y + d} ${x - w} ${y + d * 0.8} ${x - w} ${y - 2}Z`;
  return (
    <g>
      <clipPath id={`${id}m`}><path d={path} /></clipPath>
      <path d={path} fill="#9C3036" />
      <g clipPath={`url(#${id}m)`}>
        <ellipse cx={x} cy={y + d + 2} rx={w * 0.8} ry={d * 0.5} fill="#F58A8A" />
        <rect x={x - 20} y={y - 6} width={40} height={down && mood !== "angry" ? 5 : 9.5} fill="#fff" />
      </g>
      <path d={path} fill="none" stroke={LINE} strokeWidth={3.8} strokeLinejoin="round" />
    </g>
  );
};

const Hair: React.FC<{ who: CharId; id: string; part: "back" | "front"; sway: number }> = ({ who, id, part, sway }) => {
  const c = LOOK[who];
  const st = { fill: `url(#${id}h)`, stroke: c.hairO, strokeWidth: 4.4, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  const strand = { fill: "none", stroke: c.hairO, strokeWidth: 2.8, strokeLinecap: "round" as const, opacity: 0.45 };
  const shine = { fill: "none", stroke: c.hairL, strokeLinecap: "round" as const, opacity: 0.75 };
  if (who === "khach") {
    if (part === "back")
      return (
        <g>
          <g transform={`rotate(${sway * 1.5} 214 60)`}>
            <path {...st} d="M160 48 C150 6 196 -14 222 0 C262 -6 284 30 264 58 C256 84 178 88 160 48Z" />
            <path {...strand} d="M182 52 C180 26 204 12 226 20 M204 60 C204 40 226 30 244 40" />
            <path {...shine} strokeWidth={7} d="M184 24 C192 14 206 10 216 12" />
            <path d="M168 66 C190 84 240 84 260 62 L262 76 C240 98 188 98 164 80Z" fill="#FFD25E" stroke={c.hairO} strokeWidth={3.6} strokeLinejoin="round" />
          </g>
          <path {...st} d="M92 190 C78 88 140 60 200 60 C262 60 322 90 308 190 C306 226 300 252 288 262 L112 262 C100 252 94 226 92 190Z" />
        </g>
      );
    return (
      <g>
        <g transform={`rotate(${sway} 104 170)`}>
          <path {...st} d="M112 150 C94 188 92 236 104 286 C108 298 118 292 118 282 C116 244 122 204 132 168Z" />
        </g>
        <g transform={`rotate(${sway} 296 170)`}>
          <path {...st} d="M288 150 C306 188 308 236 296 286 C292 298 282 292 282 282 C284 244 278 204 268 168Z" />
        </g>
        <path {...st} d="M98 196 C84 104 138 66 202 66 C264 66 316 104 302 196 C298 178 290 162 278 148 C270 160 262 168 252 172 C254 160 254 150 250 140 C238 164 214 178 184 182 C192 172 196 162 196 150 C180 172 150 184 126 188 C130 180 132 172 131 164 C116 172 104 184 98 196Z" />
        <path {...strand} d="M208 82 C214 104 208 128 196 150 M236 86 C250 104 254 122 250 140 M170 86 C150 104 136 132 131 164 M264 100 C276 116 280 132 278 148" />
        <path {...shine} strokeWidth={9} d="M136 116 C152 98 172 90 190 88" />
        <path {...shine} strokeWidth={6} d="M224 90 C238 94 252 102 262 112" />
      </g>
    );
  }
  if (who === "vy") {
    if (part === "back")
      return (
        <g transform={`rotate(${sway * 0.5} 200 120)`}>
          <path {...st} d="M200 50 C122 50 82 104 86 190 C88 250 70 300 74 352 C76 376 92 368 98 360 C104 380 120 380 128 366 L272 366 C280 380 296 380 302 360 C308 368 324 376 326 352 C330 300 312 250 314 190 C318 104 278 50 200 50Z" />
          <path {...strand} d="M96 250 C92 290 90 320 98 358 M304 250 C308 290 310 320 302 358 M116 270 C112 300 116 340 128 364 M284 270 C288 300 284 340 272 364" />
        </g>
      );
    return (
      <g>
        <path {...st} d="M94 214 C74 108 128 56 200 56 C272 56 326 108 306 214 C302 238 300 262 290 280 C284 246 286 206 270 172 C250 158 226 134 210 104 C196 138 168 162 132 174 C114 206 116 246 110 280 C100 262 98 238 94 214Z" />
        <path {...strand} d="M210 104 C212 90 210 78 206 66 M184 80 C160 98 144 132 132 174 M234 82 C256 102 266 136 270 172 M116 130 C104 160 100 190 104 226 M286 130 C298 160 300 190 296 226" />
        <path {...shine} strokeWidth={9} d="M126 128 C136 108 152 94 170 86" />
        <path {...shine} strokeWidth={7} d="M242 90 C258 100 270 114 278 130" />
        <g transform="translate(284 96) rotate(24)" stroke="#14613F" strokeWidth={3.8} strokeLinejoin="round">
          <path d="M0 0 C-14 -26 -40 -24 -38 -2 C-38 18 -14 18 0 0Z" fill="#46CF94" />
          <path d="M0 0 C14 -26 40 -24 38 -2 C38 18 14 18 0 0Z" fill="#46CF94" />
          <path d="M-8 6 L-18 32 L-4 24 L2 8Z M8 6 L18 32 L5 25 L0 8Z" fill="#2FAE79" />
          <circle r={9} fill="#6FE3B1" />
        </g>
      </g>
    );
  }
  if (who === "than") {
    if (part === "back")
      return (
        <g transform={`rotate(${sway * 0.6} 200 120)`}>
          <path {...st} d="M200 52 C120 52 82 106 82 186 C82 232 72 262 66 286 C84 300 110 304 132 298 L268 298 C290 304 316 300 334 286 C328 262 318 232 318 186 C318 106 280 52 200 52Z" />
          <path {...strand} d="M94 236 C92 256 86 274 80 288 M306 236 C308 256 314 274 320 288" />
        </g>
      );
    return (
      <g>
        <path {...st} d="M92 222 C76 110 130 58 202 58 C274 58 324 110 308 222 C312 250 320 268 330 282 C312 290 296 286 288 274 C290 240 288 200 276 166 C262 158 250 146 242 132 C222 158 176 176 124 172 C112 204 112 244 112 274 C104 286 88 290 70 282 C80 268 88 250 92 222Z" />
        <path {...strand} d="M236 82 C246 100 246 118 242 132 M200 72 C196 108 170 148 124 172 M160 80 C142 100 128 134 124 172 M280 104 C294 130 298 176 298 214 M104 160 C100 190 102 226 96 262" />
        <path {...shine} strokeWidth={10} d="M126 124 C138 104 156 92 176 86" />
        <path {...shine} strokeWidth={6} d="M256 86 C270 94 282 108 288 124" />
        <g stroke={c.hairO} strokeWidth={3.4} fill="#FFE27A"><rect x={104} y={150} width={40} height={11} rx={5} transform="rotate(-24 124 155)" /><rect x={108} y={168} width={36} height={11} rx={5} transform="rotate(-24 124 173)" /></g>
      </g>
    );
  }
  if (part === "back") return <path {...st} d="M98 206 C78 96 138 62 200 62 C262 62 322 96 302 206 C298 236 280 244 200 244 C120 244 102 236 98 206Z" />;
  return (
    <g>
      <path
        {...st}
        d="M100 200 C92 184 86 160 92 138 C82 134 78 124 80 116 C92 118 98 114 102 106 C98 94 102 82 110 76 C118 84 126 82 134 74 C138 58 154 46 170 48 C168 56 172 60 180 58 C196 38 226 36 242 50 C236 54 238 60 246 62 C268 60 288 74 292 92 C304 94 316 106 318 120 C312 118 308 122 310 130 C318 154 310 182 300 200 C298 184 294 170 286 158 C276 162 266 160 256 152 C250 162 238 168 224 168 C228 160 228 152 224 146 C208 166 184 174 158 172 C164 164 166 156 164 148 C150 164 134 170 118 168 C108 176 102 188 100 200Z"
      />
      <path {...strand} d="M180 58 C172 82 168 116 164 148 M226 66 C234 92 232 122 224 146 M262 80 C270 104 266 130 256 152 M134 74 C122 96 116 124 118 152" />
      <path {...shine} strokeWidth={9} d="M126 112 C134 96 146 86 158 82" />
      <path {...shine} strokeWidth={6} d="M244 82 C256 88 266 98 272 110" />
    </g>
  );
};

const Shoes: React.FC<{ c: string; sole?: string }> = ({ c, sole = "#fff" }) => (
  <g stroke={LINE} strokeWidth={4} strokeLinejoin="round">
    {[1, -1].map((k) => (
      <g key={k} transform={k === 1 ? undefined : "translate(400 0) scale(-1 1)"}>
        <path d="M156 548 L192 548 L193 576 L136 576 C132 562 146 556 156 548Z" fill={c} />
        <path d="M134 575 L194 575 L194 586 L138 586 C133 584 133 579 134 575Z" fill={sole} />
        <path d="M154 560 l10 5 M162 554 l9 5" strokeWidth={2.6} stroke="#A7AFBD" fill="none" />
      </g>
    ))}
  </g>
);

const Body: React.FC<{ who: CharId }> = ({ who }) => {
  const c = LOOK[who];
  const o = { stroke: LINE, strokeWidth: 4.4, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  if (who === "khach")
    return (
      <g>
        <path {...o} fill="#6F9BD8" d="M146 418 L254 418 L250 552 L206 552 L201 462 L194 552 L150 552Z" />
        <path fill="#5480BE" opacity={0.6} d="M214 440 L252 430 L248 550 L232 550Z" />
        <path {...o} fill="#8FB5E8" d="M148 538 L195 538 L194 554 L149 554Z M205 538 L252 538 L251 554 L206 554Z" />
        <Shoes c="#FFFFFF" sole="#F2C94C" />
        <path {...o} fill="#FFFFFF" d="M164 296 L236 296 L246 428 L154 428Z" />
        <path d="M200 372 C190 358 172 366 182 382 L200 398 L218 382 C228 366 210 358 200 372Z" fill="#FF8FA6" />
        <path {...o} fill={c.sleeve} d="M168 292 C146 298 138 310 136 332 L132 440 C146 446 162 446 174 442 L178 340 C178 320 174 304 168 292Z" />
        <path {...o} fill={c.sleeve} d="M232 292 C254 298 262 310 264 332 L268 440 C254 446 238 446 226 442 L222 340 C222 320 226 304 232 292Z" />
        <path d="M134 424 L174 427 M226 427 L267 424" stroke={c.sleeveD} strokeWidth={5} fill="none" />
        <path d="M146 396 L166 398 M234 398 L254 396" {...o} strokeWidth={3} fill="none" />
      </g>
    );
  if (who === "ban" || who === "than") {
    const k = who === "ban" ? ["#D9BE94", "#BF9F70", "#3C4A66", "#8EC1F7", "#74B2F4"] : ["#4A4468", "#353050", "#F2566E", "#FFD58A", "#FFC766"];
    return (
      <g>
        <path {...o} fill={k[0]} d="M144 420 L256 420 L252 552 L206 552 L201 466 L194 552 L148 552Z" />
        <path fill={k[1]} opacity={0.6} d="M216 440 L254 432 L250 550 L234 550Z" />
        <Shoes c={k[2]} />
        <path {...o} fill={c.sleeve} d="M166 292 C142 298 136 314 134 336 L132 432 C176 444 224 444 268 432 L266 336 C264 314 258 298 234 292Z" />
        <path fill={c.sleeveD} opacity={0.4} d="M238 310 C250 350 248 400 240 436 L266 431 L264 336 C262 320 256 308 238 310Z" />
        <path {...o} fill={k[3]} d="M156 296 C160 284 240 284 244 296 C240 318 216 328 200 328 C184 328 160 318 156 296Z" />
        <path {...o} fill="#FFFFFF" d="M178 294 C186 308 214 308 222 294Z" />
        <path {...o} stroke="#fff" strokeWidth={5} fill="none" d="M186 326 L184 356 M214 326 L216 356" />
        <path {...o} fill={k[4]} d="M166 384 L234 384 L246 428 C216 436 184 436 154 428Z" />
        <path d="M133 424 C176 436 224 436 267 424" stroke={c.sleeveD} strokeWidth={4} fill="none" />
      </g>
    );
  }
  return (
    <g>
      <path {...o} fill="#33456E" d="M148 404 L252 404 L250 554 L206 554 L201 456 L194 554 L150 554Z" />
      <path fill="#24335A" opacity={0.65} d="M216 420 L250 414 L248 552 L232 552Z" />
      <Shoes c="#F7F3EC" sole="#46CF94" />
      <path {...o} fill="#FFFFFF" d="M164 294 L236 294 L246 414 L154 414Z" />
      <path {...o} fill={c.sleeve} d="M166 292 C144 298 138 312 136 334 L142 422 C156 428 182 428 196 420 L196 372Z" />
      <path {...o} fill={c.sleeve} d="M234 292 C256 298 262 312 264 334 L258 422 C244 428 218 428 204 420 L204 372Z" />
      <path {...o} fill="#62D3A2" d="M166 292 L158 334 L174 334 L168 344 L196 374 L178 296Z M234 292 L242 334 L226 334 L232 344 L204 374 L222 296Z" />
      <path {...o} fill="#FFFFFF" d="M178 292 L200 316 L188 330 L168 298Z M222 292 L200 316 L212 330 L232 298Z" />
      <path d="M182 320 L200 384 L218 320" stroke="#FFC23C" strokeWidth={5} fill="none" strokeLinejoin="round" />
      <rect x={181} y={380} width={38} height={30} rx={5} fill="#fff" stroke={LINE} strokeWidth={3.6} />
      <text x={200} y={402} textAnchor="middle" fontSize={20} fontWeight={900} fill="#1FA37A" fontFamily="'Be Vietnam Pro', sans-serif">VY</text>
    </g>
  );
};

export type ChibiProps = {
  who: CharId;
  uid: string;
  mood?: Mood;
  arms?: ArmPts;
  front?: boolean; // inner arm drawn over the head (think, phone)
  finger?: boolean;
  prop?: "phone" | "clipboard";
  mouth?: number; // 0..1
  blink?: number; // 0..1
  tilt?: number;
  sway?: number;
  look?: number;
  flip?: boolean;
};

export const Chibi: React.FC<ChibiProps> = ({ who, uid, mood = "smile", arms = POSES.idle, front, finger, prop, mouth = 0, blink = 0, tilt = 0, sway = 0, look = 0, flip }) => {
  const c = LOOK[who];
  const lash = who !== "ban";
  const brow = mood === "worried" || mood === "sad" ? 9 : mood === "wow" ? -8 : mood === "angry" ? -13 : 0;
  const lift = mood === "angry" ? 8 : 0;
  const cock = mood === "smug" ? -11 : 0; // one raised brow
  const inner = <Arm s={[250, 322]} pts={arms.inner} c={c} finger={finger} />;
  const [hx, hy] = arms.inner[1];
  const [ox, oy] = arms.outer[1];
  return (
    <svg viewBox="0 -30 400 630" width="100%" height="100%" style={{ overflow: "visible", display: "block" }}>
      <defs>
        <linearGradient id={`${uid}h`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={c.hairA} />
          <stop offset="1" stopColor={c.hairB} />
        </linearGradient>
        <radialGradient id={`${uid}s`}>
          <stop offset="0" stopColor="#2A2018" stopOpacity={0.32} />
          <stop offset="1" stopColor="#2A2018" stopOpacity={0} />
        </radialGradient>
        <radialGradient id={`${uid}b`}>
          <stop offset="0" stopColor="#FF8C8C" stopOpacity={0.62} />
          <stop offset="1" stopColor="#FF8C8C" stopOpacity={0} />
        </radialGradient>
        <clipPath id={`${uid}f`}>
          <path d="M106 176 C106 92 294 92 294 176 C297 232 262 286 200 288 C138 286 103 232 106 176Z" />
        </clipPath>
      </defs>
      <ellipse cx={200} cy={586} rx={104} ry={15} fill={`url(#${uid}s)`} />
      <g transform={HEAD(tilt)}><Hair who={who} id={uid} part="back" sway={sway} /></g>
      <g transform={BODY}>
      <rect x={180} y={268} width={40} height={36} rx={12} fill={c.shade} stroke={LINE} strokeWidth={4} />
      <Body who={who} />
      <g transform={flip ? "translate(400 0) scale(-1 1)" : undefined}>
        {prop === "clipboard" ? (
          <g transform={`translate(${ox + 6} ${oy - 14}) rotate(-10)`}>
            <rect x={-36} y={-46} width={72} height={90} rx={8} fill="#C98B4E" stroke={LINE} strokeWidth={4} />
            <rect x={-28} y={-34} width={56} height={70} rx={3} fill="#fff" />
            <path d="M-18 -18 h36 M-18 -4 h36 M-18 10 h24" stroke="#A9B4C2" strokeWidth={5} strokeLinecap="round" />
            <rect x={-14} y={-54} width={28} height={16} rx={5} fill="#D7DCE3" stroke={LINE} strokeWidth={3.4} />
          </g>
        ) : null}
        <Arm s={[150, 322]} pts={arms.outer} c={c} />
        {front ? null : inner}
      </g>
      </g>
      <g transform={HEAD(tilt)}>
        {who === "vy" ? null : [100, 300].map((x) => (
          <g key={x}>
            <ellipse cx={x} cy={214} rx={15} ry={20} fill={c.skin} stroke={LINE} strokeWidth={4.2} />
            <path d={`M${x} 204 q${x < 200 ? -7 : 7} 10 0 18`} fill="none" stroke={c.shade} strokeWidth={4} strokeLinecap="round" />
          </g>
        ))}
        <path d="M106 176 C106 92 294 92 294 176 C297 232 262 286 200 288 C138 286 103 232 106 176Z" fill={c.skin} stroke={LINE} strokeWidth={4.6} />
        <g clipPath={`url(#${uid}f)`}>
          <path d="M96 90 H304 V182 C280 166 262 180 236 176 C210 188 170 188 140 186 C120 184 108 194 96 206Z" fill={c.shade} opacity={0.5} />
        </g>
        <ellipse cx={132} cy={246} rx={25} ry={16} fill={`url(#${uid}b)`} />
        <ellipse cx={268} cy={246} rx={25} ry={16} fill={`url(#${uid}b)`} />
        <path d="M124 246 l5 -7 M133 247 l5 -7 M262 247 l5 -7 M271 246 l5 -7" stroke="#F0797F" strokeWidth={2.8} strokeLinecap="round" opacity={0.65} />
        <Eye x={156} id={`${uid}l`} c={c} mood={mood} blink={blink} lash={lash} out={-1} look={look} />
        <Eye x={244} id={`${uid}r`} c={c} mood={mood} blink={blink} lash={lash} out={1} look={look} />
        <path d="M197 236 q4 4 7 0" fill="none" stroke={c.shade} strokeWidth={4.4} strokeLinecap="round" />
        <Mouth id={uid} mood={mood} m={mouth} />
        <Hair who={who} id={uid} part="front" sway={sway} />
        <g fill="none" stroke={c.hairO} strokeWidth={who === "ban" ? 7.5 : 5} strokeLinecap="round" opacity={0.92}>
          <path d={`M138 ${171 + brow * 0.9 + lift} Q152 ${163 - Math.abs(brow) * 0.2 + (mood === "wow" ? -8 : 0) + lift * 1.6} 170 ${170 - brow + lift}`} transform={`translate(0 ${mood === "smug" ? 8 : 0})`} />
          <path d={`M262 ${171 + brow * 0.9 + lift} Q248 ${163 - Math.abs(brow) * 0.2 + (mood === "wow" ? -8 : 0) + lift * 1.6} 230 ${170 - brow + lift}`} transform={`translate(0 ${cock})`} />
        </g>
        {who === "ban" ? (
          <g fill="rgba(255,255,255,0.14)" stroke="#2B3350" strokeWidth={5}>
            <rect x={121} y={178} width={68} height={62} rx={27} />
            <rect x={211} y={178} width={68} height={62} rx={27} />
            <path d="M189 204 Q200 197 211 204" fill="none" />
          </g>
        ) : null}
        {who === "than" ? <g fill="none" stroke="#E2A32B" strokeWidth={5}><circle cx={97} cy={246} r={12} /><circle cx={303} cy={246} r={12} /></g> : null}
        {mood === "angry" ? <g stroke="#E8353C" strokeWidth={7} fill="none" strokeLinecap="round" transform="translate(276 118)"><circle r={27} fill="#fff" stroke="none" opacity={0.92} /><path d="M-6 -20 Q-5 -6 -20 -6 M6 -20 Q5 -6 20 -6 M-6 20 Q-5 6 -20 6 M6 20 Q5 6 20 6" /></g> : null}
        {mood === "sad" ? <g fill="#8FD0FF" stroke="#4A90C8" strokeWidth={2.6}><path d="M136 236 C128 250 128 262 136 264 C144 262 144 250 136 236Z" /><path d="M264 240 C256 254 256 266 264 268 C272 266 272 254 264 240Z" /></g> : null}
        {mood === "worried" ? <path d="M286 150 C276 166 274 176 284 180 C296 182 298 168 286 150Z" fill="#9ED8FF" stroke="#4A90C8" strokeWidth={3} /> : null}
      </g>
      {front ? (
        <g transform={`${BODY}${flip ? " translate(400 0) scale(-1 1)" : ""}`}>
          {prop === "phone" ? <rect x={hx - 16} y={hy - 74} width={32} height={96} rx={9} fill="#26324A" stroke={LINE} strokeWidth={3.6} transform={`rotate(8 ${hx} ${hy})`} /> : null}
          {inner}
        </g>
      ) : null}
    </svg>
  );
};

// Contact sheet of the cast: npx remotion still src/index.ts CastSheet out.png
export const CastSheet: React.FC = () => {
  const cells: (Partial<ChibiProps> & { who: CharId })[] = [
    { who: "khach" }, { who: "ban", flip: true }, { who: "vy", flip: true, prop: "clipboard", arms: POSES.clipboard, finger: true, mouth: 0.6 },
    { who: "khach", mood: "worried", arms: POSES.think, front: true }, { who: "ban", flip: true, mood: "happy", arms: POSES.wave }, { who: "vy", flip: true, mood: "happy", arms: POSES.wave },
    { who: "khach", mood: "wow", arms: POSES.cheer, mouth: 0.8 }, { who: "ban", flip: true, arms: POSES.open, mouth: 0.9 }, { who: "khach", arms: POSES.phone, front: true, prop: "phone", mouth: 0.3 },
    { who: "than", flip: true, mood: "smug", arms: POSES.hip }, { who: "than", flip: true, mood: "angry", arms: POSES.point, finger: true, mouth: 0.8 }, { who: "than", flip: true, mood: "sad", arms: POSES.idle },
    { who: "khach", mood: "angry", arms: POSES.cheer, mouth: 0.9 }, { who: "than", flip: true }, { who: "than", flip: true, mood: "happy", arms: POSES.wave },
  ];
  return (
    <div style={{ width: "100%", height: "100%", background: "#F3EEE3", display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10, padding: 20, boxSizing: "border-box" }}>
      {cells.map((x, i) => <div key={i} style={{ minHeight: 0 }}><Chibi {...x} uid={`k${i}`} /></div>)}
    </div>
  );
};
