"""Trend research: find trending edits (mv trends) and learn how one is cut (mv reference).

Only the EDIT is learned - rhythm (shot length in beats, cuts on / before the beat), transitions (flash, zoom,
whip), motion (beat zoom pulses, shake, velocity / speed ramps), text placement and rhythm, the look (grade,
palette, letterbox) and the hook - never the footage, the music or the text of the reference. A reference is
downloaded only to be measured and is deleted afterwards (unless kept on request); nothing of it reaches a render.

The recipe is written in beats so it transfers to any song: "a cut every 2 beats, flash into the chorus" becomes
shot_len in seconds at the user's song tempo.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from urllib.parse import quote_plus
import subprocess
import sys
from collections import Counter
from pathlib import Path

AN_FPS = 30          # analysis frame rate (cut timing resolution ~33 ms)
AN_W = 96            # analysis width for cuts / motion
TXT_W = 270          # analysis width for text detection
MAX_SEC = 120        # analyse at most this much of a reference
BEAT_TOL = 0.075     # a cut within this of a beat counts as "on the beat"


# ------------------------------------------------------------------------------------------------ fetching
def ref_id(src: str) -> str:
    return hashlib.sha1(src.encode()).hexdigest()[:10]


def fetch(src: str, work: Path) -> Path:
    """A local file as is; a link (TikTok, Reels, Shorts, YouTube ...) -> one small download for analysis (<=720p)."""
    p = Path(src)
    if p.exists():
        return p
    work.mkdir(parents=True, exist_ok=True)
    out = work / f"ref_{ref_id(src)}.mp4"
    if out.exists():
        return out
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-warnings", "--no-playlist", "-f",
                        "bv*[height<=720]+ba/b[height<=720]/best", "--merge-output-format", "mp4",
                        "-o", str(out), src], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=600)
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(f"could not fetch {src}: {(r.stderr or '').strip()[-300:]}")
    return out


def probe(f: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate:format=duration",
                        "-of", "json", str(f)], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    num, _, den = str(v.get("avg_frame_rate", "30/1")).partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return {"w": int(v.get("width", 0)), "h": int(v.get("height", 0)), "fps": round(fps, 3),
            "duration": float((d.get("format") or {}).get("duration", 0) or 0),
            "audio": any(s.get("codec_type") == "audio" for s in d.get("streams", []))}


def frames(f: Path, fps: float, width: int, gray: bool = False, dur: float = MAX_SEC):
    import numpy as np
    pr = probe(f)
    h = max(2, int(round(width * pr["h"] / max(pr["w"], 1) / 2)) * 2)
    fmt, ch = ("gray", 1) if gray else ("rgb24", 3)
    r = subprocess.run(["ffmpeg", "-v", "error", "-t", f"{dur:.2f}", "-i", str(f), "-vf", f"fps={fps},scale={width}:{h}",
                        "-f", "rawvideo", "-pix_fmt", fmt, "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    n = len(a) // (width * h * ch)
    a = a[: n * width * h * ch].reshape(n, h, width, ch) if ch == 3 else a[: n * width * h].reshape(n, h, width)
    return a


# ------------------------------------------------------------------------------------------------ measuring
def song_beats(f: Path, dur: float) -> tuple[list[float], float]:
    """Beats of the reference's own soundtrack (librosa), and its tempo."""
    import numpy as np
    import librosa
    r = subprocess.run(["ffmpeg", "-v", "error", "-t", f"{dur:.2f}", "-i", str(f), "-vn", "-ac", "1", "-ar", "22050",
                        "-f", "f32le", "-"], capture_output=True)
    y = np.frombuffer(r.stdout, np.float32)
    if len(y) < 22050 * 2 or float(np.abs(y).max() if len(y) else 0) < 1e-3:
        return [], 0.0
    tempo, beats = librosa.beat.beat_track(y=y, sr=22050, units="time")
    return [float(b) for b in beats], float(np.atleast_1d(tempo)[0])


