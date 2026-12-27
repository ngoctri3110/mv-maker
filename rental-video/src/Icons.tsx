import React from "react";

// Hình minh họa phẳng tự vẽ, hộp 100x100.
export type IconName =
  | "ac" | "fridge" | "wardrobe" | "bed" | "sun" | "solar" | "elevator" | "finger" | "clock"
  | "washer" | "line" | "bolt" | "drop" | "service" | "scooter" | "home" | "mall" | "school"
  | "market" | "plane" | "court" | "check" | "sparkle" | "chat" | "pin" | "hospital" | "park" | "supermarket"
  | "money" | "tv" | "kitchen" | "sink" | "shower" | "balcony";

const S = { stroke: "#15171C", strokeWidth: 4, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };

const shapes: Record<IconName, React.ReactNode> = {
  ac: (
    <g {...S}>
      <rect x="8" y="22" width="84" height="34" rx="8" fill="#FFFFFF" />
      <rect x="18" y="44" width="64" height="5" rx="2" fill="#CFE6FF" />
      <circle cx="80" cy="32" r="3" fill="#1FA37A" stroke="none" />
      <path d="M30 64 q-4 8 0 16 M50 64 q-4 8 0 16 M70 64 q-4 8 0 16" fill="none" stroke="#2F7DE1" />
    </g>
  ),
  fridge: (
    <g {...S}>
      <rect x="26" y="8" width="48" height="84" rx="7" fill="#9AA3AE" />
      <line x1="26" y1="40" x2="74" y2="40" />
      <line x1="64" y1="18" x2="64" y2="30" />
      <line x1="64" y1="50" x2="64" y2="68" />
    </g>
  ),
  wardrobe: (
    <g {...S}>
      <rect x="14" y="10" width="72" height="80" rx="5" fill="#FFFFFF" />
      <line x1="50" y1="10" x2="50" y2="90" />
      <circle cx="44" cy="50" r="2.5" fill="#15171C" />
      <circle cx="56" cy="50" r="2.5" fill="#15171C" />
      <path d="M24 26 l6 -6 l6 6 z" fill="#FFB300" />
    </g>
  ),
  bed: (
    <g {...S}>
      <rect x="10" y="30" width="16" height="50" rx="4" fill="#FFFFFF" />
      <rect x="22" y="52" width="70" height="20" rx="5" fill="#3E7A5E" />
      <rect x="28" y="42" width="22" height="12" rx="5" fill="#E9F2EC" />
      <line x1="22" y1="72" x2="22" y2="84" />
      <line x1="90" y1="72" x2="90" y2="84" />
    </g>
  ),
  sun: (
    <g {...S}>
      <circle cx="50" cy="50" r="18" fill="#FFB300" />
      {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
        <line key={a} x1="50" y1="20" x2="50" y2="10" transform={`rotate(${a} 50 50)`} stroke="#E08A00" />
      ))}
    </g>
  ),
  solar: (
    <g {...S}>
      <path d="M10 70 L30 34 L90 34 L70 70 Z" fill="#2F5FA8" />
      <path d="M17 58 L77 58 M23 46 L83 46 M50 34 L30 70 M70 34 L50 70" stroke="#9CC3FF" strokeWidth="2.5" />
      <rect x="62" y="12" width="30" height="16" rx="8" fill="#E9EDF2" />
      <line x1="40" y1="70" x2="40" y2="88" />
      <line x1="64" y1="70" x2="64" y2="88" />
    </g>
  ),
  elevator: (
    <g {...S}>
      <rect x="16" y="8" width="68" height="84" rx="6" fill="#D9DEE5" />
      <rect x="24" y="26" width="52" height="60" fill="#FFFFFF" />
      <line x1="50" y1="26" x2="50" y2="86" />
      <path d="M38 13 l5 6 h-10 z M62 21 l5 -6 h-10 z" fill="#15171C" strokeWidth="2" />
    </g>
  ),
  finger: (
    <g fill="none" stroke="#1FA37A" strokeWidth="4.5" strokeLinecap="round">
      <path d="M30 40 a20 20 0 0 1 40 0 v12" />
      <path d="M38 42 a12 12 0 0 1 24 0 v18 q0 10 -6 18" />
      <path d="M50 42 v22 q0 10 -8 20" />
      <path d="M30 50 v10 q0 10 -4 16" />
      <path d="M70 62 q0 14 -6 24" />
      <path d="M22 30 a32 32 0 0 1 56 0" />
    </g>
  ),
  clock: (
    <g {...S}>
      <circle cx="50" cy="50" r="38" fill="#FFFFFF" />
      <path d="M50 26 V50 L66 60" fill="none" stroke="#E8453C" strokeWidth="5" />
      <text x="50" y="86" fontSize="15" fontWeight="900" textAnchor="middle" stroke="none" fill="#15171C">24/7</text>
    </g>
  ),
  washer: (
    <g {...S}>
      <rect x="16" y="8" width="68" height="84" rx="8" fill="#FFFFFF" />
      <line x1="16" y1="26" x2="84" y2="26" />
      <circle cx="28" cy="17" r="3" fill="#15171C" />
      <circle cx="50" cy="58" r="24" fill="#CFE6FF" />
      <path d="M30 62 q10 -8 20 0 t20 0" fill="none" stroke="#2F7DE1" />
    </g>
  ),
  line: (
    <g {...S}>
      <line x1="8" y1="22" x2="92" y2="22" />
      <path d="M16 22 h22 v34 l-6 -4 l-5 4 l-5 -4 l-6 4 z" fill="#FFB300" />
      <path d="M46 22 h18 l4 10 h-6 v30 h-14 v-30 h-6 z" fill="#2F7DE1" />
      <path d="M72 22 h16 v24 h-16 z" fill="#D63F8C" />
    </g>
  ),
  bolt: <path d="M56 6 L22 56 H46 L40 94 L78 40 H54 Z" fill="#FFB300" stroke="#15171C" strokeWidth="4" strokeLinejoin="round" />,
  drop: <path d="M50 8 C50 8 20 46 20 64 a30 30 0 0 0 60 0 C80 46 50 8 50 8 Z" fill="#2F7DE1" stroke="#15171C" strokeWidth="4" />,
  service: (
    <g {...S}>
      <path d="M22 54 h56 l-6 30 h-44 z" fill="#FFFFFF" />
      <path d="M34 54 v-16 a16 16 0 0 1 32 0 v16" fill="none" />
      <path d="M46 70 l4 4 l8 -10" fill="none" stroke="#1FA37A" />
    </g>
  ),
  scooter: (
    <g {...S}>
      <circle cx="24" cy="72" r="12" fill="#FFFFFF" />
      <circle cx="78" cy="72" r="12" fill="#FFFFFF" />
      <path d="M24 72 h30 l10 -26 h14" fill="none" />
      <path d="M34 60 q-2 -16 18 -16 h8 l-6 22 z" fill="#E8453C" />
      <path d="M70 46 l8 26 M66 32 h14" fill="none" />
    </g>
  ),
  home: (
    <g {...S}>
      <path d="M14 48 L50 16 L86 48" fill="none" />
      <path d="M24 42 V84 H76 V42" fill="#FFFFFF" />
      <rect x="42" y="58" width="16" height="26" fill="#FFB300" />
    </g>
  ),
  mall: (
    <g {...S}>
      <path d="M14 34 H86 L80 88 H20 Z" fill="#D63F8C" />
      <path d="M36 34 v-8 a14 14 0 0 1 28 0 v8" fill="none" />
    </g>
  ),
  school: (
    <g {...S}>
      <path d="M8 40 L50 20 L92 40 L50 60 Z" fill="#2F7DE1" />
      <path d="M26 50 v20 q24 14 48 0 v-20" fill="#FFFFFF" />
      <line x1="88" y1="42" x2="88" y2="66" />
    </g>
  ),
  market: (
    <g {...S}>
      <path d="M12 38 L22 16 H78 L88 38 Z" fill="#1FA37A" />
      <rect x="18" y="38" width="64" height="46" fill="#FFFFFF" />
      <rect x="40" y="56" width="20" height="28" fill="#FFB300" />
    </g>
  ),
  plane: (
    <path
      d="M50 8 c5 0 6 8 6 14 v18 l32 18 v8 l-32 -8 v18 l10 8 v6 l-16 -4 l-16 4 v-6 l10 -8 v-18 l-32 8 v-8 l32 -18 v-18 c0 -6 1 -14 6 -14 z"
      fill="#7A4FD6"
      stroke="#15171C"
      strokeWidth="3.5"
      strokeLinejoin="round"
    />
  ),
  court: (
    <g {...S}>
      <path d="M12 36 L50 14 L88 36 Z" fill="#E8453C" />
      <rect x="18" y="36" width="64" height="8" fill="#FFFFFF" />
      {[26, 42, 58, 74].map((x) => (
        <line key={x} x1={x} y1="46" x2={x} y2="78" strokeWidth="6" />
      ))}
      <rect x="12" y="78" width="76" height="8" fill="#FFFFFF" />
    </g>
  ),
  check: (
    <g>
      <circle cx="50" cy="50" r="42" fill="#1FA37A" />
      <path d="M30 52 L44 66 L72 36" fill="none" stroke="#FFFFFF" strokeWidth="10" strokeLinecap="round" strokeLinejoin="round" />
    </g>
  ),
  sparkle: (
    <path d="M50 6 L58 42 L94 50 L58 58 L50 94 L42 58 L6 50 L42 42 Z" fill="#FFB300" stroke="#15171C" strokeWidth="3.5" strokeLinejoin="round" />
  ),
  chat: (
    <g {...S}>
      <path d="M14 20 h72 a8 8 0 0 1 8 8 v36 a8 8 0 0 1 -8 8 h-40 l-18 16 v-16 h-14 a8 8 0 0 1 -8 -8 v-36 a8 8 0 0 1 8 -8 z" fill="#2F7DE1" />
      <circle cx="32" cy="46" r="5" fill="#FFFFFF" stroke="none" />
      <circle cx="50" cy="46" r="5" fill="#FFFFFF" stroke="none" />
      <circle cx="68" cy="46" r="5" fill="#FFFFFF" stroke="none" />
    </g>
  ),
  hospital: (
    <g {...S}>
      <rect x="14" y="24" width="72" height="64" rx="6" fill="#FFFFFF" />
      <rect x="38" y="8" width="24" height="20" rx="3" fill="#FFFFFF" />
      <path d="M50 36 v28 M36 50 h28" stroke="#E8453C" strokeWidth="9" />
      <rect x="40" y="72" width="20" height="16" fill="#CFE6FF" />
    </g>
  ),
  park: (
    <g {...S}>
      <rect x="44" y="56" width="12" height="34" fill="#8A5A3B" />
      <circle cx="50" cy="38" r="28" fill="#3FA34D" />
      <circle cx="38" cy="32" r="6" fill="#6CC46F" stroke="none" />
      <line x1="10" y1="90" x2="90" y2="90" />
    </g>
  ),
  supermarket: (
    <g {...S}>
      <path d="M8 18 h12 l10 46 h50 l8 -32 H26" fill="none" />
      <path d="M26 32 H88 l-8 32 H30 Z" fill="#FFB300" />
      <circle cx="36" cy="80" r="7" fill="#FFFFFF" />
      <circle cx="74" cy="80" r="7" fill="#FFFFFF" />
    </g>
  ),
  money: (
    <g {...S}>
      <rect x="8" y="26" width="84" height="48" rx="6" fill="#1FA37A" />
      <circle cx="50" cy="50" r="13" fill="#FFFFFF" />
      <path d="M50 42 v16" />
      <circle cx="22" cy="50" r="3" fill="#FFFFFF" stroke="none" />
      <circle cx="78" cy="50" r="3" fill="#FFFFFF" stroke="none" />
    </g>
  ),
  tv: (
    <g {...S}>
      <rect x="6" y="18" width="88" height="54" rx="6" fill="#2B2F38" />
      <path d="M18 62 L42 28" stroke="#8FA3BF" />
      <path d="M50 72 v14 M30 88 h40" />
    </g>
  ),
  kitchen: (
    <g {...S}>
      <path d="M14 44 h62 v26 a14 14 0 0 1 -14 14 H28 a14 14 0 0 1 -14 -14 Z" fill="#E8453C" />
      <path d="M76 50 h16 M10 44 h70" />
      <path d="M32 32 q-6 -8 0 -16 M48 32 q-6 -8 0 -16 M64 32 q-6 -8 0 -16" fill="none" />
    </g>
  ),
  sink: (
    <g {...S}>
      <path d="M58 52 V26 a14 14 0 0 0 -28 0 v8" fill="none" strokeWidth="8" />
      <path d="M8 52 h84 l-8 34 H16 Z" fill="#CFD6DE" />
    </g>
  ),
  shower: (
    <g {...S}>
      <path d="M18 92 V24 a14 14 0 0 1 14 -14 h18 a14 14 0 0 1 14 14 v6" fill="none" />
      <path d="M42 46 a22 18 0 0 1 44 0 Z" fill="#CFD6DE" />
      <path d="M48 58 v10 M64 58 v10 M80 58 v10 M56 76 v10 M72 76 v10" stroke="#2F7DE1" />
    </g>
  ),
  balcony: (
    <g {...S}>
      <rect x="24" y="8" width="52" height="50" fill="#BFE3FF" />
      <path d="M50 8 v50" />
      <path d="M6 54 h88 M10 54 v36 M26 54 v36 M42 54 v36 M58 54 v36 M74 54 v36 M90 54 v36 M6 90 h88" />
    </g>
  ),
  pin: (
    <g {...S}>
      <path d="M50 94 C50 94 16 58 16 38 a34 34 0 0 1 68 0 C84 58 50 94 50 94 Z" fill="#E8453C" />
      <circle cx="50" cy="38" r="13" fill="#FFFFFF" />
    </g>
  ),
};

export const Icon: React.FC<{ name: IconName; size: number; style?: React.CSSProperties }> = ({ name, size, style }) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={{ overflow: "visible", ...style }}>
    {shapes[name]}
  </svg>
);
