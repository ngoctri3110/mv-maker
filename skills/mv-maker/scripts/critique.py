"""mv critique: watch a rendered edit like a director and list what would make viewers scroll away - with fixes.

Measured on the render itself (the master video) and on the cached shot files (the same picture before the lyrics
are burned in), against the song's own energy:
  energy    a static shot on a loud part / a busy shot on a quiet part (picture activity vs music level, per shot)
  dead      2.5 s+ where nothing changes on screen (no cut, no motion, no new lyric)
  hook      the first 3 s: cuts, activity vs the rest, text on screen early
  readable  lyric contrast against what is behind it, and busy backgrounds behind text
  face      lyrics covering a face
  repeat    two neighbouring shots that look the same (reads as a jump cut)
  colour    a hard brightness / colour jump between two shots without a transition
Safe fixes go to fixes.yaml (merged over storyboard shots at render time, delete it to undo); the rest are suggestions.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

FPS = 10          # analysis rate of the master
W = 96            # analysis width


def _frame(video: Path, t: float, width: int | None = None):
    """One RGB frame (numpy) at t seconds, or None."""
    import numpy as np
    import cv2
    vf = ["-vf", f"scale={width}:-2"] if width else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(video), "-frames:v", "1", *vf,
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    im = cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR)
    return None if im is None else cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def activity(video: Path):
    """Per analysis frame: picture change (0..1, frame difference + optical-flow motion), and the luma series."""
    import numpy as np
    import trend as TR
    rgb = TR.frames(video, FPS, W, dur=3600)
    if len(rgb) < 2:
        return np.zeros(0), np.zeros(0)
    zoom, tx, ty, mag = TR.flow_stats(rgb, set())
    g = rgb.astype(np.float32).mean(axis=3)
    diff = np.zeros(len(g), np.float32)
    diff[1:] = np.abs(g[1:] - g[:-1]).mean(axis=(1, 2)) / 255
    act = np.clip(diff * 4 + mag * 25 + np.abs(zoom) * 10, 0, 1)
    return act, TR.luma_series(rgb)


def ranks(vals: list[float]) -> list[float]:
    """Percentile rank 0..1 of each value."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    out = [0.0] * len(vals)
    for r, i in enumerate(order):
        out[i] = r / max(len(vals) - 1, 1)
    return out


def shot_energy(shots: list[dict], level, fps: int, song0: float) -> list[float]:
    """Mean music level over each shot (level = per-frame array on the audio-file timeline)."""
    out = []
    for sh in shots:
        a, b = int((song0 + sh["start"]) * fps), int((song0 + sh["end"]) * fps)
        seg = level[max(a, 0):max(b, a + 1)]
        out.append(float(seg.mean()) if len(seg) else 0.0)
    return out


def energy_issues(shots: list[dict], music: list[float], act, s0: float) -> list[dict]:
    """Static shot on a loud part, busy shot on a quiet part (ranks within this song / this edit)."""
    import numpy as np
    vis = []
    for sh in shots:
        a, b = int((sh["start"] - s0) * FPS), int((sh["end"] - s0) * FPS)
        seg = act[max(a + 1, 0):max(b - 1, a + 2)]        # inside the shot, not the cut itself
        cut_rate = 1.0 / max(sh["end"] - sh["start"], 0.2)
        vis.append(0.75 * (float(np.median(seg)) if len(seg) else 0.0) + 0.25 * min(cut_rate / 3, 1))
    mr, vr = ranks(music), ranks(vis)
    out = []
    for sh, m, v, raw in zip(shots, mr, vr, vis):
        if sh["end"] - sh["start"] < 0.8:
            continue
        if m >= 0.7 and v <= 0.3 and raw < 0.12:
            out.append({"kind": "energy", "shot": sh["id"], "at": sh["start"], "severity": 2 if m >= 0.85 else 1,
                        "what": f"static picture on a loud part (music {m:.0%}, picture {v:.0%})",
                        "suggest": "beat_fx zoom / shake, a camera push, a moving clip, or split it into two shots",
                        "fix": {"beat_fx": ["zoom"]} if not sh.get("beat_fx") else None})
        elif m <= 0.25 and v >= 0.85:
            out.append({"kind": "energy", "shot": sh["id"], "at": sh["start"], "severity": 1,
                        "what": f"busy picture on a quiet part (music {m:.0%}, picture {v:.0%})",
                        "suggest": "a calmer clip, slow motion (speed 0.6) or a longer, still shot", "fix": None})
    return out


