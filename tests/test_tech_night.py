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
import tech_night  # noqa: E402

NODES = [dict(icon="phone", label="App"), dict(icon="server", label="Server")]
ITEMS = ["One", "Two", "Three"]
SCENES = [
    dict(kind="title", title="Where does a request go?", items=ITEMS),
    dict(kind="flow", title="Four parts", nodes=[dict(icon=i, label=i.title(), tag="Ready") for i in ("phone", "cache", "database", "cloud")],
         events=[dict(at=.2, send=[0, 1]), dict(at=.5, node=1, tag="Found", tone="mint"), dict(at=.6, note="A short note")]),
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
        self.assertEqual(set(re.findall(r"^    (\w+):c=>", icons, re.M)), set(tech_night.ICONS))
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
                         ["refs/host/02-point.png", "refs/host/02-point.png", None])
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

    def test_example_script(self):
        sb, lines, _, _ = explain.convert(SKILL / "examples/explain/tech-night.yaml", speech=True)
        self.assertEqual({s["motion"]["style"] for s in sb["sources"].values()}, {"tech-night"})
        self.assertTrue(lines)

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