def detect_cuts(rgb, fps: float) -> tuple[list[int], list[float]]:
    """Frame indices where a new shot starts (luma-histogram jump, adaptive threshold) + per-frame difference."""
    import numpy as np
    g = rgb.mean(axis=3) if rgb.ndim == 4 else rgb
    hist = np.stack([np.histogram(fr, bins=32, range=(0, 255))[0] for fr in g]).astype(np.float32)
    hist /= np.maximum(hist.sum(axis=1, keepdims=True), 1)
    d = np.zeros(len(g), np.float32)
    d[1:] = 0.5 * np.abs(hist[1:] - hist[:-1]).sum(axis=1)
    px = np.zeros(len(g), np.float32)
    px[1:] = np.abs(g[1:].astype(np.float32) - g[:-1]).mean(axis=(1, 2)) / 255
    score = 0.6 * d + 0.4 * np.minimum(px * 3, 1)
    # Flat motion-graphic cards can have identical grayscale values across a hard
    # color cut. Normalizing two constant frames also erases their differences.
    card_cut = np.zeros(len(g), dtype=bool)
    if rgb.ndim == 4:
        flat = g.std(axis=(1, 2)) < 3
        colors = rgb.mean(axis=(1, 2))
        card_cut[1:] = flat[1:] & flat[:-1] & (np.abs(np.diff(colors, axis=0)).max(axis=1) > 70)
        score[card_cut] = 1
    cuts, last = [], -999
    med = float(np.median(score)) if len(score) else 0
    thr = max(0.22, med * 5)
    for i in range(1, len(score)):
        lo, hi = max(1, i - 2), min(len(score), i + 3)
        if score[i] >= thr and score[i] == score[lo:hi].max() and i - last >= max(2, int(fps * 0.12)):
            if (not card_cut[i] and same_shot(g[i - 1], g[i])) or i / fps < 0.15:
                continue
            j = i                                 # a gradual transition (dissolve, zoom) counts from where it starts
            while j - 1 > last and score[j - 1] > thr * 0.35 and i - j < fps * 0.4:
                j -= 1
            cuts.append(j)
            last = i
    return cuts, score.tolist()


