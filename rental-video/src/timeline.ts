export const FPS = 30;
export const GAP = 8; // khoảng nghỉ giữa hai câu (make.py dùng cùng giá trị)

export type TimedScene = {
  id: string;
  audio: string;
  seconds: number;
  text: string;
  from: number;
  dur: number;
};
