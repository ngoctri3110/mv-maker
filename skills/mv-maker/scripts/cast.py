"""Character scenes: cast and acting validation, word cues, and a mouth track measured from the narration."""
from __future__ import annotations

import math
from pathlib import Path
import re
import subprocess
import unicodedata

# Keep in step with motion/character.js and motion/cast.js (tests compare them).
LOOKS = ("linh", "minh", "bac-si", "ky-su", "ba", "robot")
MOODS = ("neutral", "happy", "laugh", "sad", "angry", "shocked", "worried", "thinking", "smug", "determined")
MOVES = ("idle", "explain", "point", "think", "shrug", "cheer", "wave", "facepalm", "stop", "crossed", "nod", "shake",
         "lean", "startle")
GAZES = ("camera", "other", "board", "up", "down", "away")
SETS = ("room", "lab")
FRAMINGS = ("auto", "wide", "two", "close")
FIELDS = {"cast", "acting", "speaker", "set", "framing"}
COLORS = {"skin", "hair", "top", "legs"}
RATE = 16000


def _number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0


def is_cue(x):
    """Seconds into the scene, or "@words" spoken in it ("@words#2" for the second time)."""
    return _number(x) or isinstance(x, str) and bool(_words(re.sub(r"#\d+$", "", x[1:]))) and x.startswith("@")


def validate(cfg):
    cast = cfg.get("cast")
    if not isinstance(cast, list) or not 1 <= len(cast) <= 2 or not all(isinstance(c, dict) for c in cast):
        raise ValueError("story-cast needs a cast of one or two characters")
    for c in cast:
        if set(c) - {"name", "look", "voice", "colors"}:
            raise ValueError(f"unknown cast fields: {set(c) - {'name', 'look', 'voice', 'colors'}}")
        if not isinstance(c.get("name"), str) or not c["name"].strip() or c.get("look") not in LOOKS:
            raise ValueError(f"each cast member needs a name and a look ({', '.join(LOOKS)})")
        if not isinstance(c.get("voice", ""), str):
            raise ValueError("cast voice must be a voice name")
        colors = c.get("colors", {})
        if not isinstance(colors, dict) or set(colors) - COLORS or not all(
                isinstance(v, str) and re.fullmatch("#[a-fA-F0-9]{6}", v) for v in colors.values()):
            raise ValueError(f"cast colors: #RRGGBB for {', '.join(sorted(COLORS))}")
    names = [c["name"] for c in cast]
    if len(set(names)) != len(names):
        raise ValueError("cast names must differ")
    if cfg.get("speaker") is not None and cfg["speaker"] not in names:
        raise ValueError(f"speaker must be one of {', '.join(names)}")
    if cfg.get("set", "room") not in SETS or cfg.get("framing", "auto") not in FRAMINGS:
        raise ValueError(f"set: {', '.join(SETS)}. framing: {', '.join(FRAMINGS)}")
    acting = cfg.get("acting", [])
    if not isinstance(acting, list):
        raise ValueError("acting must be a list")
    for a in acting:
        if not isinstance(a, dict) or set(a) - {"at", "who", "mood", "do", "look"} or not is_cue(a.get("at")):
            raise ValueError('acting entries need `at` (seconds or "@word") and who, mood, do or look')
        if len(names) == 2 and a.get("who") is None and cfg.get("speaker") is None:
            raise ValueError("acting needs `who` when two characters share a scene without a speaker")
        if a.get("who") is not None and a["who"] not in names:
            raise ValueError(f"acting who must be one of {', '.join(names)}")
        for key, allowed in (("mood", MOODS), ("do", MOVES), ("look", GAZES)):
            if key in a and a[key] not in allowed:
                raise ValueError(f"acting {key}: {', '.join(allowed)}")
        if not {"mood", "do", "look"} & set(a):
            raise ValueError("acting entries need a mood, do or look")


def _words(text):
    return re.findall(r"\w+", unicodedata.normalize("NFC", str(text)).lower())


