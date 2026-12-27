"""Motion source, cache, offline rendering and explainer adapters. Synthetic inputs only."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

SKILL = Path(__file__).resolve().parents[1] / "skills" / "mv-maker"
sys.path.insert(0, str(SKILL / "scripts"))
import explain  # noqa: E402
import motion  # noqa: E402
import mv  # noqa: E402
import nle  # noqa: E402


class MotionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "edit"

    def write(self, name, data):
        f = self.root / name
        f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return f

    def create(self, config, **options):
        args = dict(project=self.project, config=config, timing=None, audio=None, audio_dir=None,
                    beats=None, lyrics=None, style=None, format=None)
        explain.create(argparse.Namespace(**{**args, **options}))
        p = mv.Project(self.project)
        p.validate()
        return p

    def test_example_and_preservation(self):
        f = SKILL / "examples/explain/network.yaml"
        p = self.create(f)
        self.assertEqual(set(motion.STYLES), {s["motion"]["style"] for s in p.sources.values()})
        self.assertEqual(p.shots[-1]["end"], 33)
        self.assertEqual(motion.recommend(self.project), ["system-flow", "neural-3d"])
        with self.assertRaisesRegex(ValueError, "empty"):
            self.create(f)
        self.assertEqual((self.project / "storyboard.yaml").read_text(encoding="utf-8").count("motion:"), 11)
        mv.apply_cut(p, "1-2", snap=False)
        self.assertEqual(p.shots[0]["layers"][0]["_motion_window"], [0, 3])
        p.validate()

    def test_invalid_style_and_data(self):
        for opts in ({"style": "custom.js"}, {"style": "system-flow"}, {"style": "paper-story", "url": "file:"},
                     {"style": "swiss-grid", "react": "tempo"}, {"style": "swiss-grid", "palette": ["#FFF"]},
                     {"style": "metric-poster", "items": ["A"], "values": [-1]}):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                motion.normalize(dict(title="Scene", **opts))
        self.assertEqual(motion.normalize({"title": "Hello", "style": "swiss-kinetic"})["style"], "swiss-grid")
        with self.assertRaises(ValueError):
            self.create(self.write("bad.json", {"scenes": [{"seconds": 0, "title": "Bad"}]}))
        self.assertFalse(self.project.exists())

    def test_diorama_cues(self):
        base = dict(title="Tower", style="story-diorama", items=["A", "B"])
        self.assertEqual(motion.normalize({**base, "cues": [.5, 1.2]})["cues"], [.5, 1.2])
        for bad in ([1], [2, 1], [1, 1], [-1, 1], "1,2", [True, 2]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "cues"):
                motion.normalize({**base, "cues": bad})
        with self.assertRaisesRegex(ValueError, "cues"):
            motion.normalize(dict(title="Flow", style="system-flow", items=["A"], cues=[1]))
        with self.assertRaisesRegex(ValueError, "scene ends"):
            motion.render(None, {**base, "cues": [.5, 3]}, self.root, 320, 180, 10, 2, 0, None, False)
        # Forcing another style over the project drops the cues instead of failing.
        p = self.create(self.write("t.json", dict(scenes=[dict(seconds=2, **{**base, "cues": [.5, 1]})])), style="swiss-grid")
        self.assertNotIn("cues", p.motion_opts("M001"))

    def test_story_sentence_ranges_and_untimed_heading(self):
        self.write("timing.json", dict(duration=6, sentences=[
            dict(text="Hello there", start=0, end=1, words=[dict(w="Hello", t=0), dict(w="there", t=.45)]),
            dict(text="Watch", start=1.25, end=2), dict(text="Now", start=3, end=5.8)]))
        f = self.write("story.json", {"shots": [{"kind": "skyline", "s": [0, 1]},
                                               {"kind": "title", "text": "Later"}, {"kind": "table", "s": [2]}]})
        p = self.create(f)
        self.assertEqual([(s["start"], s["end"]) for s in p.shots], [(0, 3), (3, 6)])
        self.assertEqual(p.motion_opts("M002")["kicker"], "Later")
        self.assertEqual(p.shots[0]["intent"], "Hello there Watch")
        self.assertEqual(p.lyric_lines()[0]["words"][1], ["there", .45, 1])

    def test_episode_and_audio_dir(self):
        f = self.write("script.json", dict(scenes=[dict(id="a", display="One", tts="First"),
                                                    dict(id="b", display="Two", tts="Second")]))
        timing = self.write("tracks.json", dict(scenes=[dict(id="b", seconds=.5, audio="b.wav"),
                                                        dict(id="a", seconds=.25, audio="a.wav")]))
        folder = self.root / "voice"
        folder.mkdir()
        for name in ("a", "b"):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=330:d=0.2",
                            str(folder / (name + ".wav"))], check=True)
        p = self.create(f, timing=timing, audio_dir=folder)
        self.assertEqual(p.shots[0]["end"], .25)
        self.assertEqual(p.lyric_lines()[0]["text"], "First")
        with wave.open(str(p.root / p.sb["audio"]), "rb") as audio:
            self.assertEqual(audio.getnframes(), 36000)
        with self.assertRaises(ValueError):
            explain.convert(f, timing=self.write("wrong.json", dict(scenes=[dict(id="a", seconds=1)])))

    def test_reject_outside_audio(self):
        f = self.write("script.json", dict(scenes=[dict(id="a", title="One", seconds=1, audio="../outside.wav")]))
        folder = self.root / "voice"
        folder.mkdir()
        (self.root / "outside.wav").touch()
        with self.assertRaisesRegex(ValueError, "relative WAV"):
            self.create(f, audio_dir=folder)
        self.assertFalse(self.project.exists())

    def test_reel_beats_and_words(self):
        self.write("beats.json", dict(bpm=144, beats=[0, .42, .84], downbeats=[0],
                                     sections=[dict(name="A", beat=0), dict(name="B", beat=2)]))
        self.write("lyrics.json", dict(lines=[dict(text="Go", t0=.84, t1=1, words=[dict(w="Go", t0=.84, t1=1)])]))
        p = self.create(self.write("film.json", dict(title="Film", formats=["9x16"], duration=2)))
        self.assertEqual(p.sb["format"], "9:16")
        self.assertEqual(p.beats, [0, .42, .84])
        self.assertEqual(p.shots[1]["start"], .84)
        self.assertTrue(p.motion_opts("M002")["lyrics"])
        self.assertEqual(p.lyric_lines()[0]["words"], [["Go", .84, 1]])
        self.assertEqual(motion.recommend(p.root)[0], "kinetic-stomp")

    def test_listing_schematic(self):
        p = self.create(self.write("listing.json", dict(place=dict(pinLabel="Home", pois=[dict(chip="Station")]),
                                                      sections=[dict(kind="area", lines=[dict(text="Take a walk")])])))
        self.assertEqual(p.motion_opts("M001")["items"], ["Station"])
        self.assertEqual(p.motion_opts("M001")["style"], "city-route")

    def test_motion_clock_cache_and_nle(self):
        p = self.create(self.write("script.json", dict(scenes=[dict(title="Go", seconds=1, lyrics=True, text="Go")])))
        p.song0 = .25
        calls = []

        class Clock:
            def at(self, t, fps):
                calls.append(t)
                return dict(BEAT=.9, BASS=.3, BEATS=1.8)

        def fake(jobs):
            self.assertEqual(jobs[0]["features"][0], [.9, .3, 1.8])
            Path(jobs[0]["out"]).write_bytes(b"test")

        with patch.object(motion, "run", side_effect=fake) as run:
            for title in ("Go", "Go", "Stop"):
                motion.render(p, {**p.motion_opts("M001"), "title": title}, p.build, 320, 180, 10, .2, .3, Clock(), False)
            self.assertEqual(run.call_count, 2)
        self.assertEqual(calls[:2], [.55, .65])
        # Even a stale clip with the same source ID cannot displace the generated scene.
        (p.root / "sources" / "M001.mp4").touch()
        tl = nle.build(p, 30, 1920, 1080, mv.tsec, mv.parse_transition, mv.IMAGE_EXT, "test")
        self.assertFalse(tl.clips)

    @unittest.skipUnless(os.environ.get("MV_TEST_MOTION") == "1", "optional browser integration")
    def test_browser_gallery_and_mixed_timeline(self):
        import cv2
        gallery = self.root / "gallery.html"
        motion.styles(argparse.Namespace(action="gallery", target=None, out=gallery, force=False))
        self.assertEqual(gallery.read_text(encoding="utf-8").count("data:image/jpeg;base64,"), 2 * len(motion.STYLES))
        p = self.create(self.write("scene.json", dict(scenes=[
            dict(title="Words", text="Hello", lyrics=True, seconds=.75, style="kinetic-stomp"),
            dict(title="Network", seconds=.75, style="neural-3d")])))
        p.sources["bars"] = {"gen": "solid:#183651"}
        p.shots.append(dict(id="S3", start=1.5, end=2., layers=[dict(src="bars")]))
        p.sb["fade_out"] = 0
        p.validate()
        renderer = mv.Renderer(p, "proxy", "libx264", 1, False)
        out = renderer.run_all()
        cap = cv2.VideoCapture(str(out))
        try:
            self.assertAlmostEqual(cap.get(cv2.CAP_PROP_FRAME_COUNT), 48, delta=1)
            for i in (7, 25):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ok, img = cap.read()
                self.assertTrue(ok and img.std() > 10)
        finally:
            cap.release()
        with patch.object(motion, "run", side_effect=AssertionError("cache missed")):
            renderer.render_shot(0)
        with self.assertRaisesRegex(RuntimeError, "safe area"):
            motion.render(p, dict(style="swiss-grid", title="X"*500), p.build, 320, 180, 10, .1, 0,
                          renderer.music(), False)


if __name__ == "__main__":
    unittest.main()
