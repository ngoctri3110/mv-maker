import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace

import yaml

SKILL = Path(__file__).resolve().parents[1]/"skills/mv-maker"
sys.path.insert(0, str(SKILL/"scripts"))
import dossier
import dossier_delivery as delivery
import distribution
import editorial
import kinetic_close


class SeriesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.brief = yaml.safe_load((SKILL/"examples/dossier/editorial.yaml").read_text(encoding="utf8"))
        self.plan = yaml.safe_load((SKILL/"examples/dossier/dossier.yaml").read_text(encoding="utf8"))

    def test_kinetic(self):
        editorial.prepare(self.plan, self.brief)
        last = self.plan["cuts"][-1]
        self.assertTrue(last["silent"])
        self.assertEqual([q["at"] for q in last["cues"]], [0, 2.88, 5.76])
        self.assertEqual(last["cues"][1]["pivot_parts"], ("Yet", "5", "minutes still count."))
        self.assertEqual(last["cues"][2]["pivot_parts"][1], "15")
        self.assertEqual(len(kinetic_close.cues(dict(self.brief, kinetic={}))), 3)

    def test_invalid(self):
        for config in [False, {"at": [3, 2]}, {"at": [1, 11]}, {"at": [1, float("nan")]},
                       {"pivot": [5, 15]}, {"pivot": ["5", "1"]}, {"pivot": ["5","5"]},
                       {"label": "a\nb"}, {"timing": "bad"}]:
            with self.subTest(config=config), self.assertRaises(ValueError):
                kinetic_close.cues(dict(self.brief, kinetic=config))

    def test_illustrations(self):
        cue = dict(view="distribution", text=["Question", "Answer"], beats=[6.3])
        captions = dossier.subtitles([({}, cue, 50, 275)])
        self.assertEqual(len(captions), 2)
        self.assertNotIn("Answer", captions[0])
        self.assertIn("Answer", captions[1])
        cut = dict(silent=True, speaker="Editor")
        distribution.validate(cut, dict(bins=[4, 3, 2, 1]))
        for counts in [[], [4,4], [9,1], [1,False,3], [3,-1], [5,4,4]]:
            with self.assertRaises(ValueError):
                distribution.validate(cut, dict(bins=counts))
        for key in [dict(beat="evidence"), dict(silent=False), dict(speaker="")]:
            with self.assertRaises(ValueError):
                distribution.validate({**cut, **key}, dict(bins=[4,3]))

    def test_safe_bundle(self):
        plan = dict(slug="story", frames=25)
        args = SimpleNamespace(mode="final", sheet=False, check=False, bundle="v01", force=True)
        (self.root/"sub").mkdir()
        path, _, _ = delivery.options(self.root/"sub"/"..", plan, args, 25)  # not normalised, like RUNNER~1
        path.mkdir(parents=True)
        for opts in [dict(), dict(bundle="../new"), dict(bundle="v02", mode="proxy"),
                     dict(bundle="v02", cover_at=1), dict(bundle="v02", post=__file__)]:
            with self.assertRaises(ValueError):
                delivery.options(self.root, plan, SimpleNamespace(**{**vars(args), **opts}), 25)

    def test_repeated_speech(self):
        editorial.prepare(self.plan, self.brief)
        for cut in self.plan["cuts"]:
            cut["frames"] = round(cut["duration"]*25)
        self.plan["cuts"][1]["in"] = 1.9
        self.assertTrue(any("repeated" in w for w in editorial.audit(self.plan)))
        self.plan["cuts"][0]["tail"] = .2
        self.assertFalse(any("repeated" in w for w in editorial.audit(self.plan)))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_render_series(self):
        folder = self.root/"project"
        subprocess.run([sys.executable, str(SKILL/"examples/dossier/demo.py"), str(folder)], check=True)
        plan = self.plan
        plan["cuts"].insert(-1, dict(speaker="Editor", silent=True, beat="plot_twist", duration=5,
            cues=[dict(at=0, view="distribution", bins=[4,3,2,1], text=["Example", "Read the middle"])]))
        (folder/"dossier.yaml").write_text(yaml.safe_dump(plan), encoding="utf8")
        args = SimpleNamespace(project=folder, mode="final", plan=None, force=False, check=False,
                               sheet=False, listen=True, bundle="v1", post="post.txt", cover_at=.4)
        dossier.command(args)
        root = folder/"out/releases/practice-v1"
        info = json.loads((root/"release.json").read_text(encoding="utf8"))
        self.assertAlmostEqual(info["duration"], 26.36)
        self.assertFalse(info["published"])
        self.assertTrue((root/"cover.jpg").stat().st_size)
        self.assertEqual((root/"post.txt").read_bytes(), (folder/"post.txt").read_bytes())
        with wave.open(str(root/"practice-v1.joins.wav")) as src:
            self.assertGreater(src.getnframes(), src.getframerate()*10)
        self.assertEqual(len((root/"practice-v1.joins.tsv").read_text().splitlines()), 8)
        srt = (root/"practice-v1.srt").read_text(encoding="utf-8-sig")
        for text in ("00:00:15,480", "00:00:17,880", "00:00:20,760", "00:00:26,360"):
            self.assertIn(text, srt)
        self.assertIn("What will you do with 15", srt)
        with self.assertRaises(SystemExit):
            dossier.command(args)