def same_shot(a, b) -> bool:
    """True when frame b is frame a zoomed / shifted (a beat zoom pulse or a shake), not a new shot."""
    import numpy as np
    import cv2
    def norm(x):   # brightness / contrast pulses (beat flashes) must not look like a new shot
        x = x.astype(np.float32)
        return (x - x.mean()) / (x.std() + 1e-3) * 40
    a, b = norm(a), norm(b)
    h, w = a.shape
    ins = (slice(h // 8, h - h // 8), slice(w // 8, w - w // 8))
    raw = float(np.abs(a - b)[ins].mean())
    best = raw
    shifts = [(dy, dx) for dy in (-4, -2, 0, 2, 4) for dx in (-4, -2, 0, 2, 4)]
    for sc in (1.0, 1.04, 1.08, 1.13, 1.2, 1.28):     # zoom and shake together (zoompan pulse + handheld)
        ch, cw = int(round(h / sc)), int(round(w / sc))
        y0, x0 = (h - ch) // 2, (w - cw) // 2
        for src, dst in ((a, b), (b, a)) if sc > 1 else ((a, b),):
            z = cv2.resize(src[y0:y0 + ch, x0:x0 + cw], (w, h), interpolation=cv2.INTER_AREA) if sc > 1 else src
            for dy, dx in shifts:
                zz = np.roll(z, (dy, dx), axis=(0, 1)) if (dy or dx) else z
                best = min(best, float(np.abs(zz - dst)[ins].mean()))
    return best < 0.45 * raw and best < 16 or best < 7


def flow_stats(rgb, cut_set: set[int]):
    """Per frame (vs the previous one): zoom rate (+ = pushing in), translation (fraction of width), magnitude."""
    import numpy as np
    import cv2
    g = [cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY) for fr in rgb]
    h, w = g[0].shape
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    xs -= w / 2
    ys -= h / 2
    rr = (xs * xs + ys * ys).sum()
    zoom, tx, ty, mag = [0.0], [0.0], [0.0], [0.0]
    for i in range(1, len(g)):
        if i in cut_set:
            zoom.append(0.0), tx.append(0.0), ty.append(0.0), mag.append(0.0)
            continue
        fl = cv2.calcOpticalFlowFarneback(g[i - 1], g[i], None, 0.5, 3, 13, 3, 5, 1.1, 0)
        fx, fy = fl[..., 0], fl[..., 1]
        zoom.append(float((fx * xs + fy * ys).sum() / rr))
        tx.append(float(fx.mean() / w))
        ty.append(float(fy.mean() / w))
        mag.append(float(np.sqrt(fx * fx + fy * fy).mean() / w))
    return np.array(zoom), np.array(tx), np.array(ty), np.array(mag)


def luma_series(rgb):
    import numpy as np
    return (rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722).mean(axis=(1, 2)) / 255


def flashes(lum, fps: float) -> list[tuple[int, str]]:
    """Short bursts to (near) white or black: (frame, 'white'|'black')."""
    out, i, n = [], 1, len(lum)
    while i < n:
        for kind, cond in (("white", lambda v: v > 0.86), ("black", lambda v: v < 0.045)):
            if cond(lum[i]) and not cond(lum[i - 1]):
                j = i
                while j < n and cond(lum[j]):
                    j += 1
                if (j - i) / fps <= 0.4:
                    out.append((i, kind))
                i = j
                break
        i += 1
    return out


def text_presence(f: Path, cuts_t: list[float], dur: float) -> dict:
    """Burned-in text: edges that stay still while the picture behind them moves. Bands (top / middle / bottom),
    how often it is on screen, its size and how often it changes (word-by-word vs line by line)."""
    import numpy as np
    import cv2
    g = frames(f, 4, TXT_W, gray=True, dur=dur)
    if len(g) < 4:
        return {"on_screen": 0.0}
    h = g.shape[1]
    edges = [cv2.Canny(fr, 120, 240) > 0 for fr in g]
    stable, times = [], []
    for i in range(1, len(edges) - 1):
        t = i / 4
        if any(abs(c - t) < 0.3 for c in cuts_t):
            continue
        st = edges[i - 1] & edges[i] & edges[i + 1]
        moving = (np.abs(g[i + 1].astype(np.int16) - g[i - 1]).mean() > 2.5)
        if moving:            # only trust stability when the picture itself moves
            stable.append(st)
            times.append(t)
    if not stable:
        return {"on_screen": 0.0}
    rows = np.array([s.mean(axis=1) for s in stable])          # stable-edge density per row
    hits = rows > 0.04
    on = hits.any(axis=1)
    bands = {"top": hits[:, : h // 3].any(axis=1).mean(), "middle": hits[:, h // 3: 2 * h // 3].any(axis=1).mean(),
             "bottom": hits[:, 2 * h // 3:].any(axis=1).mean()}
    heights = [int(r.sum()) / h for r in hits if r.any()]
    changes = 0
    for a, b in zip(stable, stable[1:]):
        if a.sum() > 20 and b.sum() > 20 and (a ^ b).sum() / max(a.sum(), b.sum()) > 0.6:
            changes += 1
    span = (times[-1] - times[0]) if len(times) > 1 else 1
    return {"on_screen": round(float(on.mean()), 2), "bands": {k: round(float(v), 2) for k, v in bands.items()},
            "height": round(float(np.median(heights)), 3) if heights else 0.0,
            "changes_per_s": round(changes / max(span, 1e-3), 2)}


def look_stats(rgb, work: Path, rid: str) -> dict:
    """Grade-relevant statistics + the nearest built-in grade, letterbox, palette."""
    import numpy as np
    sel = rgb[np.linspace(0, len(rgb) - 1, min(16, len(rgb))).astype(int)].astype(np.float32) / 255
    lum = sel[..., 0] * 0.2126 + sel[..., 1] * 0.7152 + sel[..., 2] * 0.0722
    mx, mn = sel.max(axis=3), sel.min(axis=3)
    sat = np.where(mx > 0.02, (mx - mn) / np.maximum(mx, 1e-3), 0)
    dark, bright = lum < np.percentile(lum, 25), lum > np.percentile(lum, 75)
    rb = sel[..., 0] - sel[..., 2]
    h = sel.shape[1]
    bar = max(1, h // 12)
    letterbox = bool((lum[:, :bar].mean() < 0.03) and (lum[:, -bar:].mean() < 0.03) and lum[:, h // 3: 2 * h // 3].mean() > 0.08)
    st = {"brightness": float(lum.mean()), "contrast": float(lum.std()), "saturation": float(sat.mean()),
          "warmth": float(rb.mean()), "shadows_rb": float(rb[dark].mean()) if dark.any() else 0.0,
          "highlights_rb": float(rb[bright].mean()) if bright.any() else 0.0,
          "black_level": float(np.percentile(lum, 3)), "letterbox": letterbox}
    st["grade"] = nearest_grade(st)
    try:   # palette of a montage of frames
        import fonts as FT
        tile = work / f"{rid}_look.png"
        mont = np.concatenate([np.concatenate(list((sel[k * 4:(k + 1) * 4] * 255).astype(np.uint8)), axis=1)
                               for k in range(len(sel) // 4)], axis=0)
        hh, ww = mont.shape[:2]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ww}x{hh}", "-i", "-",
                        "-frames:v", "1", str(tile)], input=mont.tobytes(), check=True)
        pal = FT.palette(tile)
        st["palette"], st["vivid"] = pal["main"][:4], pal["vivid"][:3]
        tile.unlink()
    except Exception:  # noqa: BLE001 - palette is a nice-to-have
        pass
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in st.items()}


def nearest_grade(st: dict) -> str:
    s, c, w = st["saturation"], st["contrast"], st["warmth"]
    if s < 0.08:
        return "noir"
    if st["shadows_rb"] < -0.04 and st["highlights_rb"] > 0.04:
        return "teal-orange"
    if s > 0.45 and c > 0.2 and abs(w) < 0.1:
        return "cyberpunk"
    if st["black_level"] > 0.09 and c < 0.18:
        return "pastel" if st["brightness"] > 0.55 else "matte"
    if w < -0.05:
        return "cold-blue"
    if w > 0.07 and s > 0.3:
        return "golden"
    if s < 0.25 and c > 0.22:
        return "moody" if st["brightness"] < 0.45 else "bleach"
    return "kodak"


def analyze(f: Path, work: Path, src: str | None = None) -> dict:
    """Measure one reference edit -> report (all times in seconds, rhythm in beats)."""
    import numpy as np
    work.mkdir(parents=True, exist_ok=True)
    pr = probe(f)
    dur = min(pr["duration"] or MAX_SEC, MAX_SEC)
    fps = float(min(AN_FPS, pr["fps"] or AN_FPS))
    rgb = frames(f, fps, AN_W, dur=dur)
    if len(rgb) < fps:
        raise RuntimeError(f"{f.name}: too short or unreadable")
    n = len(rgb)
    lum = luma_series(rgb)
    cuts, _ = detect_cuts(rgb, fps)
    fl = flashes(lum, fps)
    flash_frames = {i for i, _ in fl}
    # a flash shows up as two jumps (into and out of it): one transition if the shot changes across it, else a
    # beat flash inside one shot (not a cut at all)
    in_flash = sorted(flash_frames)
    merged, beat_flash = [], set()
    for c in cuts:
        ff = next((x for x in in_flash if c - int(fps * 0.45) <= x <= c + 1), None)
        if ff is not None:
            end = ff
            while end + 1 < n and abs(lum[end + 1] - lum[ff]) < 0.25:
                end += 1
            before, after = rgb[max(0, ff - 2)].astype(np.int16), rgb[min(n - 1, end + 2)].astype(np.int16)
            if np.abs(before - after).mean() < 22:
                beat_flash.add(ff)
                continue
            if merged and merged[-1] >= ff - 1:
                continue
            merged.append(ff)
            continue
        merged.append(c)
    cuts = sorted(set(merged))
    for i in range(2, n - 1):   # brightness spikes inside a shot (beat_fx flash), not reaching full white
        if lum[i] - min(lum[i - 2], lum[i - 1]) > 0.06 and lum[i] >= lum[i + 1] and all(abs(i - c) > 2 for c in cuts):
            beat_flash.add(i)
    cut_set = set(cuts) | {c + 1 for c in cuts}
    zoom, tx, ty, mag = flow_stats(rgb, cut_set)
    beats, tempo = song_beats(f, dur) if pr["audio"] else ([], 0.0)
    cut_t = [c / fps for c in cuts]
    bounds = [0.0] + cut_t + [n / fps]
    shots = [b - a for a, b in zip(bounds, bounds[1:]) if b - a > 0.05]
    bi = (60.0 / tempo) if tempo else (float(np.median(shots)) if shots else 0.5)
    rep: dict = {"source": src or str(f), "duration": round(dur, 2), "size": [pr["w"], pr["h"]],
                 "format": "9:16" if pr["h"] > pr["w"] * 1.3 else ("1:1" if abs(pr["h"] - pr["w"]) < pr["w"] * 0.1
                                                                    else ("4:5" if pr["h"] > pr["w"] else "16:9")),
                 "tempo": round(tempo, 1), "cuts": len(cut_t)}
    # rhythm
    sb = [s / bi for s in shots]
    rep["shot_sec"] = {"median": round(float(np.median(shots)), 2), "p25": round(float(np.percentile(shots, 25)), 2),
                       "p75": round(float(np.percentile(shots, 75)), 2)} if shots else {}
    rep["shot_beats"] = round(float(np.median(sb)), 2) if sb else None
    if beats and cut_t:
        offs = [min((c - b for b in beats), key=abs) for c in cut_t]
        on = [o for o in offs if abs(o) <= BEAT_TOL]
        rep["cut_on_beat"] = round(len(on) / len(offs), 2)
        rep["cut_offset_ms"] = round(1000 * float(np.median(on)), 0) if on else None
    half = n / fps / 2
    a_, b_ = [s for s, t in zip(shots, bounds) if t < half], [s for s, t in zip(shots, bounds) if t >= half]
    if a_ and b_:
        rep["accelerates"] = bool(np.median(b_) < 0.75 * np.median(a_))
    # transitions at each cut
    trans = Counter()
    for c in cuts:
        win = slice(max(1, c - int(fps * 0.2)), min(n, c + int(fps * 0.2)))
        near_flash = next((k for i, k in fl if abs(i - c) <= int(fps * 0.3)), None)
        z = np.abs(zoom[win]).max() if len(zoom[win]) else 0
        t_ = np.abs(tx[win]).max() if len(tx[win]) else 0
        if near_flash:
            trans["flash" if near_flash == "white" else "flashblack"] += 1
        elif z > 0.035:
            trans["zoom"] += 1
        elif t_ > 0.05:
            trans["whip"] += 1
        else:
            trans["cut"] += 1
    tot = sum(trans.values()) or 1
    rep["transitions"] = {k: round(v / tot, 2) for k, v in trans.most_common()}
    # motion on the beat: zoom pulses, shake, flashes, velocity (slow on the beat, fast between)
    if beats:
        on_b = np.zeros(n, bool)
        for b in beats:
            i = int(round(b * fps))
            on_b[max(0, i):min(n, i + int(fps * 0.12) + 1)] = True
        ok = np.ones(n, bool)
        for c in cuts:
            ok[max(0, c - 1):c + 2] = False
        def ratio(x):
            x = np.abs(x)
            a, b = x[on_b & ok], x[~on_b & ok]
            return float(a.mean() / max(b.mean(), 1e-6)) if len(a) and len(b) else 1.0
        jitter = np.abs(np.diff(tx, prepend=0)) + np.abs(np.diff(ty, prepend=0))
        rep["beat_zoom"] = round(ratio(zoom), 2)
        rep["beat_shake"] = round(ratio(jitter), 2)
        bflash = sum(1 for i in beat_flash if on_b[max(0, i - 1):i + 2].any())
        rep["beat_flashes"] = bflash
        slow = mag[on_b & ok]
        fast = mag[~on_b & ok]
        rep["velocity"] = bool(len(slow) and len(fast) and fast.mean() > 0.004
                               and slow.mean() < 0.55 * fast.mean())
    rep["motion"] = round(float(np.median(mag[mag > 0])) if (mag > 0).any() else 0.0, 4)
    # hook + loop
    k3 = int(3 * fps)
    rep["hook"] = {"cuts_3s": sum(1 for c in cuts if c < k3), "flash_3s": any(i < k3 for i, _ in fl),
                   "motion_3s_vs_rest": round(float(mag[:k3].mean() / max(mag[k3:].mean(), 1e-6)), 2) if n > k3 + 5 else 1.0}
    rep["loops"] = bool(np.abs(rgb[0].astype(np.int16) - rgb[-1]).mean() < 18)
    rep["text"] = text_presence(f, cut_t, dur)
    rep["look"] = look_stats(rgb, work, ref_id(str(src or f)))
    rep["_cuts"] = [round(t, 3) for t in cut_t]
    rep["_beats"] = [round(b, 3) for b in beats]
    return rep


# ------------------------------------------------------------------------------------------------ recipe
def _snap_beats(x: float) -> float:
    return min((0.5, 1, 2, 4, 8), key=lambda v: abs(math.log2(max(x, 0.1)) - math.log2(v)))


def recipe(reports: list[dict], song_bpm: float | None) -> dict:
    """Common edit grammar of the references -> trend summary + a plan.yaml fragment for the user's song."""
    import statistics as stt
    reps = [r for r in reports if r]
    if not reps:
        return {}
    med = lambda k: stt.median([r[k] for r in reps if r.get(k) is not None]) if any(r.get(k) is not None for r in reps) else None  # noqa: E731
    shot_b = _snap_beats(med("shot_beats") or 2)
    trans = Counter()
    for r in reps:
        for k, v in (r.get("transitions") or {}).items():
            trans[k] += v / len(reps)
    main_tr = [k for k, v in trans.most_common() if k != "cut" and v >= 0.15]
    beat_fx = []
    if (med("beat_zoom") or 0) > 1.6:
        beat_fx.append("zoom")
    if (med("beat_shake") or 0) > 1.6:
        beat_fx.append("shake")
    if stt.median([r.get("beat_flashes", 0) for r in reps]) >= 2:
        beat_fx.append("flash")
    velocity = sum(1 for r in reps if r.get("velocity")) > len(reps) / 2
    grades = Counter(r["look"]["grade"] for r in reps if r.get("look"))
    grade = grades.most_common(1)[0][0] if grades else None
    letterbox = sum(1 for r in reps if (r.get("look") or {}).get("letterbox")) > len(reps) / 2
    txt = [r.get("text") or {} for r in reps]
    text_on = stt.median([t.get("on_screen", 0) for t in txt])
    rate = stt.median([t.get("changes_per_s", 0) for t in txt])
    band = Counter(max((t.get("bands") or {"bottom": 0}).items(), key=lambda kv: kv[1])[0] for t in txt if t.get("bands"))
    lyric_style = None
    if text_on > 0.3:
        lyric_style = "word" if rate > 1.2 else ("karaoke" if rate > 0.45 else "subtitle")
    on_beat = med("cut_on_beat")
    off = med("cut_offset_ms")
    beat_sec = 60.0 / song_bpm if song_bpm else None
    shot_len = round(shot_b * beat_sec, 2) if beat_sec else None
    fmt = Counter(r["format"] for r in reps).most_common(1)[0][0]
    tr_map = {"flash": "flash:0.12", "flashblack": "flashblack:0.2", "zoom": "zoom:0.25", "whip": "whip:0.2"}
    chorus = {"beat_fx": beat_fx} if beat_fx else {}
    if shot_len:
        chorus["shot_len"] = shot_len
    if main_tr:
        chorus["transition"] = tr_map[main_tr[0]]
    if velocity:
        chorus["velocity"] = True
    fx = ([f"grade:{grade}"] if grade else []) + (["letterbox"] if letterbox else [])
    if fx:
        chorus["fx"] = fx
    if lyric_style:
        chorus["lyric_style"] = lyric_style
    verse = {k: (list(v) if isinstance(v, list) else v) for k, v in chorus.items() if k in ("fx", "lyric_style")}
    if shot_len:
        verse["shot_len"] = round(min(shot_len * 2, 4.0), 2)
    plan: dict = {"format": fmt, "sections": {"verse": verse, "chorus": chorus}}
    if shot_len:
        plan["sections"]["chorus@last"] = {"shot_len": round(max(shot_len * 0.5 if shot_b >= 1 else shot_len, 0.25), 2)}
    if on_beat is not None and on_beat >= 0.6 and off is not None and off <= -15:
        plan["cut_lead"] = "2f" if off <= -50 else "1f"
    elif on_beat is not None and on_beat >= 0.6:
        plan["cut_lead"] = "1f"
    hooks = [r.get("hook") or {} for r in reps]
    hook = {"cuts_3s": stt.median([h.get("cuts_3s", 0) for h in hooks]),
            "flash": sum(1 for h in hooks if h.get("flash_3s")) > len(hooks) / 2}
    notes = [f"{len(reps)} reference(s): a cut every {shot_b:g} beat(s)"
             + (f" = {shot_len}s at your {song_bpm:.0f} bpm" if shot_len else " (run mv analyze for seconds)")
             + (f", {on_beat:.0%} of cuts on the beat" if on_beat is not None else "")
             + (f", cut {abs(off):.0f} ms before it" if off is not None and off < -15 else ""),
             "transitions: " + ", ".join(f"{k} {v:.0%}" for k, v in trans.most_common()),
             f"on the beat: {', '.join(beat_fx) or 'no zoom / shake / flash pulses'}" + ("; velocity edit (slow on the beat)" if velocity else ""),
             f"look: grade {grade}" + (", letterbox" if letterbox else "")
             + (f", palette {', '.join(reps[0]['look'].get('vivid') or [])}" if reps[0].get("look", {}).get("vivid") else ""),
             f"text on screen {text_on:.0%}" + (f", mostly {band.most_common(1)[0][0]}" if band else "")
             + (f", changes {rate:.1f}/s -> lyric_style {lyric_style}" if lyric_style else ""),
             f"hook: {hook['cuts_3s']:g} cuts in the first 3 s" + (", opens on a flash" if hook["flash"] else ""),
             "loops back to its first frame" if sum(1 for r in reps if r.get("loops")) > len(reps) / 2 else
             "does not loop"]
    if any(r.get("accelerates") for r in reps):
        notes.append("cuts speed up in the second half - keep the last chorus fastest")
    return {"trend": {"references": [r["source"] for r in reps], "shot_beats": shot_b, "cut_on_beat": on_beat,
                      "transitions": {k: round(v, 2) for k, v in trans.most_common()}, "beat_fx": beat_fx,
                      "velocity": velocity, "grade": grade, "letterbox": letterbox,
                      "text": {"on_screen": text_on, "changes_per_s": rate,
                               "band": band.most_common(1)[0][0] if band else None},
                      "hook": hook, "notes": notes},
            "plan": plan}


def merge_plan(plan: dict, frag: dict) -> dict:
    """Apply a trend's style keys to a plan.yaml (content keys - look_for, role, size, sources - stay)."""
    out = dict(plan or {})
    for k in ("format", "cut_lead"):
        if k in frag:
            out[k] = frag[k]
    secs = dict(out.get("sections") or {})
    for name, st in (frag.get("sections") or {}).items():
        cur = dict(secs.get(name) or {})
        cur.update(st)
        secs[name] = cur
    out["sections"] = secs
    return out


# ------------------------------------------------------------------------------------------------ trends (search)
def hashtags(texts: list[str], n: int = 12) -> list[tuple[str, int]]:
    c = Counter(t.lower() for s in texts for t in re.findall(r"#[\wÀ-ỹ]+", s or ""))
    return c.most_common(n)


def search_shorts(query: str, n: int = 12, runner=None) -> list[dict]:
    """YouTube Shorts for a query (yt-dlp flat search: metadata only), most viewed first; `fresh` marks the ones
    the date-sorted search also returned. TikTok cannot be searched this way - pass TikTok links instead."""
    runner = runner or _ytdlp_flat
    seen: dict = {}
    # yt-dlp 2026.11 dropped the `ytsearchdate` prefix: the date-sorted search is the results page with sp=CAI= (upload date)
    fresh = "https://www.youtube.com/results?search_query=" + quote_plus(f"{query} #shorts") + "&sp=CAI%3D"
    for mode, q in (("views", f"ytsearch{n * 2}:{query} #shorts"), ("fresh", fresh)):
        try:
            entries = runner(q)
        except RuntimeError:
            if mode == "views":
                raise
            entries = []                               # the date-sorted list is a bonus, never a reason to fail
        for e in entries:
            vid = e.get("id")
            if not vid:
                continue
            d = e.get("duration") or 0
            if d and d > 180:
                continue
            row = seen.setdefault(vid, {"url": f"https://www.youtube.com/shorts/{vid}", "title": e.get("title", ""),
                                        "views": int(e.get("view_count") or 0), "duration": d,
                                        "creator": e.get("channel") or e.get("uploader") or "",
                                        "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", "provider": "youtube",
                                        "fresh": False})
            if mode == "fresh":
                row["fresh"] = True
    return sorted(seen.values(), key=lambda r: (-r["views"]))[: n]


def _ytdlp_flat(q: str) -> list[dict]:
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--no-warnings", "--playlist-end", "60", "-J", q],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or "").strip()[-300:])
    return json.loads(r.stdout).get("entries") or []


# ------------------------------------------------------------------------------------------------ sheet
def sheet(f: Path, rep: dict, out: Path, cols: int = 6) -> Path:
    """One image to look at: the first frame of every shot (time, length in beats, transition) and a timeline of
    the reference's beats (ticks) against its cuts (bars)."""
    import numpy as np
    import cv2
    cuts = [0.0] + list(rep.get("_cuts") or [])
    beats = rep.get("_beats") or []
    dur = rep["duration"]
    bi = 60.0 / rep["tempo"] if rep.get("tempo") else None
    tw = 200
    th = int(round(tw * rep["size"][1] / max(rep["size"][0], 1)))
    th = min(th, 360)
    tiles = []
    ends = cuts[1:] + [dur]
    for k, (t, e) in enumerate(zip(cuts, ends)):
        if k >= 36:
            break
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{min(t + 0.08, dur - 0.05):.3f}", "-i", str(f), "-frames:v", "1",
                            "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
        img = np.frombuffer(r.stdout, np.uint8)
        img = img.reshape(th, tw, 3).copy() if len(img) == tw * th * 3 else np.zeros((th, tw, 3), np.uint8)
        cv2.rectangle(img, (0, th - 34), (tw, th), (0, 0, 0), -1)
        ln = f"{t:5.2f}s  {(e - t) / bi:.1f} beats" if bi else f"{t:5.2f}s  {e - t:.2f}s"
        cv2.putText(img, f"#{k + 1}", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(img, ln, (6, th - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(img)
    while len(tiles) % cols:
        tiles.append(np.zeros((th, tw, 3), np.uint8))
    grid = np.concatenate([np.concatenate(tiles[i:i + cols], axis=1) for i in range(0, len(tiles), cols)], axis=0)
    W = grid.shape[1]
    tl = np.full((70, W, 3), 24, np.uint8)
    x = lambda t: int(10 + (W - 20) * t / max(dur, 1e-3))  # noqa: E731
    for b in beats:
        cv2.line(tl, (x(b), 40), (x(b), 58), (120, 120, 120), 1)
    for c in cuts[1:]:
        cv2.line(tl, (x(c), 12), (x(c), 58), (80, 220, 255), 2)
    cv2.putText(tl, f"cuts (yellow) vs beats (grey)  - {rep.get('cuts', 0)} cuts, "
                    f"{(rep.get('cut_on_beat') or 0):.0%} on the beat, {rep.get('tempo') or '?'} bpm",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    out.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", np.concatenate([tl, grid], axis=0), [cv2.IMWRITE_JPEG_QUALITY, 88])
    out.write_bytes(buf.tobytes())          # imwrite cannot handle non-ASCII paths on Windows
    return out
