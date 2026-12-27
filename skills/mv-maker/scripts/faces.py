"""Face detection shared by the reframe tracker, mv critique, thumbnail scoring, scene scoring and cut-outs.

YuNet (OpenCV's FaceDetectorYN, a 230 KB ONNX model shipped in ../models, MIT licence) first: it finds small, tilted
and side-on faces that the Haar cascade misses, and gives five landmarks (eyes, nose tip, mouth corners), so a face
looking at the camera can be told from one turned away. Without FaceDetectorYN (OpenCV < 4.5.4) or the model file it
falls back to the Haar cascades (frontal, optionally profile); without those, no faces. Standard library at import time.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

MODEL = Path(__file__).resolve().parents[1] / "models" / "face_detection_yunet_2023mar.onnx"
SCORE = 0.7               # YuNet confidence floor (0.6 let a necklace through on a real MV)
NMS = 0.3

_lock = threading.Lock()  # one detector object, re-sized per frame: never used from two threads at once
_state: dict = {}


@dataclass(frozen=True)
class Face:
    x: int
    y: int
    w: int
    h: int
    score: float = 1.0
    turned: bool = False         # Haar profile cascade hit
    marks: tuple | None = None   # YuNet only: (right eye, left eye, nose, right mouth, left mouth), each (x, y)

    @property
    def box(self) -> tuple[int, int, int, int]:
        return self.x, self.y, self.w, self.h

    @property
    def area(self) -> int:
        return self.w * self.h

    @property
    def centre(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h / 2

    @property
    def frontal(self) -> bool:
        """Looking roughly at the camera. Haar: whichever cascade found it."""
        if not self.marks:
            return not self.turned
        return frontal(self.marks, self.w)


def frontal(marks, width: float) -> bool:
    """Both eyes visible and apart, the nose between them, eyes above the nose above the mouth."""
    (rx, ry), (lx, ly), (nx, ny), (mrx, mry), (mlx, mly) = marks
    lo, hi = min(rx, lx), max(rx, lx)
    span = hi - lo
    if span < 0.28 * width:                       # eyes almost on top of each other: a profile
        return False
    if not lo + 0.15 * span <= nx <= hi - 0.15 * span:
        return False
    return max(ry, ly) < ny < (mry + mly) / 2


def backend() -> str | None:
    """'yunet', 'haar' or None - what detect() will use on this machine."""
    with _lock:
        return _backend()


def _backend():
    if "kind" in _state:
        return _state["kind"]
    kind = None
    try:
        import cv2
    except ImportError:
        _state["kind"] = None
        return None
    if hasattr(cv2, "FaceDetectorYN") and MODEL.exists():
        log = getattr(getattr(cv2, "utils", None), "logging", None)
        level = log.getLogLevel() if log else None
        try:
            if log:   # OpenCV 5 warns that its new graph engine ignores the default target; harmless
                log.setLogLevel(log.LOG_LEVEL_ERROR)
            _state["yn"] = cv2.FaceDetectorYN.create(str(MODEL), "", (320, 320), SCORE, NMS, 50)
            kind = "yunet"
        except Exception:  # noqa: BLE001 - a broken build or model file: use Haar
            kind = None
        finally:
            if log:
                log.setLogLevel(level)
    if kind is None and hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
        cs = [cv2.CascadeClassifier(cv2.data.haarcascades + n)
              for n in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml")]
        if not cs[0].empty():
            _state["haar"] = cs
            kind = "haar"
    _state["kind"] = kind
    return kind


def detect(img, rgb: bool = False, min_size: int = 0, profile: bool = False, score: float = SCORE) -> list[Face]:
    """Faces in an image (H x W x 3 uint8, BGR unless rgb=True; grey also accepted), biggest first.
    min_size: smallest face side in pixels. profile: with the Haar fallback, also run the profile cascade
    (YuNet finds side-on faces by itself)."""
    import cv2
    import numpy as np
    if img is None or img.size == 0:
        return []
    with _lock:
        kind = _backend()
        if kind == "yunet":
            im = img
            if im.ndim == 2:
                im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
            elif rgb:
                im = cv2.cvtColor(im, cv2.COLOR_RGB2BGR)
            h, w = im.shape[:2]
            yn = _state["yn"]
            yn.setInputSize((w, h))
            yn.setScoreThreshold(score)
            _, res = yn.detect(np.ascontiguousarray(im))
            out = []
            for r in (res if res is not None else []):
                x, y, fw, fh = (int(round(v)) for v in r[:4])
                x, y = max(0, x), max(0, y)
                fw, fh = min(fw, w - x), min(fh, h - y)
                if fw <= 0 or fh <= 0 or min(fw, fh) < min_size:
                    continue
                marks = tuple((float(r[4 + 2 * k]), float(r[5 + 2 * k])) for k in range(5))
                out.append(Face(x, y, fw, fh, float(r[14]), marks=marks))
        elif kind == "haar":
            g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY if rgb else cv2.COLOR_BGR2GRAY)
            ms = (max(18, min_size),) * 2
            out = [Face(*(int(v) for v in f)) for f in _state["haar"][0].detectMultiScale(g, 1.1, 5, minSize=ms)]
            if profile and not _state["haar"][1].empty():
                out += [Face(*(int(v) for v in f), score=0.8, turned=True)
                        for f in _state["haar"][1].detectMultiScale(g, 1.1, 5, minSize=ms)]
        else:
            return []
    return sorted(out, key=lambda f: -f.area)