def dead_zones(act, s0: float, cut_times: list[float], lyric_starts: list[float], span: float = 2.5) -> list[dict]:
    """Stretches of `span` seconds or more where the picture barely changes and nothing new appears."""
    import numpy as np
    if not len(act):
        return []
    thr = max(0.035, float(np.percentile(act, 20)))
    quiet = act < thr
    events = sorted(cut_times + lyric_starts)
    out, i, n = [], 0, len(act)
    while i < n:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j < n and quiet[j]:
            j += 1
        a, b = s0 + i / FPS, s0 + j / FPS
        # split the quiet stretch at cuts / new lyric lines - each brings something new
        pts = [a] + [e for e in events if a < e < b] + [b]
        for x, y in zip(pts, pts[1:]):
            if y - x >= span:
                out.append({"kind": "dead", "at": round(x, 2), "end": round(y, 2), "severity": 2 if y - x >= 4 else 1,
                            "what": f"{y - x:.1f}s with almost no change on screen",
                            "suggest": "cut in another shot, add a camera move or beat_fx, or a lyric / caption beat"})
        i = j
    return out


def hook_issues(shots: list[dict], act, s0: float, text_start: float | None) -> list[dict]:
    import numpy as np
    k = int(3 * FPS)
    if len(act) <= k + FPS:
        return []
    cuts = sum(1 for sh in shots[1:] if sh["start"] - s0 < 3.0)
    ratio = float(act[:k].mean() / max(act[k:].mean(), 1e-6))
    probs = []
    if cuts == 0:
        probs.append("no cut in the first 3 s")
    if ratio < 0.8:
        probs.append(f"the first 3 s are calmer than the rest ({ratio:.0%} of the average activity)")
    if text_start is None or text_start - s0 > 1.5:
        probs.append("no text on screen in the first 1.5 s")
    if not probs:
        return []
    return [{"kind": "hook", "at": s0, "severity": 2 if len(probs) >= 2 else 1, "what": "; ".join(probs),
             "suggest": "open on the strongest shot or the hook line (S-HOOK-3S), a flash on the first beat, the title "
                        "or the hook lyric on screen at once - or render a cold-open variant: mv variants"}]


def text_mask(final, plain):
    """Pixels the lyrics / captions changed (final frame vs the same frame before text was burned in)."""
    import numpy as np
    import cv2
    if final.shape != plain.shape:
        plain = cv2.resize(plain, (final.shape[1], final.shape[0]))
    d = np.abs(final.astype(np.int16) - plain.astype(np.int16)).max(axis=2)
    m = (d > 25).astype(np.uint8)          # low enough to catch nearly invisible text
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    return m.astype(bool), plain


def lum(rgb):
    return (rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722) / 255


def readability(final, plain) -> dict | None:
    """Contrast of the text against what is behind it (WCAG-style ratio) and how busy that background is."""
    import numpy as np
    import cv2
    m, plain = text_mask(final, plain)
    if m.sum() < 60:
        return None
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    box = (slice(y0, y1), slice(x0, x1))
    tl = lum(final.astype(np.float32))[m]
    bright = tl > np.median(tl)                       # the glyph fill (the outline / shadow is the darker half)
    fill = float(tl[bright].mean()) if bright.any() else float(tl.mean())
    bg = lum(plain.astype(np.float32))[box]
    bgl = float(bg.mean())

    def wcag(a_, b_):
        return (max(a_, b_) + 0.05) / (min(a_, b_) + 0.05)
    ratio = wcag(fill, bgl)
    dark = tl[tl < fill - 0.35]                       # an outline / shadow around the glyphs
    if len(dark) > 0.1 * len(tl):                    # (also dark glyphs on a box: paper, marker styles)
        ratio = max(ratio, min(wcag(fill, float(dark.mean())), 7.0) * 0.8)
    edges = cv2.Canny(cv2.cvtColor(plain[box].astype(np.uint8), cv2.COLOR_RGB2GRAY), 80, 160)
    busy = float((edges > 0).mean())
    return {"ratio": round(ratio, 2), "busy": round(busy, 3), "text_brighter": fill > bgl,
            "box": [int(x0), int(y0), int(x1), int(y1)]}


FACE_NOTE: list[str] = []


