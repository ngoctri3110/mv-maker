import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/mv-maker/scripts"))
import mv
import trend


class EditStyles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.clip = self.root / "main.mp4"
        self.clip.touch()
        self.lines = [{"start": 0, "end": 1.9, "text": "Introduction"},
                      {"start": 2, "end": 3.9, "text": "Why 42?"},
                      {"start": 4, "end": 6, "text": "Result"}]
        (self.root / "analysis.json").write_text(json.dumps({
            "lyrics_auto": self.lines, "beats": [n / 2 for n in range(12)], "tempo_bpm": 120
        }), encoding="utf-8")

    def auto(self, *args):
        with patch.object(mv, "_duration", return_value=6), patch.object(
                sys, "argv", ["mv", "auto", str(self.root), "--audio", str(self.clip), "--force", *args]):
            mv.main()
        return mv.Project(self.root)

    def test_speech_presets(self):
        p = self.auto("--template", "dossier", "--clip", str(self.clip))
        self.assertEqual(p.song0, 2)
        self.assertEqual(p.shots[0]["layers"][0]["in"], 2)
        self.assertEqual(p.shots[-1]["end"], 4)
        p = self.auto("--template", "triangle", "--clip", str(self.clip))
        self.assertEqual(p.sb["lyric_style"], "triangle")
        self.assertEqual(p.shots[1]["transition"], "slideright:0.2")
        p = self.auto("--template", "heatmap")
        self.assertTrue(all(p.gen_spec(sh["layers"][0]["src"]) for sh in p.shots))
        p = self.auto("--template", "blockbuster")
        self.assertEqual(p.shots[1]["look_for"], "Why 42?")
        self.assertIn(p.shots[1]["role"], mv.EC.ROLES)

    def test_beat_holds_and_grid(self):
        p = self.auto("--template", "fight-edits")
        self.assertEqual([s["start"] for s in p.shots], list(range(6)))
        self.assertEqual(p.shots[3]["layers"][0]["freeze"], [0.5, 0.45])
        p = self.auto("--template", "mosaic")
        self.assertIn("mosaic", p.shots[0]["fx"])
        self.assertEqual(len(list(mv.ES.mosaic(320, 180, 0.6))), 28)

    def test_learn_and_reuse(self):
        report = dict(format="1:1", tempo=90, cut_on_beat=0.8, shot_beats=2,
                      shot_sec={"median": 1.33}, source="private.mp4",
                      look={"grade": "kodak"}, transitions={"whip": 0.7},
                      text={"on_screen": 0.8, "bands": {"middle": 0.9}})
        output = self.root / "styles" / "example.yaml"
        with patch.object(trend, "analyze", return_value=report):
            mv.ES.learn([self.clip], output)
            with self.assertRaises(ValueError):
                mv.ES.learn([self.clip], output)
        contents = output.read_text(encoding="utf-8")
        self.assertNotIn("private.mp4", contents)
        self.assertEqual(yaml.safe_load(contents)["sections"]["*"]["shot_len"], 1.33)
        p = self.auto("--plan", str(output))
        self.assertEqual(p.sb["format"], "1:1")
        self.assertEqual(p.sb["lyric_area"], [0.09, 0.43, 0.91, 0.57])
        self.assertEqual(len(p.shots), 6)
        self.assertEqual(p.shots[0]["transition"], "whip:0.2")
        self.assertIn("grade:kodak", p.shots[0]["fx"])

    def test_equal_brightness_card_cuts(self):
        import numpy as np
        rgb = np.zeros((60, 8, 8, 3), dtype=np.uint8)
        rgb[:20, :, :, 0] = 255
        rgb[20:40, :, :, 2] = 255
        rgb[40:, :, :, :2] = 255
        self.assertEqual(trend.detect_cuts(rgb, 20)[0], [20, 40])
