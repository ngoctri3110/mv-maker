"""Synthesised sound effects for the duo style (no samples, stdlib only): sfx.write(name, path)."""
import array
import math
import random
import wave

SR = 48000


def _bell(t, f):
    return math.exp(-t * 6) * (math.sin(2 * math.pi * f * t) + 0.35 * math.sin(2 * math.pi * f * 2.76 * t) * math.exp(-t * 8))


def _notes(dur, notes):
    n = int(dur * SR)
    out = [0.0] * n
    for start, f, amp in notes:
        a = int(start * SR)
        for i in range(a, n):
            t = (i - a) / SR
            if t > 1.1:
                break
            out[i] += amp * _bell(t, f)
    return out


def sparkle():
    return _notes(1.3, [(k * 0.055, f, 0.5) for k, f in enumerate((1568, 1976, 2349, 3136, 3951))])


def tada():
    return _notes(1.5, [(0, f, 0.4) for f in (523, 659, 784)] + [(0.16, f, 0.5) for f in (784, 988, 1175, 1568)])


def boom():
    phase, out = 0.0, []
    for i in range(int(0.7 * SR)):
        t = i / SR
        phase += 2 * math.pi * (48 + 90 * math.exp(-t * 22)) / SR
        out.append(math.sin(phase) * math.exp(-t * 6.5))
    return out


def riser():
    rnd, lo, out, n = random.Random(7), 0.0, [], int(0.9 * SR)
    phase = 0.0
    for i in range(n):
        x = i / n
        lo += (0.02 + 0.35 * x * x) * (rnd.uniform(-1, 1) - lo)
        phase += 2 * math.pi * (220 + 660 * x * x) / SR
        out.append((lo * 0.9 + 0.14 * math.sin(phase)) * x * x * min(1, (1 - x) * 25))
    return out


def scratch():
    """Record scratch: the music is torn off."""
    rnd, out, lo = random.Random(3), [], 0.0
    for i in range(int(0.42 * SR)):
        t = i / SR
        sweep = abs(math.sin(2 * math.pi * 3.4 * t))
        lo += (0.08 + 0.75 * sweep) * (rnd.uniform(-1, 1) - lo)
        out.append((lo + 0.5 * math.sin(2 * math.pi * (300 + 1500 * sweep) * t)) * sweep * math.exp(-t * 3))
    return out


def heart():
    out = [0.0] * int(0.62 * SR)
    for start, amp in ((0, 1), (0.2, 0.75)):
        for i in range(int(start * SR), len(out)):
            t = i / SR - start
            out[i] += amp * math.sin(2 * math.pi * 58 * t) * math.exp(-t * 17)
    return out


def dun():
    """Low dramatic brass-like hit."""
    out = []
    for i in range(int(1.2 * SR)):
        t = i / SR
        v = sum(math.sin(2 * math.pi * f * k * t) / k for f in (73.4, 87.3, 110.0) for k in range(1, 7))
        out.append(v * min(1, t * 90) * math.exp(-t * 3.2))
    return out


def buzz():
    out = []
    for i in range(int(0.34 * SR)):
        t = i / SR
        v = sum(math.sin(2 * math.pi * 145 * k * t) / k for k in (1, 3, 5, 7))
        out.append(v * min(1, t * 120) * min(1, (0.34 - t) * 40) * (0 if 0.14 < t < 0.18 else 1))
    return out


SOUNDS = {"fx_scratch": scratch, "fx_heart": heart, "fx_dun": dun, "fx_buzz": buzz, "fx_sparkle": sparkle, "fx_tada": tada, "fx_boom": boom, "fx_riser": riser}


def write(name, path):
    y = SOUNDS[name]()
    top = max(map(abs, y)) or 1
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(array.array("h", [int(26000 * v / top) for v in y]).tobytes())
