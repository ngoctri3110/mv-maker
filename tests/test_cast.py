"""Character scenes: validation, word cues, mouth track, script import. Synthetic tones only."""
import argparse
import math
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills" / "mv-maker"
sys.path.insert(0, str(SKILL / "scripts"))
import cast  # noqa: E402
import explain  # noqa: E402
import motion  # noqa: E402
import mv  # noqa: E402

PAIR = [dict(name="A", look="linh"), dict(name="B", look="robot")]


def tone(path, spans, seconds, rate=16000):
    """A voice-like buzz during spans, silence elsewhere."""
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 400 * i / rate))
                                           if any(a <= i / rate < b for a, b in spans) else 0)
                               for i in range(int(seconds * rate))))


class CastTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_names_match_the_renderer(self):
        js = (SKILL / "motion" / "character.js").read_text(encoding="utf-8")
        scene = (SKILL / "motion" / "cast.js").read_text(encoding="utf-8")
        block = lambda text, start, end: text.split(start, 1)[1].split(end, 1)[0]
        self.assertEqual(tuple(re.findall(r"^  '?([\w-]+)'?:\{", block(js, "LOOKS={", "\n};"), re.M)), cast.LOOKS)
        self.assertEqual(tuple(re.findall(r"^  (\w+):M\(", block(js, "MOODS={", "\n};"), re.M)), cast.MOODS)
        self.assertEqual(tuple(re.findall(r"'(\w+)'", block(js, "MOVES=[", "]"))), cast.MOVES)
        self.assertEqual(set(re.findall(r"(\w+):(?:\(\)|d)=>", block(scene, "const eyes={", "};"))), set(cast.GAZES))

    def test_validation(self):
        ok = dict(style="story-cast", cast=PAIR, speaker="A", acting=[dict(at="@hello", mood="happy")])
        self.assertEqual(motion.normalize(ok)["speaker"], "A")
        for bad in (dict(cast=[]), dict(cast=PAIR + PAIR), dict(cast=[PAIR[0], PAIR[0]]), dict(speaker="C"),
                    dict(cast=[dict(name="A", look="nobody")]), dict(set="moon"), dict(framing="drone"),
                    dict(acting=[dict(at=1)]), dict(acting=[dict(at="hello", do="wave")]), dict(acting=[dict(at=-1, do="wave")]),
                    dict(acting=[dict(at=1, do="fly")]), dict(acting=[dict(at=1, who="C", do="wave")]),
                    dict(speaker=None, acting=[dict(at=1, do="wave")]), dict(cast=[dict(name="A", look="ba", colors=dict(top="red"))])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                motion.normalize({**ok, **bad})
        with self.assertRaisesRegex(ValueError, "unknown motion fields"):
            motion.normalize(dict(style="swiss-grid", title="X", cast=PAIR))

    def test_mouth_follows_the_sound(self):
        f = self.root / "v.wav"
        tone(f, [(.5, 1)], 2)
        mouth = cast.voice_track(f, 0, 2, 30, 60)
        self.assertEqual(len(mouth), 60)
        self.assertTrue(all(m[0] > .8 for m in mouth[17:28]))
        self.assertTrue(all(m[0] == 0 for m in mouth[:13] + mouth[38:]))
        tone(f, [], 1)
        self.assertEqual({m[0] for m in cast.voice_track(f, 0, 1, 30, 30)}, {0.0})
        self.assertTrue(any(m[0] > .5 for m in cast.flap([dict(start=0, end=1)], 0, 30, 30)))

    def test_word_cues_skip_pauses_and_report_missing_words(self):
        f = self.root / "v.wav"
        tone(f, [(0, 1), (2, 3)], 3)
        mouth = cast.voice_track(f, 0, 3, 30, 90)
        words = cast.word_times([dict(text="M\u1ed9t hai, ba b\u1ed1n", start=0, end=3)], 0, 3, mouth, 30)
        self.assertEqual([w for w, _ in words], ["m\u1ed9t", "hai", "ba", "b\u1ed1n"])
        self.assertAlmostEqual(cast.resolve("@ba", words, 3), 2, delta=.08)  # the comma sits in the pause
        self.assertLess(cast.resolve("@HAI", words, 3), 1)
        aligned = cast.word_times([dict(text="go go", start=5, end=6, words=[["go", 5.1, 5.3], ["go", 5.6, 5.9]])], 5, 1, [], 30)
        self.assertAlmostEqual(cast.resolve("@go#2", aligned, 1), .6)
        for missing in ("@n\u0103m", "@ba#2"):
            with self.assertRaisesRegex(ValueError, "not spoken"):
                cast.resolve(missing, words, 3)

    def create(self, rows, **top):
        f = self.root / "s.yaml"
        f.write_text(yaml.safe_dump(dict(style="story-cast", scenes=rows, **top), allow_unicode=True), encoding="utf-8")
        explain.create(argparse.Namespace(project=self.root / "p", config=f, timing=None, audio=None, audio_dir=None,
                                          beats=None, lyrics=None, style=None, format=None))
        p = mv.Project(self.root / "p")
        p.validate()
        return p

    def test_shared_cast_brings_voices_and_no_invented_title(self):
        members = [dict(PAIR[0], voice="Linh"), dict(PAIR[1], voice="Duc")]
        p = self.create([dict(speaker="A", tts="Hello there", seconds=1), dict(speaker="B", tts="Hi", seconds=1)], cast=members)
        self.assertEqual([s.get("voice") for s in p.shots], ["Linh", "Duc"])
        self.assertEqual(p.motion_opts("M001")["title"], "")
        self.assertIs(p.shots[0]["fade_in"], False)

    def test_render_resolves_cues_and_passes_the_mouth(self):
        p = self.create([dict(speaker="A", tts="Hello there friend", seconds=2, acting=[dict(at="@friend", do="wave")])], cast=PAIR)

        class Clock:
            def at(self, t, fps):
                return dict(BEAT=0, BASS=0, BEATS=0)

        with patch.object(motion, "run", side_effect=lambda jobs: Path(jobs[0]["out"]).write_bytes(b"x")) as run:
            motion.render(p, p.motion_opts("M001"), p.build, 320, 180, 10, 2, 0, Clock(), False)
        job = run.call_args[0][0][0]
        self.assertEqual(len(job["voice"]), job["frames"])
        self.assertGreater(job["scene"]["acting"][0]["at"], 1)
        with self.assertRaisesRegex(ValueError, "scene ends"):
            motion.render(p, {**p.motion_opts("M001"), "acting": [dict(at=5, do="wave")]}, p.build, 320, 180, 10, 2, 0, Clock(), False)

    def test_new_voice_stem_or_word_times_redraw_the_shot(self):
        p = self.create([dict(speaker="A", text="Hello there friend", seconds=2)], cast=PAIR)
        key = lambda: mv.Renderer(p, "proxy", "libx264", 1, False).shot_spec_hash(0)
        first = key()
        self.assertEqual(key(), first)
        stem = p.root / "audio" / "stems" / "vocals.wav"
        stem.parent.mkdir(parents=True)
        tone(stem, [], 2)
        second = key()
        self.assertNotEqual(second, first)
        lyrics = p.root / p.sb["lyrics_file"]
        os.utime(lyrics, (1, 1))
        self.assertNotEqual(key(), second)

    @unittest.skipUnless(os.environ.get("MV_TEST_MOTION") == "1", "optional browser integration")
    def test_browser_draws_a_talking_mouth(self):
        import cv2
        jobs = []
        for i, mouth in enumerate(([0, 0], [1, 0])):
            cfg = motion.normalize(dict(style="story-cast", cast=[PAIR[0]], speaker="A"))
            jobs.append(dict(scene=cfg, start=0, lines=[], features=[[0, 0, 0]], voice=[mouth], width=270, height=480, fps=24,
                             frames=1, offset=1, span=4, out=str(self.root / f"{i}.mp4")))
        motion.run(jobs)
        a, b = (cv2.VideoCapture(j["out"]).read()[1].astype(int) for j in jobs)
        self.assertGreater(a.std(), 20)
        self.assertGreater(abs(a - b).max(), 60)


if __name__ == "__main__":
    unittest.main()
