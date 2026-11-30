"""Live / performance footage tools: vocal stems, phrase starts, offsets between uploads, lip matching.

Learned on the first full MV: a live clip of ANOTHER song never lip-syncs by itself, but it can be made to read as
"he raps this line" when (1) the shot opens where he starts a phrase in his own live vocal, (2) the syllable rhythm of
that moment matches the song's line, (3) it plays at the speed that keeps the rhythm from drifting within the line, and
(4) the picture really shows him rapping (mic at the mouth - not posing, talking or hidden behind dancers). Audio alone
cannot decide (4): shows often run a playback track and the crowd sings along, so the vocal stem "sings" while he
points at the sky. The picture score (SigLIP) and a human look at the candidate sheets decide it.

Heavy imports (numpy, librosa, demucs, torch) stay inside the functions.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

SR, HOP = 16000, 160                 # 10 ms analysis frames
FPS = SR / HOP

# picture prompts for "is he rapping on camera" (SigLIP 2, averaged phrasings)
RAP_LOOK = ["a singer rapping into a microphone held at his mouth on stage",
            "close-up of a rapper performing with the microphone at his mouth",
            "a performer singing into a handheld microphone"]
RAP_AVOID = ["a crowd of fans holding lightsticks", "a person pointing at the sky with the microphone lowered",
             "a performer talking to the audience with the microphone down", "dancers blocking the view",
             "a dark empty stage", "a wide shot of a stage with a tiny performer"]


def load_audio(path: Path, sr: int):
    """Mono float32 audio of any file FFmpeg reads (mp4/webm included - soundfile alone cannot)."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


# ------------------------------------------------------------------------------------------------------ vocal stems
def stem_key(src: Path, start: float | None, end: float | None) -> str:
    st = src.stat()
    raw = f"{src.resolve()}|{st.st_size}|{int(st.st_mtime)}|{start}|{end}"
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


def vocal_stem(src: Path, work: Path, start: float | None = None, end: float | None = None) -> Path:
    """demucs (htdemucs, two stems) on the audio of `src` (optionally a part of it, file time) -> cached vocals.wav."""
    key = stem_key(src, start, end)
    out = work / "stems" / key / "vocals.wav"
    if out.exists():
        return out
    try:
        import demucs  # noqa: F401
    except ImportError:
        raise RuntimeError("vocal separation needs demucs: run `mv doctor --install demucs` (~2 GB with PyTorch)")
    out.parent.mkdir(parents=True, exist_ok=True)
    wav = out.parent / "mix.wav"
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-to", f"{end:.3f}"]
    subprocess.run(cmd + ["-i", str(src), "-vn", "-ac", "2", "-ar", "44100", str(wav)], check=True)
    print(f"[mv] demucs: separating vocals of {src.name} ...")
    subprocess.run([sys.executable, "-m", "demucs", "--two-stems", "vocals", "-n", "htdemucs", "-o", str(out.parent / "sep"),
                    str(wav)], check=True)
    got = next((out.parent / "sep").rglob("vocals.wav"))
    got.replace(out)
    return out


# ------------------------------------------------------------------------------------------------------ envelopes
def envelope(path: Path, gate_db: float = -30.0):
    """(syllable-onset envelope gated to voiced frames, voiced mask) at 100 frames/s."""
    import numpy as np
    import librosa
    y = load_audio(path, SR)
    o = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP, aggregate=np.median)
    r = librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0][: len(o)]
    v = librosa.amplitude_to_db(r, ref=np.max) > gate_db
    return o * v, v.astype(float)


def phrases(vocals: Path, offset: float = 0.0, pause: float = 0.22, min_len: float = 0.8, gate_db: float = -28.0):
    """Phrase starts in a vocal stem: voice onset after a pause >= `pause` s, phrase >= `min_len` s.
    -> [(start, length)] with start in original-video time (stem time + offset)."""
    import numpy as np
    import librosa
    y = load_audio(vocals, SR)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=HOP)[0]
    act = librosa.amplitude_to_db(rms, ref=np.max) > gate_db
    dt = HOP / SR
    out, quiet, i = [], 0.0, 1
    while i < len(act):
        if not act[i]:
            quiet += dt
            i += 1
            continue
        if quiet >= pause:
            j, q = i, 0.0
            while j < len(act) and q < pause:
                q = q + dt if not act[j] else 0.0
                j += 1
            length = (j - i) * dt - q
            if length >= min_len:
                out.append((round(i * dt + offset, 2), round(length, 2)))
        quiet = 0.0
        i += 1
    return out


