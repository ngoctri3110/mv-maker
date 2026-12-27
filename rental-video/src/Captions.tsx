import React, { useMemo } from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { C, clamp, fontFamily, SAFE } from "./theme";
import { GAP, TimedScene } from "./timeline";

type Word = { text: string; start: number; end: number };
type Page = { words: Word[]; start: number; end: number; who?: string; whoTone?: string };

const MAX_WORDS = 5;

// Chia thời lượng câu thoại cho từng từ theo độ dài chữ, cộng quãng nghỉ ở dấu câu.
const buildPages = (scene: TimedScene): Page[] => {
  const tokens = scene.text.split(/\s+/).filter(Boolean);
  const weights = tokens.map((t) => {
    const letters = t.replace(/[.,!?]/g, "").length;
    const pause = /[.!?]$/.test(t) ? 4 : /,$/.test(t) ? 2 : 0;
    return letters + 1 + pause;
  });
  const total = weights.reduce((a, b) => a + b, 0);
  const span = scene.dur * 0.96;

  let acc = 0;
  const words: Word[] = tokens.map((text, i) => {
    const start = scene.from + (acc / total) * span;
    acc += weights[i];
    return { text, start, end: scene.from + (acc / total) * span };
  });

  const clauses: Word[][] = [];
  let current: Word[] = [];
  for (const w of words) {
    current.push(w);
    if (/[.,!?]$/.test(w.text)) {
      clauses.push(current);
      current = [];
    }
  }
  if (current.length) clauses.push(current);

  const pages: Page[] = [];
  for (const clause of clauses) {
    const count = Math.ceil(clause.length / MAX_WORDS);
    const size = Math.ceil(clause.length / count);
    for (let i = 0; i < clause.length; i += size) {
      const chunk = clause.slice(i, i + size);
      pages.push({ words: chunk, start: chunk[0].start, end: 0, who: scene.who, whoTone: scene.whoTone });
    }
  }
  pages.forEach((p, i) => {
    p.end = i < pages.length - 1 ? pages[i + 1].start : scene.from + scene.dur + GAP;
  });
  return pages;
};

export const Captions: React.FC<{ scenes: TimedScene[]; pill?: boolean; top?: number }> = ({ scenes, pill, top = 1436 }) => {
  const frame = useCurrentFrame();
  const pages = useMemo(() => scenes.flatMap(buildPages), [scenes]);
  // the latest page wins: with overlapping lines the new speaker takes over the caption
  const page = [...pages].reverse().find((p) => frame >= p.start && frame < p.end);
  if (!page) return null;

  const color = page.whoTone && page.whoTone in C ? C[page.whoTone as keyof typeof C] : C.accentDeep;
  if (pill)
    return (
      <div style={{ position: "absolute", left: 0, right: 0, top, display: "flex", justifyContent: "center", fontFamily }}>
        <div
          style={{
            display: "flex", gap: 12, padding: "12px 30px", borderRadius: 22, background: "#FFFFFF", boxShadow: "0 8px 26px rgba(20,32,46,0.16)",
            fontWeight: 800, fontSize: 44, lineHeight: 1.2, whiteSpace: "nowrap",
            scale: interpolate(frame, [page.start, page.start + 5], [0.94, 1], { ...clamp, easing: Easing.out(Easing.back(2)) }),
          }}
        >
          {page.words.map((w, i) => (
            <span key={i} style={{ color: frame >= w.start && frame < w.end ? color : C.ink }}>{w.text}</span>
          ))}
        </div>
      </div>
    );
  return (
    <>
    {page.who ? (
      <div style={{ position: "absolute", left: 0, right: 0, top: 1240, display: "flex", justifyContent: "center" }}>
        <div style={{ fontFamily, fontWeight: 800, fontSize: 30, color: "#fff", background: color, padding: "4px 22px", borderRadius: 24, border: "4px solid #fff" }}>
          {page.who}
        </div>
      </div>
    ) : null}
    <div
      style={{
        position: "absolute",
        left: SAFE.captionSide,
        right: SAFE.captionSide,
        top: 1288,
        height: 130,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        flexWrap: "wrap",
        columnGap: 16,
        fontFamily,
        fontWeight: 800,
        fontSize: 58,
        lineHeight: 1.1,
        textAlign: "center",
        WebkitTextStroke: "12px #FFFFFF",
        paintOrder: "stroke fill",
        scale: interpolate(frame, [page.start, page.start + 5], [0.92, 1], {
          ...clamp,
          easing: Easing.out(Easing.back(2)),
        }),
      }}
    >
      {page.words.map((w, i) => (
        <span key={i} style={{ color: frame >= w.start && frame < w.end ? color : C.ink }}>
          {w.text}
        </span>
      ))}
    </div>
    </>
  );
};
