import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import blender as BL  # noqa: E402
import gen  # noqa: E402
import mv  # noqa: E402
import shader as SH  # noqa: E402


class ShaderTests(unittest.TestCase):
    def test_parse_shader_kinds_with_defaults_and_palette(self):
        kind, cols = gen.parse("tunnel:$1,$a", ["#101010", "#202020"], "#ff0000")
        self.assertEqual(kind, "tunnel")
        self.assertEqual(cols[:2], ["#101010", "#ff0000"])
        self.assertEqual(len(cols), 3)  # third colour from the shader's defaults
        self.assertEqual(gen.parse("terrain")[1], SH.SHADERS["terrain"]["cols"])
        with self.assertRaises(ValueError):
            gen.parse("nope:#fff")

    def test_music_beat_pulse_clock_and_ago(self):
        m = SH.Music(None, [1.0, 1.5, 2.0, 2.5], [1.0], Path(tempfile.mkdtemp()))
        on = m.at(1.5, 24)
        self.assertAlmostEqual(on["BEAT"], 1.0, places=3)
        self.assertAlmostEqual(on["BEATS"], 1.0, places=3)
        mid = m.at(1.75, 24)
        self.assertLess(mid["BEAT"], 0.3)
        self.assertAlmostEqual(mid["BEATS"], 1.5, places=3)
        self.assertAlmostEqual(mid["AGO"][0], 0.25, places=3)
        self.assertAlmostEqual(mid["AGO"][1], 0.75, places=3)
        self.assertEqual(mid["AGO"][3], 99.0)
        self.assertGreater(m.at(3.0, 24)["DIST"], m.at(2.0, 24)["DIST"])

    def test_shader_falls_back_to_ffmpeg_background(self):
        with patch.object(SH, "render", side_effect=SH.Unavailable("no GL")):
            args, pre = gen.build("liquid:#000000,#ff0000,#00ff00", 64, 64, 24, 1.0, Path(tempfile.mkdtemp()) / "gen",
                                  "x", shader={"music": object(), "log": lambda *_: None})
        self.assertIn("gradients", " ".join(args))
        self.assertTrue(pre[-1].endswith("[x]"))

    def test_shader_clip_becomes_the_layer_input(self):
        with patch.object(SH, "render", return_value=Path("clip.mp4")) as r:
            args, pre = gen.build("warp", 64, 64, 24, 1.0, Path(tempfile.mkdtemp()) / "gen", "x",
                                  shader={"music": object(), "t0": 12.5, "log": lambda *_: None})
        self.assertEqual(args, ["-i", "clip.mp4"])
        self.assertEqual(r.call_args.args[6], 12.5)
        self.assertEqual(pre, ["[IN0]format=gbrp[x]"])


class BlenderTests(unittest.TestCase):
    def test_validate(self):
        self.assertIsNone(BL.validate({"scene": "stage"}))
        self.assertIn("one of", BL.validate({"scene": "castle"}))
        self.assertIn("text3d needs", BL.validate({"scene": "text3d"}))

    def test_validate_character_files(self):
        self.assertIsNone(BL.validate({"scene": "stage", "character": "chibi"}))
        self.assertIsNone(BL.validate({"scene": "stage", "character": "assets/idol.vrm"}))
        self.assertIn(".vrm", BL.validate({"scene": "stage", "character": "assets/idol.obj"}))

    def test_lip_sync_drivers_follow_the_sung_words(self):
        m = SH.Music(None, [i * 0.5 for i in range(40)], [], Path(tempfile.mkdtemp()))
        lyrics = [{"_words": [("a", 1.0, 1.4), ("b", 1.5, 2.0)]}]
        d = BL.frame_drivers(m, 0.0, 0.0, 60, 24, lyrics)
        self.assertIn("VOX", d[0])
        self.assertEqual(d[12]["SING"], 0.0)        # 0.50 s: before the first word
        self.assertEqual(d[29]["SING"], 1.0)        # 1.21 s: first word
        self.assertEqual(d[29]["WORD"], 1)
        self.assertEqual(d[40]["WORD"], 2)          # 1.67 s: second word
        self.assertEqual(d[55]["SING"], 0.0)        # 2.29 s: after the line
        self.assertEqual(BL.frame_drivers(m, 0.0, 0.0, 2, 24, [])[0]["SING"], 1.0)   # no lyrics: always open

    def test_find_honours_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / ("blender.exe" if os.name == "nt" else "blender")
            fake.write_bytes(b"")
            with patch.dict(os.environ, {"MV_BLENDER": str(fake)}):
                self.assertEqual(BL.find(Path(tmp)), fake)

    def _project(self, root: Path):
        font = root / "test.ttf"
        font.write_bytes(b"synthetic-font")
        sb = {"title": "3D test", "format": "9:16", "font_file": str(font), "palette": ["#000000", "#00ffff", "#ff00ff"],
              "sources": {"bg": {"gen": "gradient:#000000,#ffffff"},
                          "dancer": {"blender": {"scene": "stage", "set": "void", "transparent": True}}},
              "shots": [{"id": "S01", "start": 0, "end": 2, "layers": [{"src": "bg"}, {"src": "dancer", "blend": "alpha"}]}]}
        (root / "storyboard.yaml").write_text(yaml.safe_dump(sb, allow_unicode=True), encoding="utf-8")
        return mv.Project(root)

    def _graph(self, root: Path) -> str:
        project = self._project(root)
        with patch.object(mv, "run", return_value=None):
            mv.Renderer(project, mode="proxy", encoder="libx264", jobs=1, force=True).render_shot(0)
        return (root / "build" / "proxy" / "shots" / "000_S01.filter").read_text(encoding="utf-8")

    def test_alpha_layer_is_overlaid_by_its_alpha(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(BL, "find", return_value=Path("blender")), \
                    patch.object(BL, "render", return_value=(root / "dancer.mkv", True)) as r:
                graph = self._graph(root)
            self.assertEqual(r.call_args.kwargs["quality"], "draft")              # proxy -> draft
            self.assertEqual(r.call_args.kwargs["colors"], ["#000000", "#00ffff", "#ff00ff"])
            self.assertIn("format=gbrap", graph)
            self.assertIn("overlay=format=gbrp", graph)
            self.assertNotIn("blend=all_mode=alpha", graph)

    def test_missing_blender_gives_a_labelled_placeholder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(BL, "find", return_value=None):
                self._graph(root)
            labels = " ".join(" ".join(p.read_text(encoding="utf-8").split()) for p in (root / "build" / "proxy" / "labels").glob("*.txt"))
            self.assertIn("Blender not installed", labels)


if __name__ == "__main__":
    unittest.main()
