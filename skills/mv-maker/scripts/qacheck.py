"""mv qa measurements on a rendered file: sound against the song, cuts against the plan, render-made jitter.

- Sound: windows of the output's sound are cross-correlated (band-wise spectral flux, 100 frames/s) with the song at
  the time the storyboard says they come from. The median offset and the spread across windows both stay within
  40 ms, or the sound has slipped (a trim, a fade written on the wrong side, an encoder delay).
- Cuts: a storyboard boundary is a visible cut only where the picture source changes (another source, or a jump
  inside the same one; an in-sync MV playing straight through a boundary shows no cut). Those cuts are looked for in
  the output (scdet) within 3 frames; a median offset over 1.5 frames means the picture sits early or late against
  the music, and an offset that grows along the file means shot lengths are rounding and the picture drifts.
- Jitter: only what the render itself adds. Shots built from stills (camera move, Ken Burns, parallax) are measured
  on their built shot file (build/<mode>/shots - no lyrics or overlays): the picture should glide, so frame-to-frame
  shake around the smoothed path above RMS_PX is zoompan rounding or a jerky camera path. Video sources are not
  judged: the director's camera (whips, cranes, handheld) is not a render fault, and phase correlation on dancers and
  strobes cannot tell it from shake (tried on a real MV: 20 px "shake" on clean shots).

Idea from zhouxiaoka/autoclip's QA (MIT); written for mv-maker's storyboard. numpy + OpenCV, imported lazily.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

FPS_FLUX = 100          # flux frames per second (8 kHz, hop 80)
AUDIO_MS = 40.0         # median offset / spread that fails the sound check
CUT_TOL = 3             # frames: a found cut this close to a planned one is that cut
CUT_FRAMES = 1.5        # median picture offset that fails, in output frames
DRIFT_FRAMES = 2.0      # growth of the picture offset over the file that fails
SAMPLE = 320            # jitter analysis: short side of the grey copy (at 160 sub-pixel noise reads ~1 px)
RMS_PX = 1.0            # shake around the smoothed path on a still-based shot, px of a frame 1080 px on its short side
MOTION_FX = ("handheld", "weave", "shake")


# ------------------------------------------------------------------------------------------------- sound vs song
def window_offsets(song, out, lag0: int, n: int = 8, win: float = 4.0, search: float = 0.5,
                   skip: float = 1.5) -> list[tuple[float, float, float]]:
    """song / out: flux arrays (frames x bands). Output frame k is expected at song frame k + lag0.
    -> [(output second, offset ms, peak correlation)] for n windows spread over the output (first / last `skip`
    seconds left out: fades). Positive offset = the output sound is late."""
    import numpy as np
    W, S = int(win * FPS_FLUX), int(search * FPS_FLUX)
    a0, a1 = int(skip * FPS_FLUX), len(out) - int(skip * FPS_FLUX) - W
    if a1 <= a0:
        a0, a1 = 0, max(0, len(out) - W)
    starts = sorted({int(x) for x in np.linspace(a0, a1, n)}) if a1 > a0 else [0]
    res = []
    for k in starts:
        o = out[k:k + W]
        if len(o) < W // 2:
            continue
        o = (o - o.mean()) / (o.std() + 1e-6)
        best, bl, row = -2.0, 0, []
        for lag in range(-S, S + 1):
            s0 = k + lag0 - lag
            if s0 < 0 or s0 + len(o) > len(song):
                row.append(-2.0)
                continue
            s = song[s0:s0 + len(o)]
            s = (s - s.mean()) / (s.std() + 1e-6)
            c = float((o * s).mean())
            row.append(c)
            if c > best:
                best, bl = c, lag
        frac = 0.0
        i = bl + S
        if 0 < i < len(row) - 1 and row[i - 1] > -2 and row[i + 1] > -2:
            y0, y1, y2 = row[i - 1], row[i], row[i + 1]
            den = y0 - 2 * y1 + y2
            frac = 0.5 * (y0 - y2) / den if den else 0.0
        res.append((round(k / FPS_FLUX, 2), round((bl + frac) * 1000 / FPS_FLUX, 1), round(best, 3)))
    return res


def judge_audio(offs: list[tuple[float, float, float]], min_peak: float = 0.3) -> str | None:
    """Warning text or None. Windows that match nothing (silence, a drop to noise) are left out."""
    good = sorted(o for _, o, p in offs if p >= min_peak)
    if len(good) < 3:
        return None
    med = good[len(good) // 2]
    spread = good[-1] - good[0]
    if abs(med) > AUDIO_MS:
        return (f"sound {abs(med):.0f} ms {'late' if med > 0 else 'early'} against the song "
                f"({len(good)} windows) - lyrics and cuts will feel off")
    if spread > AUDIO_MS:
        worst = max((x for x in offs if x[2] >= min_peak), key=lambda x: abs(x[1] - med))
        return f"sound slips {spread:.0f} ms along the file (worst at {worst[0]:.1f}s: {worst[1]:+.0f} ms)"
    return None


# ------------------------------------------------------------------------------------------------- cuts vs plan
def visible_cuts(shots: list[dict], s0: float, offset: float, lead: float, fps: float, parse_transition,
                 tsec=float) -> list[float]:
    """Output times of storyboard boundaries that are hard cuts AND change the picture source."""
    out = []
    for i in range(1, len(shots)):
        a, b = shots[i - 1], shots[i]
        if parse_transition(a.get("transition", "cut"))[0] != "cut":
            continue
        la, lb = _first_layer(a), _first_layer(b)
        if la is not None and lb is not None and la.get("src") == lb.get("src") and \
                _num(la.get("in")) is not None and _num(lb.get("in")) is not None:
            sp = _num(la.get("speed")) or 1.0
            expect = _num(la.get("in")) + (tsec(a["end"]) - tsec(a["start"])) * sp
            if abs(_num(lb.get("in")) - expect) <= 2.0 / fps:
                continue                                  # the same footage plays on: no cut to see
        out.append(tsec(b["start"]) - s0 - offset - lead)
    return out


def _first_layer(sh: dict):
    ls = sh.get("layers")
    return ls[0] if isinstance(ls, list) and ls and isinstance(ls[0], dict) else None


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def cut_offsets(found: list[float], planned: list[float], fps: float) -> list[tuple[float, float]]:
    """Pair each planned cut with the one found cut within CUT_TOL frames -> [(planned s, offset in frames)]. A
    boundary with two hits that close (a flash, a strobe) is ambiguous and left out."""
    tol = (CUT_TOL + 0.5) / fps
    out = []
    for p in planned:
        near = [f for f in found if abs(f - p) <= tol]
        if len(near) == 1:
            out.append((p, (near[0] - p) * fps))
    return out


def judge_cuts(pairs: list[tuple[float, float]], planned_n: int) -> str | None:
    if len(pairs) < 3:
        return None
    offs = sorted(o for _, o in pairs)
    med = offs[len(offs) // 2]
    if abs(med) > CUT_FRAMES:
        return (f"picture cuts {abs(med):.1f} frames {'late' if med > 0 else 'early'} against the plan "
                f"({len(pairs)}/{planned_n} cuts found)")
    if len(pairs) >= 5:
        import numpy as np
        t = np.array([p for p, _ in pairs])
        o = np.array([x for _, x in pairs])
        grow = float(np.polyfit(t, o, 1)[0]) * float(t[-1] - t[0])
        if abs(grow) > DRIFT_FRAMES:
            return (f"picture drifts {grow:+.1f} frames from the first to the last cut - shot lengths are "
                    f"rounding; check fps / speed on long shots")
    return None


def parse_scenes(log: str) -> list[float]:
    """Times of scdet scene changes from an ffmpeg log (metadata=print)."""
    return [float(x) for x in re.findall(r"lavfi\.scd\.time=([\d.]+)", log)]


# ------------------------------------------------------------------------------------------------- jitter
def shifts(video: Path, short: int = SAMPLE):
    """-> (fps, width, height, dx[], dy[], response[]): frame-to-frame translation in pixels of a grey copy whose
    short side is `short` (so 9:16 and 16:9 shots read on the same scale)."""
    import cv2
    import numpy as np
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    W0, H0, rate = r.stdout.strip().split(",")[:3]
    num, _, den = rate.partition("/")
    fps = float(num) / float(den or 1)
    W0, H0 = int(W0), int(H0)
    long_ = max(2, int(round(short * max(W0, H0) / min(W0, H0) / 2)) * 2)
    w, h = (long_, short) if W0 >= H0 else (short, long_)
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h}:flags=area,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    fr = np.frombuffer(p.stdout, np.uint8)[: (len(p.stdout) // (w * h)) * w * h].reshape(-1, h, w).astype(np.float32)
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    dx, dy, resp = [0.0], [0.0], [1.0]
    for a, b in zip(fr, fr[1:]):
        (x, y), rr = cv2.phaseCorrelate(a, b, win)
        dx.append(float(x)), dy.append(float(y)), resp.append(float(rr))
    return fps, W0, H0, np.array(dx), np.array(dy), np.array(resp)


def shake_px(dx, dy, resp, fps: float, head: float = 0.15, tail: float = 0.15) -> float | None:
    """RMS of the frame-to-frame motion around its 0.5 s moving average, in px of a frame 1080 px on its short side.
    head / tail: seconds left out at each end (transitions drawn into the shot file). None when the rest is too
    short or too flat to read."""
    import numpy as np
    a, b = int(round(head * fps)) + 1, len(dx) - int(round(tail * fps))
    if b - a < fps * 0.8:
        return None
    k = 1080.0 / SAMPLE
    x, y, rr = dx[a:b] * k, dy[a:b] * k, resp[a:b]
    if (rr > 0.05).mean() < 0.6:
        return None
    r = max(1, int(fps * 0.25))
    ker = np.ones(2 * r + 1) / (2 * r + 1)
    sx = np.convolve(np.pad(x, r, mode="edge"), ker, "valid")
    sy = np.convolve(np.pad(y, r, mode="edge"), ker, "valid")
    return float(np.sqrt(np.mean((x - sx) ** 2 + (y - sy) ** 2)))


def still_shot(sh: dict, is_still) -> bool:
    """A shot whose picture is made of stills (moved by the render or not) and that the storyboard does not shake on
    purpose: any shake on it came from the render. is_still(source id) -> True for image sources."""
    layers = sh.get("layers") if isinstance(sh.get("layers"), list) else []
    srcs = [ly for ly in layers if isinstance(ly, dict) and not ly.get("blend")]
    if not srcs or not all(is_still(ly.get("src")) for ly in srcs):
        return False
    if sh.get("carry") or any(str(f).split(":")[0] in ("shake", "zoom") for f in (sh.get("beat_fx") or [])):
        return False                                     # beat punches jump the frame on purpose
    fx = list(sh.get("fx") or []) + [f for ly in srcs for f in (ly.get("fx") or [])]
    return not any(str(f).split(":")[0] in MOTION_FX for f in fx)


def judge_shake(px: float | None, sid: str) -> str | None:
    if px is None or px <= RMS_PX:
        return None
    return (f"{sid}: the picture shakes {px:.1f} px RMS where it should glide (still + camera move) - zoompan "
            f"rounding or a jerky camera path; try a longer move or a smaller zoom")
