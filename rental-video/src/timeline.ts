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
  bubble?: string;
  from: number;
  dur: number;
};