def voice_track(audio, start, seconds, fps, frames):
    """[[open, wide], ...] per frame from the sound itself. Silence closes the mouth, bright vowels widen it."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.4f}", "-t", f"{seconds + .1:.4f}", "-i",
                          str(audio), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True)
    y = np.frombuffer(raw.stdout, np.float32)
    win, half = 640, 320
    y = np.pad(y, (half, max(0, int(seconds * RATE) + 2 * win - len(y))))
    hz = np.fft.rfftfreq(win, 1 / RATE)
    hann = np.hanning(win)
    level, bright = np.zeros(frames), np.zeros(frames)
    for i in range(frames):
        a = int(i / fps * RATE)
        power = np.abs(np.fft.rfft(y[a:a + win] * hann)) ** 2
        low, high = power[(hz >= 250) & (hz < 1000)].sum(), power[(hz >= 1600) & (hz < 3600)].sum()
        level[i] = math.sqrt(power[(hz >= 120) & (hz < 4000)].sum()) / win
        bright[i] = high / (low + high + 1e-9)
    top = float(np.percentile(level, 92)) if frames else 0
    if top < 2e-4:  # nobody speaks here
        return [[0.0, 0.0] for _ in range(frames)]
    opened = np.clip((level / top - .12) / .8, 0, 1) ** .8
    out, prev = [], 0.0
    for i in range(frames):
        prev = max(opened[i], prev - 7.5 / fps)  # opens at once, closes within about four frames
        out.append([round(float(prev), 3), round(float(np.clip((bright[i] - .12) * 3.2, -.7, 1)), 3)])
    return out


def flap(lines, start, fps, frames):
    """Mouth without a recording: about four and a half syllables a second while a line is on."""
    out = []
    for i in range(frames):
        t = start + i / fps
        talking = any(line["start"] <= t < line["end"] for line in lines)
        out.append([round(abs(math.sin(t * math.pi * 4.5)) ** .8 * .8, 3) if talking else 0.0,
                    round(.4 * math.sin(t * 5.3), 3)])
    return out


def _anchors(phrases, voiced, gap):
    """Match the pauses in the recording to the punctuation, in order. -> [(share of the text, index in voiced)]"""
    total, pauses = sum(phrases), [i for i in range(1, len(voiced)) if voiced[i] - voiced[i - 1] > gap]
    out, done, last = [(0, 0)], 0, 0
    for size in phrases[:-1]:
        done += size
        want = done / total * len(voiced)
        near = [i for i in pauses if i > last and abs(i - want) < max(6, .16 * len(voiced))]
        if near:
            # The longest pause wins, unless another one is much closer to the expected place.
            last = max(near, key=lambda i: min(.5, voiced[i] - voiced[i - 1]) - abs(i - want) / len(voiced) * 1.5)
            out.append((done / total, last))
    return out + [(1, len(voiced))]


def word_times(lines, start, length, mouth, fps):
    """[(word, seconds into the scene)]. Uses aligned word times when present. Otherwise spreads the text over the
    voiced frames of the line, phrase by phrase, so pauses do not pull later words forward."""
    out = []
    for line in lines:
        timed = line.get("words") or []
        if timed:
            for word, a, b in timed:
                parts = _words(word)
                out += [(w, float(a) - start + (float(b) - float(a)) * k / len(parts)) for k, w in enumerate(parts)]
            continue
        phrases = [p for p in (_words(x) for x in re.split(r"[.,;:!?\u2026]+", str(line["text"]))) if p]
        sizes = [sum(len(w) + 1 for w in p) for p in phrases]
        total = sum(sizes)
        a, b = max(0, float(line["start"]) - start), min(length, float(line["end"]) - start)
        frames = range(int(a * fps), min(len(mouth), math.ceil(b * fps))) if mouth else ()
        voiced = [i / fps for i in frames if mouth[i][0] > .12]
        marks = _anchors(sizes, voiced, .11) if voiced else []
        done = 0
        for w in (w for p in phrases for w in p):
            share = done / total
            if voiced:
                (s0, i0), (s1, i1) = next((m, n) for m, n in zip(marks, marks[1:]) if share < n[0])
                out.append((w, voiced[min(len(voiced) - 1, int(i0 + (share - s0) / (s1 - s0) * (i1 - i0) + 1e-6))]))
            else:
                out.append((w, a + (b - a) * share))
            done += len(w) + 1
    return out


def spoken_times(lines, audio, song_start, start, length, fps):
    """word_times for a scene, measured on the recording when there is one."""
    frames = max(1, math.ceil(length * fps))
    heard = voice_track(audio, song_start + start, length, fps, frames) if audio and Path(audio).is_file() \
        else flap(lines, start, fps, frames)
    return word_times(lines, start, length, heard, fps)


def resolve(cue, words, length):
    """A cue in seconds. "@words" must be spoken in the scene."""
    if not isinstance(cue, str):
        return float(cue)
    text, _, nth = cue[1:].partition("#")
    want, spoken = _words(text), [w for w, _ in words]
    hits = [words[i][1] for i in range(len(spoken) - len(want) + 1) if spoken[i:i + len(want)] == want]
    n = int(nth or 1)
    if not 1 <= n <= len(hits):
        raise ValueError(f'cue "{cue}" is not spoken in this scene ({len(hits)} matches): {" ".join(spoken)[:120]}')
    return round(min(max(0.0, hits[n - 1]), length), 3)


def prepare(cfg, lines, audio, song_start, start, length, fps):
    """-> (config with cues in seconds, mouth track for the whole scene). start and length describe the full scene."""
    frames = max(1, math.ceil(length * fps))
    uses_words = any(isinstance(c, str) for c in
                     [*cfg.get("cues", []), *(a["at"] for a in cfg.get("acting", []))])
    talks = cfg.get("speaker") is not None
    mouth = []
    if talks or uses_words:
        if audio and Path(audio).is_file():
            mouth = voice_track(audio, song_start + start, length, fps, frames)
        else:
            mouth = flap(lines, start, fps, frames)
    words = word_times(lines, start, length, mouth, fps) if uses_words else []
    cfg = dict(cfg)
    if "cues" in cfg:
        cfg["cues"] = [resolve(c, words, length) for c in cfg["cues"]]
        if cfg["cues"] != sorted(set(cfg["cues"])):
            raise ValueError(f"cues must land in order: {cfg['cues']}")
    if cfg.get("acting"):
        default = cfg.get("speaker") or cfg["cast"][0]["name"]
        cfg["acting"] = sorted(({"who": default, **a, "at": resolve(a["at"], words, length)} for a in cfg["acting"]),
                               key=lambda a: a["at"])
    return cfg, mouth if talks else []
