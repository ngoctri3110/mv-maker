import { loadFont } from "@remotion/google-fonts/BeVietnamPro";

export const { fontFamily } = loadFont("normal", {
  weights: ["500", "700", "800", "900"],
  subsets: ["vietnamese", "latin"],
});

export const C = {
  land: "#EEF0EB",
  road: "#FFFFFF",
  roadEdge: "#D5D9DD",
  water: "#BCD8EE",
  ink: "#15171C",
  dim: "#6B7280",
  card: "#FFFFFF",
  accent: "#FFB300",
  accentDeep: "#E08A00",
  hot: "#E8453C",
  green: "#1FA37A",
  blue: "#2F7DE1",
  purple: "#7A4FD6",
  pink: "#D63F8C",
};

// Vùng bị giao diện TikTok/Shorts che trên khung 1080x1920.
export const SAFE = {
  top: 130,
  bottom: 330,
  rightRail: 150,
  rightRailFrom: 760,
  captionSide: 90,
};

export const clamp = {
  extrapolateLeft: "clamp",
  extrapolateRight: "clamp",
} as const;
