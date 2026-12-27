"""Make a flat synthetic voice act: widen its melody, stress the loud syllables, push or soften it.

Run with the VieNeu venv python (needs numpy). Arg: a JSON file [{path, emotion}]. Rewrites each 16-bit mono wav.
`--spread <wavs>` only measures: prints {file name: melody spread in semitones} (flat reading 6-8, acting 10-15).
Pitch-synchronous overlap-add: pitch and speed change, the timbre (formants) stays.
"""
import json
import os
import sys
import wave

import numpy as np

# range = melody spread, shift = semitones, stress = extra semitones on loud syllables, tempo, gain dB, drive = shout edge
EMOTIONS = {
    "angry": dict(range=1.45, shift=1.0, stress=2.4, tempo=1.08, gain=3.0, drive=1.9),
    "excited": dict(range=1.4, shift=0.8, stress=1.6, tempo=1.04, gain=1.5, drive=1.2),
    "tease": dict(range=1.45, shift=0.0, stress=1.2, tempo=1.0, gain=0.5, drive=1.0),
    "sad": dict(range=0.95, shift=-0.8, stress=0.4, tempo=0.9, gain=-1.5, drive=1.0),
}


def read(path):
    with wave.open(path) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        y = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32768
    return y[::ch], sr


def pitch_track(y, sr, hop):
    """f0 per hop (0 = unvoiced) by normalised autocorrelation, cleaned with a median filter."""
    n = int(sr * 0.032)
    lo, hi = int(sr / 520), int(sr / 130)
    pad = np.concatenate([np.zeros(n), y, np.zeros(2 * n + hi)])
    f0, rms = [], []
    for c in range(0, len(y), hop):
        a = pad[c + n // 2:c + n // 2 + n]
        rms.append(np.sqrt(np.mean(a * a)))
        seg = pad[c + n // 2:c + n // 2 + n + hi]
        size = 1 << int(np.ceil(np.log2(len(seg) + n)))
        r = np.fft.irfft(np.fft.rfft(seg, size) * np.conj(np.fft.rfft(a, size)), size)[:hi + 1]
        cs = np.concatenate([[0], np.cumsum(seg * seg)])
        e = np.sqrt((cs[n:n + hi + 1] - cs[:hi + 1]) * (np.sum(a * a) + 1e-12)) + 1e-9
        q = r / e
        win = q[lo:hi]
        best = win.max()
        # the shortest lag close to the best one: avoids octave-down errors
        k = lo + int(np.argmax(win >= best * 0.93))
        while k + 1 < hi and q[k + 1] > q[k]:
            k += 1
        f0.append(sr / k if best > 0.6 and rms[-1] > 0.008 else 0.0)
    f0, rms = np.array(f0), np.array(rms)
    out = f0.copy()
    for i in range(len(f0)):
        w = f0[max(0, i - 3):i + 4]
        v = w[w > 0]
        out[i] = np.median(v) if f0[i] > 0 and len(v) >= 3 else 0.0
    return out, rms


def smooth(x, n):
    k = np.hanning(n + 2)[1:-1]
    return np.convolve(np.pad(x, n // 2, mode="edge"), k / k.sum(), "same")[n // 2:n // 2 + len(x)]


def act(y, sr, e):
    hop = int(sr * 0.005)
    f0, rms = pitch_track(y, sr, hop)
    voiced = f0 > 0
    if voiced.sum() < 10:
        return y
    med = np.median(f0[voiced])
    idx = np.arange(len(f0))
    full = np.interp(idx, idx[voiced], f0[voiced])
    st = 12 * np.log2(full / med)
    loud = np.clip(smooth(rms, 25) / np.percentile(rms[voiced], 75) - 0.7, 0, 0.8) / 0.8
    move = np.clip(smooth(st, 5) * (e["range"] - 1), -4, 5) + e["shift"] + e["stress"] * loud
    ratio = 2 ** (smooth(np.clip(move, -5, 7), 7) / 12)
    # analysis marks: one per period on the local peak, every 5 ms where unvoiced
    marks, t = [], 0
    while t < len(y):
        k = min(len(f0) - 1, t // hop)
        if voiced[k]:
            p = int(sr / f0[k])
            a = max(0, t - p // 5)
            seg = y[a:t + p // 5 + 1]
            if len(marks) and voiced[min(len(f0) - 1, marks[-1] // hop)] and len(seg):
                t = max(marks[-1] + p // 2, a + int(np.argmax(seg)))
            elif len(seg):
                t = t + int(np.argmax(y[t:t + p])) if t + 1 < len(y) else t
        else:
            p = hop
        marks.append(t)
        t += p
    marks = np.array(marks)
    out = np.zeros(int(len(y) / e["tempo"]) + sr // 10)
    norm = np.zeros_like(out)
    pos = 0.0
    while True:
        src = pos * e["tempo"]
        if src >= len(y) - 1:
            break
        i = int(np.argmin(np.abs(marks - src))) if len(marks) < 64 else int(np.clip(np.searchsorted(marks, src), 1, len(marks) - 1))
        if i and abs(marks[i - 1] - src) < abs(marks[i] - src):
            i -= 1
        m = marks[i]
        k = min(len(f0) - 1, m // hop)
        p = int(sr / f0[k]) if voiced[k] else hop
        win = np.hanning(2 * p + 1)
        a, b = m - p, m + p + 1
        o = int(pos) - p
        ca, cb = max(0, -a, -o), min(2 * p + 1, 2 * p + 1 - (b - len(y)), 2 * p + 1 - (o + 2 * p + 1 - len(out)))
        if cb > ca:
            out[o + ca:o + cb] += y[a + ca:a + cb] * win[ca:cb]
            norm[o + ca:o + cb] += win[ca:cb]
        pos += p / ratio[k] if voiced[k] else p
    out = out[:int(len(y) / e["tempo"])] / np.maximum(norm[:int(len(y) / e["tempo"])], 0.35)
    if e["drive"] > 1:  # presence lift and soft saturation: the edge of a raised voice
        spec = np.fft.rfft(out)
        f = np.fft.rfftfreq(len(out), 1 / sr)
        spec *= 1 + 0.45 * (e["drive"] - 1) * np.exp(-((np.log2(np.maximum(f, 1) / 2900)) ** 2) / 0.7)
        out = np.fft.irfft(spec, len(out))
        top = np.percentile(np.abs(out), 99.5) + 1e-9
        out = np.tanh(out / top * e["drive"]) / np.tanh(e["drive"]) * top
    out *= 10 ** (e["gain"] / 20)
    return out * min(1, 0.97 / (np.abs(out).max() + 1e-9))


def spread(path):
    y, sr = read(path)
    f0, _ = pitch_track(y, sr, int(sr * 0.01))
    f0 = f0[f0 > 0]
    return round(float(12 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10))), 2) if len(f0) > 5 else 0.0


if __name__ == "__main__" and sys.argv[1] == "--spread":
    print(json.dumps({os.path.basename(p): spread(p) for p in sys.argv[2:]}))
elif __name__ == "__main__":
    for j in json.load(open(sys.argv[1], encoding="utf-8")):
        y, sr = read(j["path"])
        z = act(y, sr, EMOTIONS[j["emotion"]])
        with wave.open(j["path"], "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes((z * 32767).astype("<i2").tobytes())
