export const FPS = 30;
export const GAP = 8; // khoảng nghỉ giữa hai câu (make.py dùng cùng giá trị)

export type TimedScene = {
  id: string;
  audio: string;
  seconds: number;
  text: string;
  who?: string; // tên người nói, hiện cạnh phụ đề
  whoTone?: string;
  // duo style: who acts how while this line is spoken (see SKILL.md)
  mouth?: string; // one digit 0-9 per frame, loudness of the voice
  mood?: string;
  pose?: string;
  other?: { mood?: string; pose?: string; emote?: string };
  emote?: string;
  others?: Record<string, { mood?: string; pose?: string; emote?: string }>;
  pause?: number; // seconds of silence after the line
  count?: boolean;
  overlap?: number; // frames the next line starts before this one ends
  bubble?: string;
  from: number;
  dur: number;
};
