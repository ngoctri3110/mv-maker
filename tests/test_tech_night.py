"""tech-night: scene data, spoken cues, pictures and captions. Synthetic inputs only."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "mv-maker"
sys.path.insert(0, str(SKILL / "scripts"))
import explain  # noqa: E402
import motion  # noqa: E402
import mv  # noqa: E402
import narration  # noqa: E402
import soundtrack  # noqa: E402
import tech_night  # noqa: E402

NODES = [dict(icon="phone", label="App"), dict(icon="server", label="Server")]
ITEMS = ["One", "Two", "Three"]
SCENES = [
    dict(kind="title", title="Where does a request go?", items=ITEMS),
    dict(kind="flow", title="Four parts", nodes=[dict(icon=i, label=i.title(), tag="Ready") for i in ("phone", "cache", "database", "cloud")],
         events=[dict(at=.2, send=[0, 1]), dict(at=.5, node=1, tag="Found", tone="mint"), dict(at=.6, note="A short note")]),
    dict(kind="board", title="A system", nodes=[
        dict(id="a", at=[0, 1], icon="crowd", label="People"), dict(id="g", at=[1, 1], icon="balancer", label="Gate", hidden=True),
        dict(id="b", at=[2, 0], icon="server", label="Server 1"), dict(id="c", at=[2, 2], icon="server", label="Server 2"),
        dict(id="d", at=[3, 1], icon="database", label="Store", state="ok", tag="Ready")],
         links=[["a", "g"], ["g", "b"], ["g", "c"], ["b", "d"], ["c", "d"]], code=dict(title="server", lines=["on request:", "  find it", "  # reply"]),
         meters=[dict(label="Load", value=.2, text="20%")],
         events=[dict(at=.1, traffic=["a", "g", "b", "d"]), dict(at=.4, show=["g"]), dict(at=1, node="c", state="broken", tag="Down", tone="red"),
                 dict(at=1.1, line=2), dict(at=1.2, meter=0, value=.9, text="90%"), dict(at=1.3, note="A short note")]),
    dict(kind="compare", title="Old and new", sign="?", nodes=[dict(NODES[0], tag="Old"), dict(NODES[1], tag="New")]),
    dict(kind="steps", title="Do this", items=ITEMS), dict(kind="loop", title="Again and again", items=ITEMS),
    dict(kind="timeline", title="In time", items=ITEMS), dict(kind="chat", title="Ask", items=ITEMS),
    dict(kind="list", title="Check", items=ITEMS), dict(kind="bars", title="Example data", items=ITEMS, values=[3, 0, 9]),
    dict(kind="number", title="Remember", items=["90%", "of the answers"]),
]


def cfg(**kw):
    return motion.normalize({"style": "tech-night", "title": "Scene", **kw})


class TechNightTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def create(self, data):
        f = self.root / "script.json"
        f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        explain.create(argparse.Namespace(project=self.root / "edit", config=f, timing=None, audio=None, audio_dir=None,
                                          beats=None, lyrics=None, style=None, format=None))
        p = mv.Project(self.root / "edit")
        p.validate()
        return p

    def pose(self, *names):
        (self.root / "cat").mkdir(exist_ok=True)
        for name in names:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=orange:s=60x120", "-frames:v", "1",
                            str(self.root / "cat" / name)], check=True)

    def test_names_match_the_renderer(self):
        js = (SKILL / "motion/tech-night.js").read_text(encoding="utf-8")
        table = js.split("const KINDS={")[1]
        self.assertEqual(set(re.findall(r"^    (\w+):t=>", table, re.M)), set(tech_night.KINDS))
        icons = js.split("const ICONS={")[1].split("\n  };")[0]
        self.assertEqual(set(re.findall(r"^    (\w+):c=>", icons, re.M)) | set(re.findall(r"^  ICONS\.(\w+)=", js, re.M)), set(tech_night.ICONS))
        guide = (SKILL / "reference/tech-night.md").read_text(encoding="utf-8")
        for name in (*tech_night.KINDS, *tech_night.ICONS, *tech_night.TONES):
            self.assertRegex(guide, rf"\b{name}\b")

    def test_every_kind_is_valid_and_bad_data_is_named(self):
        self.assertEqual({s["kind"] for s in SCENES}, set(tech_night.KINDS))
        for scene in SCENES:
            cfg(**scene)
        flow = dict(kind="flow", nodes=NODES)
        for bad in (dict(kind="pie"), dict(kind="flow", nodes=NODES[:1]), dict(kind="steps", items=["A"]),
                    dict(flow, items=["A"]), dict(kind="list", items=["A"], nodes=NODES),
                    dict(kind="bars", items=["A", "B"]), dict(kind="bars", items=["A", "B"], values=[0, 0]),
                    dict(flow, nodes=[dict(icon="ufo", label="A"), NODES[1]]),
                    dict(flow, nodes=[dict(image="../a.png", label="A"), NODES[1]]),
                    dict(flow, events=[dict(send=[0, 2])]), dict(flow, events=[dict(at=1)]),
                    dict(flow, events=[dict(node=1)]), dict(flow, sign="?"), dict(host="/etc/x.png")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cfg(**bad)
        board = next(s for s in SCENES if s["kind"] == "board")
        for bad in (dict(links=[["a", "x"]]), dict(events=[dict(send=["a"])]), dict(events=[dict(node="a")]),
                    dict(events=[dict(line=9)]), dict(events=[dict(meter=1, value=.5)]), dict(events=[dict(meter=0, value=2)]),
                    dict(nodes=board["nodes"] + [dict(board["nodes"][0], id="z")]), dict(mood="angry"), dict(items=["A"])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cfg(**{**board, **bad})
        with self.assertRaisesRegex(ValueError, "nodes"):
            motion.normalize(dict(style="swiss-grid", title="No", nodes=NODES))

    def test_event_times(self):
        scene = cfg(kind="flow", nodes=NODES, events=[dict(at="@server", node=1, tag="B"), dict(at="@app", send=[0, 1])])
        self.assertTrue(tech_night.uses_words(scene))
        words = [("the", 0), ("app", .3), ("asks", .6), ("server", 1.4)]
        self.assertEqual([e["at"] for e in tech_night.timed(scene, words, 2)["events"]], [.3, 1.4])
        with self.assertRaises(ValueError):
            tech_night.timed(scene, words[:2], 2)
        even = tech_night.timed(cfg(kind="steps", items=ITEMS), [], 6)["cues"]
        self.assertEqual(even, sorted(set(even)))
        self.assertLess(even[-1], 6)
        with self.assertRaisesRegex(ValueError, "scene ends"):
            tech_night.timed(cfg(kind="flow", nodes=NODES, events=[dict(at=3, note="Late")]), [], 2)

    def test_host_and_images_are_copied_into_the_project(self):
        self.pose("01-think.png", "02-point.png")
        scene = dict(seconds=1, title="A", kind="flow", nodes=[dict(image="cat/01-think.png", label="A"), NODES[1]])
        p = self.create(dict(style="tech-night", host="cat", scenes=[
            dict(scene, pose="point"), dict(scene), dict(scene, pose="none")]))
        self.assertEqual([p.motion_opts(f"M00{i}").get("host") for i in (1, 2, 3)],
                         ["refs/host/02-point.png", None, None])
        pics = tech_night.pictures(p.motion_opts("M001"), p.root)
        self.assertEqual(set(pics), {"host", "node0"})
        self.assertTrue(pics["host"].startswith("data:image/png;base64,"))
        (p.root / "refs/host/02-point.png").unlink()
        with self.assertRaisesRegex(ValueError, "not found"):
            tech_night.pictures(p.motion_opts("M001"), p.root)

    def test_unknown_pose_lists_the_choices(self):
        self.pose("01-think.png")
        with self.assertRaisesRegex(ValueError, "01-think"):
            self.create(dict(style="tech-night", host="cat", scenes=[dict(seconds=1, title="A", pose="jump")]))
        self.assertFalse((self.root / "edit").exists())

    def test_captions_are_short_and_keep_the_words(self):
        text = "Lần đầu, trình duyệt hỏi bộ nhớ đệm trên máy bạn. Ở đó chưa có gì, nên nó phải hỏi tận máy chủ ở xa."
        for limit in (54, 30):
            lines = narration.caption_lines(dict(text=text, start=2, end=9), limit)
            self.assertEqual(" ".join(ln["text"] for ln in lines), text)
            self.assertLessEqual(max(len(ln["text"]) for ln in lines), limit)
            self.assertEqual((lines[0]["start"], lines[-1]["end"]), (2, 9))
            for a, b in zip(lines, lines[1:]):
                self.assertEqual(a["end"], b["start"])
                self.assertLess(a["start"], a["end"])
        scene = dict(seconds=7, title="A", tts=text)
        p = self.create(dict(style="tech-night", captions=True, scenes=[scene]))
        self.assertGreater(len(p.lyric_lines()), 1)
        self.assertEqual(p.sb["lyric_style"], "subtitle")

    def test_example_scripts(self):
        for name in ("tech-night", "tech-board"):
            sb, lines, _, _ = explain.convert(SKILL / f"examples/explain/{name}.yaml", speech=True)
            self.assertEqual({s["motion"]["style"] for s in sb["sources"].values()}, {"tech-night"})
            self.assertTrue(lines)
        self.assertEqual(sb["soundtrack"], dict(music=True, sfx=True))

    def test_board_carries_on(self):
        first = dict(seconds=2, kind="board", title="One", links=[["a", "b"]], code=dict(lines=["x", "y"]),
                     nodes=[dict(id="a", at=[0, 0], icon="user", label="A"), dict(id="b", at=[1, 0], icon="server", label="B"),
                            dict(id="c", at=[2, 0], icon="cloud", label="C", hidden=True)],
                     events=[dict(at=.2, traffic=["a", "b"]), dict(at=.4, node="b", state="broken", tag="Down"),
                             dict(at=.6, show=["c"]), dict(at=.8, line=2)])
        then = {"seconds": 2, "title": "Two", "continue": True, "nodes": [dict(id="a", label="Many")],
                "unlink": [["a", "b"]], "links": [["a", "c"]], "events": [dict(at=.5, traffic=["a", "b"], stop=True)]}
        p = self.create(dict(style="tech-night", scenes=[first, then]))
        two = p.motion_opts("M002")
        nodes = {n["id"]: n for n in two["nodes"]}
        self.assertEqual((nodes["a"]["label"], nodes["b"]["state"], nodes["b"]["tag"]), ("Many", "broken", "Down"))
        self.assertNotIn("hidden", nodes["c"])
        self.assertEqual(two["links"], [["a", "c"]])
        self.assertEqual([e for e in two["events"] if e["at"] == 0], [dict(at=0, traffic=["a", "b"]), dict(at=0, line=2)])
        self.assertNotIn("state", p.motion_opts("M001")["nodes"][1])
        with self.assertRaisesRegex(ValueError, "continue"):
            explain.convert(self.write("bad.json", dict(style="tech-night", scenes=[then])))
        with self.assertRaisesRegex(ValueError, "unlink"):
            explain.convert(self.write("bad.json", dict(style="tech-night", scenes=[first, dict(then, unlink=[["b", "c"]])])))

    def write(self, name, data):
        f = self.root / name
        f.write_text(json.dumps(data), encoding="utf-8")
        return f

    def test_music_plan_follows_the_story(self):
        rows = [(0, 4, dict(kind="title", title="Why?")), (4, 8, dict(kind="flow", title="How")),
                (8, 12, dict(kind="flow", title="Worse", mood="sad", reveal=1.0)), (12, 16, dict(kind="steps", title="Fix"))]
        beats, reveals = soundtrack.plan_music(rows)
        self.assertEqual(beats, [(0, "tension"), (4, "curious"), (8, "sad"), (12, "uplift")])
        self.assertEqual(reveals, [9.0])
        board = tech_night.timed(cfg(**next(s for s in SCENES if s["kind"] == "board")), [], 4)
        fx = soundtrack.plan_effects([(10, 14, board)])
        self.assertIn((11, "error", 1.0), fx)
        self.assertIn((11.1, "key", .8), fx)
        self.assertEqual(fx, sorted(fx))

    def test_soundtrack_is_mixed_under_the_voice(self):
        import numpy as np
        p = self.create(dict(style="tech-night", music=True, sfx=True, scenes=[
            dict(seconds=2, title="Why?", tts="one two"), dict(seconds=2, title="So", kind="steps", items=["A", "B"], tts="three")]))
        with self.assertRaisesRegex(ValueError, "narration"):
            soundtrack.build(p)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=4:r=48000", "-af", "volume='if(lt(t,2),1,0)':eval=frame",
                        str(p.root / "audio" / "voice.wav")], check=True)
        f = p.root / "storyboard.yaml"
        f.write_text(f.read_text(encoding="utf-8") + "\naudio: audio/voice.wav\n", encoding="utf-8")
        p = mv.Project(p.root)
        out = soundtrack.build(p)
        self.assertEqual(out, soundtrack.build(p))
        mix, voice = soundtrack.read_audio(out, 2), soundtrack.read_audio(p.root / "audio/voice.wav", 1)
        self.assertEqual(len(mix), len(voice))
        self.assertLess(np.abs(mix).max(), .99)
        added = (mix - voice)[:, 0]
        level = lambda x: float(np.sqrt(np.mean(np.square(x))))  # noqa: E731
        self.assertGreater(level(added[2 * 48000:]), 1e-4)
        self.assertLess(level(added[24000:90000]), level(voice[24000:90000]) / 3)
        for bad in (dict(music=3), dict(volume=40), dict(loops=1)):
            with self.assertRaises(ValueError):
                soundtrack.validate(bad)
        for name in ("whoosh", "zip", "blip", "pop", "tick", "key", "ding", "check", "rise", "error", "hit"):
            sound = soundtrack.Synth(1).note(name)
            self.assertTrue(np.isfinite(sound).all() and .05 < np.abs(sound).max() < 1, name)

    @unittest.skipUnless(os.environ.get("MV_TEST_MOTION") == "1", "set MV_TEST_MOTION=1 for the browser test")
    def test_browser_draws_every_kind(self):
        self.pose("host.png")
        out = Path(os.environ.get("MV_TEST_KEEP") or self.root)
        jobs = []
        for w, h in ((960, 540), (540, 960)):
            for scene in SCENES:
                host = "cat/host.png" if len(jobs) % 2 else None
                c = tech_night.timed(cfg(detail="A line of detail", **scene, **({"host": host} if host else {})), [], 4)
                jobs.append(dict(scene=c, start=0, lines=[], fps=24, width=w, height=h, frames=1, poster=True,
                                 features=[[0, 0, 0]], images=tech_night.pictures(c, self.root),
                                 out=str((out / f"{w}-{c['kind']}.jpg").resolve())))
        motion.run(jobs)
        for job in jobs:
            self.assertGreater(Path(job["out"]).stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main()
