"""Offline catalog coverage and optional browser integration. Never execute user HTML."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"))
import explain  # noqa: E402
import explainer_catalog as catalog  # noqa: E402
import explainer_ui as ui  # noqa: E402
import motion  # noqa: E402
import mv  # noqa: E402


def prediction():
    return {"tokens": ["At", "night", "stars", "can"], "outcomes": ["shine", "fade", "appear", "move"],
            "weights": [42, 28, 20, 10]}


class CatalogTests(unittest.TestCase):
    def test_catalog_sources_and_digests(self):
        raw = json.loads(catalog.INDEX.read_text(encoding="utf-8"))
        self.assertEqual(len(catalog.catalog()), 132)
        self.assertEqual(len(raw["files"]), 143)
        self.assertTrue((catalog.ROOT / "LICENSE").is_file())
        groups = Counter(s["collection"] for s in catalog.catalog().values())
        self.assertEqual([groups[k] for k in catalog.COLLECTIONS], [10, 11, 18, 14, 31, 33, 9, 6])
        for name, expected in raw["files"].items():
            data = (catalog.ROOT / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected, name)
        for key, row in catalog.catalog().items():
            base = catalog.ROOT / "styles" / row["id"]
            self.assertTrue((base / "STYLE.md").is_file())
            self.assertEqual(set(row["supports"]), {"9:16", "16:9"})
            self.assertIn(f"styles/{row['id']}/demo/index.html", raw["files"])
            self.assertEqual(motion.normalize({"style": key, "mode": "original"})["style"], key)
            self.assertEqual(motion.normalize({"style": key, "title": "Hello"})["mode"], "adapt")

    def test_namespacing_and_rank(self):
        self.assertEqual(motion.normalize(dict(style="llm-transformer-3d", title="X"))["style"], "neural-3d")
        self.assertEqual(len(motion.STYLES), 10)
        self.assertEqual(catalog.select("03"), catalog.select("ai-dev"))
        self.assertEqual(catalog.rank("ChatGPT attention tokens", "ai-dev")[0], "explainer:llm-transformer-3d")
        self.assertEqual(catalog.rank("backend database API")[0], "explainer:system-arch-iso")
        self.assertEqual(catalog.rank("black hole", "science")[0], "explainer:blackhole-glsl")
        with self.assertRaises(ValueError):
            catalog.select("../")

    def test_controls_and_rejections(self):
        key = "explainer:llm-transformer-3d"
        valid = dict(style=key, source_range=[4, 11], prediction=prediction(), replace={"LLM": "Model"},
                     camera=dict(zoom=[1, 1.4], pan=[-.4, .5]), palette=["#102233"])
        self.assertEqual(motion.normalize(valid)["mode"], "original")
        for opts in (dict(style="explainer:../../user"), dict(source_range=[0, 50]), dict(source_range=[3, 2]),
                     dict(mode="adapt"), dict(camera=dict(pan=[0, 2])), dict(payload={"name": "demo"}),
                     dict(prediction={**prediction(), "weights": [0, 5, 6, 7]}), dict(replace={"X": 5}),
                     dict(palette=["</script>"]), dict(script="evil.js")):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                motion.normalize({**valid, **opts})
        self.assertEqual(motion.normalize(dict(style="explainer:cli-terminal-launch",
                                               payload={"name": "Demo"}))["mode"], "original")

    def test_explainer_mixed_styles_and_credit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            script = dict(style="explainer:auto", scenes=[
                dict(topic="API gateway database", title="Request", seconds=3),
                dict(title="Transformer", tts="Attention", seconds=4, source_range=[4, 8]),
                dict(style="paper-story", title="End", seconds=2)])
            path = folder / "script.json"
            path.write_text(json.dumps(script), encoding="utf-8")
            sb, _, _, _ = explain.convert(path, collection="ai-dev")
            self.assertEqual([s["motion"]["style"] for s in sb["sources"].values()],
                             ["explainer:system-arch-iso", "explainer:llm-transformer-3d", "paper-story"])
            (folder / "storyboard.yaml").write_text(yaml.safe_dump(sb), encoding="utf-8")
            p = mv.Project(tmp)
            p.validate()
            self.assertIn("llm-transformer-3d", mv.write_credits(p).read_text(encoding="utf-8"))
            self.assertIn("Rob Holland", "\n".join(catalog.credits({"explainer:vox-halftone"})))

    @unittest.skipUnless(os.environ.get("MV_TEST_MOTION") == "1", "optional browser integration")
    def test_original_replacement_custom_data_and_adapt(self):
        import cv2
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            name = "explainer:kinetic-stomp-drums"
            base = ui.job(name, "16:9", folder / "original.jpg")
            base["position"] = .07
            replaced = {**base, "out": str(folder / "replace.jpg"),
                        "scene": motion.normalize(dict(style=name, replace={"STOP": "TEST", "SCROLLING.": "HERE"}))}
            video = ui.job(name, "9:16", folder / "test.mp4", frames=4, poster=False)
            video["scene"] = motion.normalize(dict(style=name, title="Hello world", detail="Test", items=["X", "Y"],
                                                    values=[4, 9], camera=dict(zoom=[1, 1.2])))
            labels = folder / "labels.json"
            chart = ui.job("explainer:llm-transformer-3d", "16:9", folder / "chart.jpg", inspect=labels)
            chart["scene"] = motion.normalize(dict(style="explainer:llm-transformer-3d",
                                                    source_range=[20, 21], prediction=prediction()))
            motion.run([base, replaced, video, chart])
            self.assertNotEqual((folder / "original.jpg").read_bytes(), (folder / "replace.jpg").read_bytes())
            self.assertIn("42.0%", json.loads(labels.read_text(encoding="utf-8")))
            cap = cv2.VideoCapture(video["out"])
            try:
                self.assertEqual(cap.get(cv2.CAP_PROP_FRAME_COUNT), 4)
                self.assertEqual(cap.read()[1].shape[:2], (960, 540))
            finally:
                cap.release()


if __name__ == "__main__":
    unittest.main()