def faces(img) -> list[tuple[int, int, int, int]]:
    """Face boxes (x, y, w, h): OpenCV's Haar cascade when the build has it, else MediaPipe (mv doctor --install
    segment), else none (the face check is then skipped and noted)."""
    import cv2
    if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
        c = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if not c.empty():
            g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
            return [tuple(int(v) for v in f) for f in
                    c.detectMultiScale(g, 1.12, 6, minSize=(max(24, g.shape[1] // 14),) * 2)]
    try:
        import mediapipe as mp
        with mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.5) as fd:
            res = fd.process(img)
        h, w = img.shape[:2]
        out = []
        for d in res.detections or []:
            b = d.location_data.relative_bounding_box
            out.append((int(b.xmin * w), int(b.ymin * h), int(b.width * w), int(b.height * h)))
        return out
    except Exception:  # noqa: BLE001 - optional dependency
        if not FACE_NOTE:
            FACE_NOTE.append("face check skipped (this OpenCV build has no face detector; mv doctor --install segment)")
        return []


def overlap(box, face) -> float:
    x0, y0, x1, y1 = box
    fx, fy, fw, fh = face
    ix = max(0, min(x1, fx + fw) - max(x0, fx))
    iy = max(0, min(y1, fy + fh) - max(y0, fy))
    return ix * iy / max(fw * fh, 1)


def similar(a, b) -> float:
    """0 = different, 1 = same picture (small grey thumbnails)."""
    import numpy as np
    import cv2
    ga = cv2.resize(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), (48, 85)).astype(np.float32)
    gb = cv2.resize(cv2.cvtColor(b, cv2.COLOR_RGB2GRAY), (48, 85)).astype(np.float32)
    ga, gb = ga - ga.mean(), gb - gb.mean()
    den = math.sqrt(float((ga * ga).sum() * (gb * gb).sum())) or 1.0
    return float((ga * gb).sum() / den)


def colour_jump(a, b) -> float:
    """Mean colour distance between the end of one shot and the start of the next (0..1)."""
    import numpy as np
    ma, mb = a.reshape(-1, 3).mean(axis=0) / 255, b.reshape(-1, 3).mean(axis=0) / 255
    return float(np.abs(ma - mb).max())


def score(issues: list[dict]) -> int:
    """100 minus penalties; repeats of one kind cost less (one root cause), each kind capped."""
    by: dict = {}
    for i in issues:
        by.setdefault(i["kind"], []).append(i["severity"])
    pen = 0.0
    for sev in by.values():
        sev.sort(reverse=True)
        pen += min(30.0, sum(s * (8 if k == 0 else 3) for k, s in enumerate(sev)))
    return max(0, int(round(100 - pen)))


def timeline(path: Path, music_curve, act, s0: float, dur: float, issues: list[dict], shots: list[dict]) -> Path:
    """Music energy (orange) vs picture activity (cyan) over the edit, cuts as ticks, flagged spans in red."""
    import numpy as np
    import cv2
    Wd, H = 1400, 260
    img = np.full((H, Wd, 3), 22, np.uint8)
    x = lambda t: int(20 + (Wd - 40) * (t - s0) / max(dur, 1e-3))  # noqa: E731
    for it in issues:
        a = it.get("at", s0)
        b = it.get("end") or next((sh["end"] for sh in shots if sh["id"] == it.get("shot")), a + 0.5)
        cv2.rectangle(img, (x(a), 30), (max(x(b), x(a) + 3), H - 30), (60, 40, 150), -1)
    for sh in shots[1:]:
        cv2.line(img, (x(sh["start"]), H - 30), (x(sh["start"]), H - 18), (180, 180, 180), 1)

    def curve(vals, col):
        if not len(vals):
            return
        v = np.asarray(vals, np.float32)
        v = v / max(float(v.max()), 1e-6)
        pts = np.array([[x(s0 + i * dur / max(len(v) - 1, 1)), int(H - 30 - (H - 70) * float(y))] for i, y in enumerate(v)],
                       np.int32)
        cv2.polylines(img, [pts], False, col, 2, cv2.LINE_AA)
    curve(music_curve, (60, 160, 255))
    curve(act, (255, 220, 80))
    cv2.putText(img, "music energy (orange)  picture activity (cyan)  issues (red)  cuts (ticks)", (20, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1, cv2.LINE_AA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buf.tobytes())
    return path