def offset_between(a: Path, b: Path, a0: float = 0.0, b0: float = 0.0, sr: int = 8000, hop: int = 80):
    """Two recordings of the same show (two uploads, two cameras): new = old + offset, both in original-video time
    (a0 / b0 = where each file starts in its original video). -> (offset, confidence ratio best/runner-up)."""
    import numpy as np
    import librosa
    ya, yb = load_audio(a, sr), load_audio(b, sr)
    ea = librosa.onset.onset_strength(y=ya, sr=sr, hop_length=hop)
    eb = librosa.onset.onset_strength(y=yb, sr=sr, hop_length=hop)
    ea, eb = (ea - ea.mean()) / (ea.std() + 1e-9), (eb - eb.mean()) / (eb.std() + 1e-9)
    n = 1 << (len(ea) + len(eb)).bit_length()
    c = np.fft.irfft(np.conj(np.fft.rfft(ea, n)) * np.fft.rfft(eb, n), n)
    lags = np.arange(n)
    lags[lags > n // 2] -= n
    k = int(np.argmax(c))
    far = np.abs(lags - lags[k]) > int(2 * sr / hop)
    second = float(np.max(np.where(far, c, -np.inf)))
    lag = lags[k] * hop / sr
    return round(b0 + lag - a0, 3), round(float(c[k] / second), 2) if second > 0 else 9.9


# ------------------------------------------------------------------------------------------------------ lip matching
def match_line(q, qv, env, voiced, speeds, top: int = 400, min_voiced: float = 0.88):
    """Best windows of a live vocal envelope for one song line. q/qv = song envelope + voiced mask of the line.
    -> [(corr, start_frame_in_env, speed)] sorted, before any range / picture filtering."""
    import numpy as np
    n = len(q)
    qz = (q - q.mean()) / (q.std() + 1e-6)
    out = []
    for sp in speeds:
        x = np.arange(0, len(env) - 1, sp)
        es = np.interp(x, np.arange(len(env)), env)         # es[k] = env at source frame k*sp
        vs = np.interp(x, np.arange(len(voiced)), voiced)
        if len(es) < n + 1:
            continue
        w = np.lib.stride_tricks.sliding_window_view(es, n)
        mu, sd = w.mean(1), w.std(1) + 1e-6
        c = ((w - mu[:, None]) * qz[None, :]).sum(1) / (sd * n)
        for k in np.argsort(-c)[:top]:
            lv = vs[k:k + n]
            if qv.any() and lv[qv[: len(lv)]].mean() < min_voiced:     # he must voice the whole line
                continue
            out.append((float(c[k]), float(k * sp), float(sp)))
    out.sort(reverse=True)
    return out


def lipmatch(song_vocals: Path, lines: list[dict], sources: list[dict], speeds=None, per_line: int = 8,
             min_gap: float = 1.0):
    """Per song line, the live moments whose syllable rhythm matches it best.
    sources: [{id, vocals (stem path), stem_start (original time where the stem starts), ranges [(t0, t1)] or None}]
    -> [{line, start, end, text, cands: [{src, t (original time at the line start), speed, score}]}]"""
    import numpy as np
    speeds = speeds or [round(x, 3) for x in np.arange(0.85, 1.201, 0.025)]
    song, song_v = envelope(song_vocals)
    envs = {s["id"]: envelope(Path(s["vocals"])) for s in sources}
    res = []
    for li, ln in enumerate(lines):
        a, b = float(ln["start"]) - 0.05, float(ln["end"]) + 0.05
        q, qv = song[int(a * FPS): int(b * FPS)], song_v[int(a * FPS): int(b * FPS)] > 0
        dur = b - a
        cands = []
        for s in sources:
            e, v = envs[s["id"]]
            for corr, f0, sp in match_line(q, qv, e, v, speeds):
                t0 = s["stem_start"] + f0 / FPS
                if s.get("ranges") and not any(r0 <= t0 and t0 + dur * sp <= r1 for r0, r1 in s["ranges"]):
                    continue
                t = round(t0 + 0.05 * sp, 2)
                if all(not (c["src"] == s["id"] and abs(c["t"] - t) < min_gap) for c in cands):
                    cands.append({"src": s["id"], "t": t, "speed": sp, "score": round(corr, 3)})
                if sum(1 for c in cands if c["src"] == s["id"]) >= per_line:
                    break
        cands.sort(key=lambda c: -c["score"])
        res.append({"line": li, "start": float(ln["start"]), "end": float(ln["end"]), "text": ln["text"],
                    "cands": cands[: per_line * 2]})
    return res


def picture_scores(emb, frames: list[Path]) -> list[float]:
    """SigLIP: how much each frame looks like 'rapping into the mic' minus how much it looks like the avoid list."""
    import match as MT
    look, avoid = MT.query_vector(emb, RAP_LOOK, RAP_AVOID)
    vecs = emb.images(frames)
    pos = [sum(x * y for x, y in zip(v, look)) for v in vecs]
    neg = [sum(x * y for x, y in zip(v, avoid)) for v in vecs]
    return [round(p - 0.5 * n, 4) for p, n in zip(pos, neg)]


def frame_at(video: Path, t_file: float, dst: Path, width: int = 384, label: str | None = None,
             font: str | None = None) -> Path:
    vf = f"scale={width}:-2"
    if label and font:
        font = font.replace("\\", "/").replace(":", "\\:")           # "C:/..." splits the filter args otherwise
        vf += (f",drawtext=fontfile='{font}':text='{label}':x=4:y=4:fontsize={max(12, width // 22)}:"
               "fontcolor=yellow:box=1:boxcolor=black@0.6")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t_file):.2f}", "-i", str(video), "-frames:v", "1",
                    "-vf", vf, "-pix_fmt", "yuvj420p", str(dst)], check=True)
    if not dst.exists():                                   # past the end of the file: grey tile keeps the grid
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s={width}x{width * 9 // 16}",
                        "-frames:v", "1", "-pix_fmt", "yuvj420p", str(dst)], check=True)
    return dst


def tile(frames: list[Path], cols: int, dst: Path) -> Path:
    """Frames of equal size into a grid (row by row)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if len(frames) == 1:
        dst.write_bytes(frames[0].read_bytes())
        return dst
    args = []
    for f in frames:
        args += ["-i", str(f)]
    lay = "|".join(f"{'+'.join(['w0'] * (k % cols)) or '0'}_{'+'.join(['h0'] * (k // cols)) or '0'}" for k in range(len(frames)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex",
                    f"xstack=inputs={len(frames)}:layout={lay}:fill=black", "-pix_fmt", "yuvj420p", str(dst)], check=True)
    return dst
