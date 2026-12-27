"""Music and sound effects for narrated diagrams, synthesised here: nothing is sampled or downloaded.

The bed follows the story. Every scene has a mood, all moods share one beat grid, so the music changes at the scene
and never jumps. Effects land on the same resolved times the picture uses. The mix is made at render time from the
narration, so a new recording moves everything with it."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import wave

SR = 48000
VERSION = 1
MOODS = ("curious", "tension", "light", "feed", "sad", "uplift", "none")
FIELDS = {"music", "sfx", "volume", "bpm"}


def validate(cfg):
    if not isinstance(cfg, dict) or set(cfg) - FIELDS:
        raise ValueError("soundtrack: music, sfx, volume, bpm")
    if not isinstance(cfg.get("music", True), (bool, str)) or not isinstance(cfg.get("sfx", True), bool):
        raise ValueError("soundtrack: music is true, false or a file in the project; sfx is true or false")
    volume, bpm = cfg.get("volume", 0), cfg.get("bpm", 100)
    if type(volume) not in (int, float) or not -24 <= volume <= 12:
        raise ValueError("soundtrack volume: -24 to 12 dB, relative to the default level")
    if type(bpm) not in (int, float) or not 60 <= bpm <= 160:
        raise ValueError("soundtrack bpm: 60 to 160")
    return cfg


def scenes(p):
    """(shot, motion config with every time in seconds) for the tech-night scenes of a project."""
    import motion
    out = []
    for shot in p.shots:
        for layer in shot.get("layers") or []:
            opts = p.motion_opts(layer.get("src"))
            if opts and opts.get("style") == "tech-night":
                start, end = float(shot["start"]), float(shot["end"])
                out.append((start, end, motion.resolved(p, opts, start, end - start, p.sb.get("fps", 30))[0]))
    return out


def plan_music(rows):
    """[(start, mood)], [reveal times]. A scene without a mood gets one from its place in the story."""
    beats, reveals = [], []
    for i, (start, _, cfg) in enumerate(rows):
        mood = cfg.get("mood")
        if not mood:
            question = str(cfg.get("title", "")).rstrip().endswith("?")
            if i == len(rows) - 1 and i:
                mood = "uplift"
            elif question:
                mood = "tension"
            elif cfg.get("kind") in ("title", "number", "list", "compare"):
                mood = "light"
            else:
                mood = "curious"
        if not beats or beats[-1][1] != mood:
            beats.append((start, mood))
        if "reveal" in cfg:
            reveals.append(start + cfg["reveal"])
    return beats, reveals


def plan_effects(rows):
    """[(time, effect, gain)] in seconds of the whole video."""
    out = []
    for i, (start, end, cfg) in enumerate(rows):
        def add(at, name, gain=1.0):
            if at < end - start:
                out.append((round(start + at, 4), name, gain))
        if i and not cfg.get("carried"):
            add(0, "whoosh", .8)
        if cfg.get("host") and cfg.get("host_in", True):
            add(.08, "pop", .7)
        kind = cfg.get("kind", "title")
        for n, at in enumerate(cfg.get("cues", [])):
            if kind == "number":
                add(at, "hit" if n == 0 and "reveal" not in cfg else "tick", .55)
            else:
                add(at, dict(list="check", chat="pop", bars="rise").get(kind, "tick"), .9)
        for e in cfg.get("events", []):
            at = e["at"]
            if at <= 0 and cfg.get("carried"):
                continue
            path = e.get("send")
            if path:
                hop = e.get("time", .9)
                add(at, "zip")
                for h in range(1, len(path)):
                    add(at + hop * h, "blip", .9)
            if "traffic" in e and not e.get("stop"):
                add(at, "zip", .8)
            tone, state = e.get("tone"), e.get("state")
            if state == "broken" or tone == "red" and "tag" in e:
                add(at, "error")
            elif state == "ok" or tone == "mint" and "tag" in e:
                add(at, "ding", .8)
            elif "tag" in e or "show" in e or state:
                add(at + (.5 if "show" in e else 0), "pop")      # parts appear once the others made room
            elif "focus" in e:
                add(at, "whoosh", .5)
            elif "line" in e:
                add(at, "key", .8)
            elif "note" in e or "meter" in e:
                add(at, "tick", .7)
    # Two of the same sound at the same moment only get louder, not clearer.
    last, kept = {}, []
    for at, name, gain in sorted(out):
        if at - last.get(name, -9) >= .09:
            kept.append((at, name, gain))
            last[name] = at
    return kept


class Synth:
    def __init__(self, seconds, seed=11):
        import numpy as np
        self.np, self.rng, self.memo = np, np.random.default_rng(seed), {}
        self.n, self.level = int(seconds * SR), 1.0

    def empty(self):
        return self.np.zeros((self.n, 2), "float32")

    def t(self, seconds):
        return self.np.arange(int(seconds * SR)) / SR

    def place(self, out, x, at, gain=1.0, pan=0.0):
        i = int(at * SR)
        if i < 0 or i >= len(out):
            return
        x, gain = x[:len(out) - i], gain * self.level
        out[i:i + len(x), 0] += x * gain * min(1, 1 - pan)
        out[i:i + len(x), 1] += x * gain * min(1, 1 + pan)

    def note(self, name, *args):
        """Notes repeat a lot: compute each one once."""
        key = (name, *args)
        if key not in self.memo:
            self.memo[key] = getattr(self, "_" + name)(*args).astype("float32")
        return self.memo[key]

    def noise(self, seconds, low, high):
        np, n = self.np, int(seconds * SR)
        f = np.fft.rfft(self.rng.standard_normal(n))
        hz = np.fft.rfftfreq(n, 1 / SR)
        f *= 1 / (1 + (low / np.maximum(hz, 1)) ** 4) / (1 + (hz / high) ** 4)
        x = np.fft.irfft(f, n)
        return x / (np.std(x) + 1e-9)

    def release(self, x, seconds=.02):
        n = min(len(x), int(seconds * SR))
        x[-n:] *= self.np.linspace(1, 0, n)
        return x

    # instruments
    def _pad(self, midi, seconds, bright):
        np, t, f = self.np, self.t(seconds), hz(midi)
        x = sum(np.sin(2 * np.pi * f * k * d * t + k * d * 9) / k ** (2.3 - bright)
                for k in range(1, 7) for d in (.9965, 1, 1.0035))
        attack = min(.7, seconds / 3)
        return .045 * x * np.minimum(1, t / attack) * np.minimum(1, (seconds - t) / attack)

    def _keys(self, midi, seconds):
        np, t, f = self.np, self.t(seconds), hz(midi)
        x = np.sin(2 * np.pi * f * t + 1.7 * np.exp(-t * 7) * np.sin(2 * np.pi * f * t))
        x += .22 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 16)
        return self.release(.16 * x * np.exp(-t * 2.6) * np.minimum(1, t * 260))

    def _bell(self, midi, seconds):
        np, t, f = self.np, self.t(seconds), hz(midi)
        x = np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 3.99 * t) * np.exp(-t * 9)
        return self.release(.1 * x * np.exp(-t * 4.2) * np.minimum(1, t * 500))

    def _bass(self, midi, seconds):
        np, t, f = self.np, self.t(seconds), hz(midi)
        x = np.tanh(1.5 * (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)))
        return self.release(.3 * x * np.exp(-t * 1.5) * np.minimum(1, t * 160), .04)

    def _kick(self):
        np, t = self.np, self.t(.3)
        return self.release(.5 * np.sin(2 * np.pi * np.cumsum(46 + 95 * np.exp(-t * 34)) / SR) * np.exp(-t * 13))

    def _hat(self, seconds):
        return .035 * self.noise(seconds, 7000, 16000) * self.np.exp(-self.t(seconds) * 4.5 / seconds)

    def _snap(self):
        return .07 * self.noise(.14, 1100, 5200) * self.np.exp(-self.t(.14) * 36)

    # effects
    def _whoosh(self):
        np, t = self.np, self.t(.55)
        return .085 * self.noise(.55, 350, 2600) * np.sin(np.pi * t / .55) ** 2.4

    def _zip(self):
        np, t = self.np, self.t(.26)
        tone = np.sin(2 * np.pi * np.cumsum(520 + 900 * (t / .26) ** 1.5) / SR)
        return (.1 * tone + .03 * self.noise(.26, 1500, 7000)) * np.sin(np.pi * t / .26) ** 1.4

    def _blip(self):
        np, t = self.np, self.t(.16)
        return self.release(.2 * np.sin(2 * np.pi * 1046.5 * t) * np.exp(-t * 34) * np.minimum(1, t * 900))

    def _pop(self):
        np, t = self.np, self.t(.12)
        return self.release(.3 * np.sin(2 * np.pi * np.cumsum(360 + 560 * np.exp(-t * 60)) / SR) * np.exp(-t * 42))

    def _tick(self):
        np, t = self.np, self.t(.07)
        return self.release((.13 * np.sin(2 * np.pi * 1900 * t) + .05 * self.noise(.07, 2500, 9000)) * np.exp(-t * 95))

    def _key(self):
        np, t = self.np, self.t(.08)
        return self.release((.07 * self.noise(.08, 900, 5000) + .12 * np.sin(2 * np.pi * 240 * t)) * np.exp(-t * 80))

    def _ding(self):
        np, t = self.np, self.t(1.0)
        a = np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 6.5)
        b = np.sin(2 * np.pi * 1760 * t) * np.exp(-(t - .09) * 5.5) * (t > .09) * np.minimum(1, (t - .09).clip(0) * 600)
        return self.release(.13 * (a * np.minimum(1, t * 600) + b))

    def _check(self):
        np, t = self.np, self.t(.3)
        return self.release(.13 * np.sin(2 * np.pi * np.where(t < .06, 990, 1485) * t) * np.exp(-t * 16) * np.minimum(1, t * 600))

    def _rise(self):
        np, t = self.np, self.t(.45)
        return self.release(.15 * np.sin(2 * np.pi * np.cumsum(330 + 520 * t / .45) / SR) * np.sin(np.pi * t / .45) ** .8)

    def _error(self):
        np, t = self.np, self.t(.42)
        x = np.tanh(3 * np.sin(2 * np.pi * 138 * t)) + np.tanh(3 * np.sin(2 * np.pi * 146 * t))
        gate = (t < .13) | (t > .19)
        gate = np.convolve(gate, np.ones(240) / 240, "same")
        return self.release(.085 * x * gate * np.exp(-t * 4), .06)

    def _hit(self):
        np, t = self.np, self.t(1.9)
        low = np.sin(2 * np.pi * np.cumsum(41 + 62 * np.exp(-t * 18)) / SR) * np.exp(-t * 2.8)
        return self.release(.5 * low + .035 * self.noise(1.9, 4000, 14000) * np.exp(-t * 3.4), .2)

    def _riser(self, seconds):
        np, t = self.np, self.t(seconds)
        x = .1 * self.noise(seconds, 500, 8000) * (t / seconds) ** 2.2
        return x + .07 * np.sin(2 * np.pi * np.cumsum(220 + 660 * (t / seconds) ** 2) / SR) * (t / seconds) ** 3

    def room(self, x, amount):
        """A small synthetic room: early taps that get quieter and darker."""
        np = self.np
        wet, rng = np.zeros_like(x), np.random.default_rng(5)
        for d in np.sort(rng.uniform(.019, .62, 16)):
            i, g = int(d * SR), .34 * np.exp(-d * 5.2)
            if i < len(x):
                wet[i:] += x[:len(x) - i, ::(-1 if rng.random() < .5 else 1)] * g
        return x + amount * (wet + np.roll(wet, 9, axis=0)) / 2


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


# (bass, chord) per bar. Each mood owns two progressions and swaps them, so a long scene does not circle one loop.
CHORDS = {
    "curious": ([(48, (60, 64, 67, 71)), (45, (57, 60, 64, 67)), (41, (57, 60, 64, 65)), (43, (55, 59, 62, 65))],
                [(41, (57, 60, 64, 65)), (43, (55, 59, 62, 67)), (40, (55, 59, 62, 64)), (45, (57, 60, 64, 67))]),
    "light": ([(48, (60, 64, 67, 74)), (41, (57, 60, 65, 67))], [(45, (57, 60, 64, 71)), (43, (59, 62, 67, 69))]),
    "tension": ([(45, (57, 60, 64)), (45, (57, 60, 65)), (41, (57, 60, 65)), (40, (56, 59, 64))],
                [(45, (57, 62, 64)), (44, (56, 59, 64)), (45, (57, 60, 64)), (40, (56, 59, 62))]),
    "feed": ([(45, (57, 60, 64)), (41, (57, 60, 65)), (48, (55, 60, 64)), (43, (55, 59, 62))],
             [(41, (57, 60, 65)), (43, (55, 59, 62)), (45, (57, 60, 64)), (45, (57, 60, 67))]),
    "sad": ([(45, (57, 60, 64)), (41, (57, 60, 65)), (48, (55, 60, 64)), (43, (55, 59, 62))],
            [(38, (57, 62, 65)), (45, (57, 60, 64)), (41, (57, 60, 65)), (40, (55, 59, 64))]),
    "uplift": ([(41, (57, 60, 65)), (43, (59, 62, 67)), (48, (60, 64, 67)), (45, (60, 64, 69))],
               [(48, (60, 64, 67)), (43, (59, 62, 67)), (45, (60, 64, 69)), (41, (57, 60, 65))]),
}


# Measured above 150 Hz, so the moods sound equally loud on a phone.
LEVEL = dict(curious=1.0, tension=1.31, light=1.03, feed=1.17, sad=1.17, uplift=1.09)


def compose(s, beats, reveals, length, bpm):
    """The bed. Moods switch on the beat nearest to their scene."""
    np, b = s.np, 60 / bpm
    dry, wet, rng = s.empty(), s.empty(), np.random.default_rng(23)
    marks = [(round(at / b), mood) for at, mood in beats] + [(int(np.ceil(length / b)), "none")]
    for (first, mood), (last, _) in zip(marks, marks[1:]):
        if mood == "none":
            continue
        motif, s.level = rng.integers(0, 4, 8), LEVEL[mood]
        for beat in range(first, last):
            k, at = beat - first, beat * b
            bar, pos = divmod(k, 4)
            bass, chord = CHORDS[mood][bar // 4 % 2][bar % len(CHORDS[mood][0])]
            live = 1 + .1 * rng.standard_normal()
            if bar % 8 == 0 and pos == 0:
                motif = rng.integers(0, 4, 8)       # a new figure every eight bars
            if pos == 0:
                hold = min(4, last - beat) * b * 1.12
                for i, m in enumerate(chord):
                    s.place(wet, s.note("pad", m, round(hold, 3), dict(sad=.0, tension=.1, uplift=.6).get(mood, .35)), at,
                            .8, (-.5, .5, -.2, .2)[i % 4])
            if mood == "tension":
                s.place(dry, s.note("bass", bass - 12, b * .8), at, .75)
                s.place(dry, s.note("kick"), at, .28 if pos else .45)
                s.place(dry, s.note("hat", .04), at + b / 2, .8 * live, .3)
                for half in (0, 1):                 # a dry pulse that small speakers can carry
                    s.place(wet, s.note("keys", chord[half], .45), at + half * b / 2, .5 * live, .2 - .4 * half)
                if bar % 2 and pos == 3:
                    s.place(wet, s.note("bell", chord[-1] + 12, 1.1), at, .55, -.3)
            elif mood == "sad":
                if pos == 0:
                    s.place(dry, s.note("bass", bass - 12, b * 3), at, .6)
                if pos in (1, 3) and motif[(bar * 2 + pos // 2) % 8] != 3:
                    s.place(wet, s.note("keys", chord[motif[bar % 8] % len(chord)] + 12, 2.2), at, .7 * live, .15)
            elif mood == "light":
                if pos == 0:
                    s.place(dry, s.note("bass", bass - 12, b * 2.4), at, .55)
                for half in (0, 1):
                    n = motif[(pos * 2 + half) % 8]
                    if n != 3 or half == 0:
                        s.place(wet, s.note("bell", chord[n % len(chord)] + 12, .9), at + half * b / 2, .6 * live, .25 - .5 * half)
            else:
                busy = mood in ("feed", "uplift")
                if pos in (0, 2):
                    s.place(dry, s.note("bass", bass - 12, b * 1.3), at, .9)
                elif busy or bar % 2:
                    s.place(dry, s.note("bass", bass, b * .5), at + b / 2, .55)
                if k >= 4:                              # drums join after one bar
                    if busy or pos == 0 or (pos == 2 and bar % 2):
                        s.place(dry, s.note("kick"), at + (b / 2 if pos == 2 and not busy else 0), .6 if busy else .5)
                    if pos in (1, 3):
                        s.place(dry, s.note("snap"), at, .9 * live, .12)
                    s.place(dry, s.note("hat", .04), at + b / 2, live, .3)
                    if busy:
                        s.place(dry, s.note("hat", .03), at + b * .75, .5 * live, -.3)
                for half in (0, 1):
                    n = motif[(pos * 2 + half) % 8]
                    if n != 3 or pos == 0:
                        s.place(wet, s.note("keys", chord[n % len(chord)] + (12 if half else 0), 1.3),
                                at + half * b / 2, .75 * live, -.3 + .15 * n)
    s.level = 1.0
    out = dry + s.room(wet, .9)
    for at in reveals:                               # breath, riser, hit
        a, z = int(max(0, at - 1.5) * SR), min(int(at * SR), len(out))
        fall = min(z - a, int(.12 * SR))
        if fall > 0:
            out[a:a + fall] *= np.linspace(1, 0, fall)[:, None]
            out[a + fall:z] = 0
        if at > 1.5:
            s.place(out, s.note("riser", 1.5), at - 1.5, 1.6)
        s.place(out, s.note("hit"), at, 1.4)
    return out


def read_audio(path, channels):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(channels), "-ar", str(SR), "-"],
                         check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, "float32").reshape(-1, channels)


def envelope(np, voice):
    """0..1: how much somebody is speaking, with a slow release so the music does not pump between words."""
    step = SR // 50
    n = -(-len(voice) // step)
    level = np.sqrt(np.square(np.pad(voice, (0, n * step - len(voice)))).reshape(n, step).mean(1))
    loud = np.percentile(level[level > 1e-4], 75) if (level > 1e-4).any() else 1
    speaking, value, out = level > loud * .12, 0.0, np.zeros(n)
    for i in range(n):
        value += ((.35 if speaking[i] else .035) * (speaking[i] - value))
        out[i] = value
    return np.interp(np.arange(len(voice)) / step, np.arange(n), out).astype("float32"), float(loud)


def build(p):
    """Narration + bed + effects as one file on the narration's clock. Cached until script, timing or voice change."""
    p = type(p)(p.root)                              # a short cut keeps the clock of the whole video
    cfg = validate(p.sb["soundtrack"])
    voice_file = (p.root / p.sb["audio"]).resolve() if p.sb.get("audio") else None
    if voice_file is None or not voice_file.is_file():
        raise ValueError("soundtrack needs the narration in audio:")
    rows = scenes(p)
    beats, reveals = plan_music(rows)
    effects = plan_effects(rows) if cfg.get("sfx", True) else []
    own = cfg.get("music", True)
    song = (p.root / own).resolve() if isinstance(own, str) else None
    if song and (not song.is_relative_to(p.root.resolve()) or not song.is_file()):
        raise ValueError(f"soundtrack music not found in the project: {own}")
    if not rows and own is True:
        raise ValueError("soundtrack music: true needs tech-night scenes. Name a music file for other styles")
    h = hashlib.sha256(json.dumps([VERSION, cfg, beats, reveals, effects, p.song0]).encode())
    h.update(Path(__file__).read_bytes())
    for file in filter(None, (voice_file, song)):
        h.update(file.read_bytes())
    dest = p.build / "soundtrack" / (h.hexdigest()[:20] + ".wav")
    if dest.is_file():
        return dest
    import numpy as np
    voice = read_audio(voice_file, 1)[:, 0]
    length = len(voice) / SR
    s = Synth(length)
    shift = p.song0
    speaking, loud = envelope(np, voice)
    mix = np.repeat(voice[:, None], 2, axis=1).copy()
    if own:
        if song:
            bed = read_audio(song, 2)
            bed = np.tile(bed, (-(-s.n // len(bed)), 1))[:s.n].copy()
        else:
            bed = compose(s, [(at + shift, m) for at, m in beats], [at + shift for at in reveals], length,
                          cfg.get("bpm", 100))
        rms = np.sqrt(np.mean(np.square(bed[np.abs(bed).max(1) > 1e-3]))) if np.abs(bed).max() > 1e-3 else 1
        # About 15 dB under the voice in the pauses, 21 dB under it while somebody speaks.
        gain = loud / rms * 10 ** ((cfg.get("volume", 0) - 15) / 20) * 10 ** (-6 * speaking / 20)
        fade = np.minimum(1, np.minimum(np.arange(s.n) / (.4 * SR), (s.n - np.arange(s.n)) / (1.2 * SR)))
        mix += bed * (gain * fade)[:, None]
    if effects:
        fx = s.empty()
        for i, (at, name, gain) in enumerate(effects):
            s.place(fx, s.note(name), at + shift, gain, (-.18, .18, 0)[i % 3])
        mix += s.room(fx, .35) * (loud * 5.2)
    peak = np.abs(mix).max()
    if peak > .97:
        mix *= .97 / peak
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".part")
    with wave.open(str(part), "wb") as w:
        w.setparams((2, 2, SR, 0, "NONE", ""))
        w.writeframes((mix * 32767).astype("<i2").tobytes())
    part.replace(dest)
    print(f"[mv] soundtrack: {len(beats)} music sections, {len(effects)} effects, {length:.1f}s")
    return dest
