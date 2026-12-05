"""rembg / MediaPipe choice for `carry:` cut-outs. No model is ever downloaded here: rembg is stubbed."""
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import footage  # noqa: E402

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None


@unittest.skipIf(np is None, "numpy needed")
class SegmenterChoiceTests(unittest.TestCase):
    def setUp(self):
        footage._REMBG.clear()

    def test_rembg_preferred_when_its_model_is_on_disk(self):
        with patch.dict(os.environ, {"MV_SEGMENT": ""}), \
                patch.object(footage, "rembg_ready", return_value=True), \
                patch.object(footage, "_rembg_segmenter", return_value="rembg") as rb, \
                patch.object(footage, "_segmenter", return_value="mediapipe"):
            self.assertEqual(footage.cutout_segmenter(), "rembg")
            rb.assert_called_once()

    def test_mediapipe_when_rembg_missing_or_forced(self):
        with patch.object(footage, "_segmenter", return_value="mediapipe"):
            with patch.object(footage, "rembg_ready", return_value=False):
                self.assertEqual(footage.cutout_segmenter(), "mediapipe")
            with patch.dict(os.environ, {"MV_SEGMENT": "mediapipe"}), \
                    patch.object(footage, "rembg_ready", return_value=True):
                self.assertEqual(footage.cutout_segmenter(), "mediapipe")

    def test_no_segmenter_names_both_installs(self):
        with patch.object(footage, "rembg_ready", return_value=False), \
                patch.object(footage, "_segmenter", side_effect=RuntimeError("no MediaPipe")):
            with self.assertRaises(RuntimeError) as cm:
                footage.cutout_segmenter()
            self.assertIn("--install cutout", str(cm.exception))

    def test_rembg_not_importable_is_not_ready(self):
        with patch("importlib.util.find_spec", return_value=None):
            self.assertFalse(footage.rembg_ready())

    def test_rembg_mask_becomes_float_0_1(self):
        calls = {}

        def new_session(name):
            calls["model"] = name
            return "sess"

        def remove(rgb, session=None, only_mask=False):
            calls["only_mask"] = only_mask
            m = np.zeros(rgb.shape[:2], np.uint8)
            m[1:3, 1:3] = 255
            return m

        fake = types.ModuleType("rembg")
        fake.new_session, fake.remove = new_session, remove
        with patch.dict(sys.modules, {"rembg": fake}), patch.dict(os.environ, {"MV_REMBG_MODEL": "u2net_human_seg"}):
            m = footage._rembg_segmenter()(np.zeros((4, 5, 3), np.uint8))
        self.assertEqual(calls, {"model": "u2net_human_seg", "only_mask": True})
        self.assertEqual(m.shape, (4, 5))
        self.assertAlmostEqual(float(m.max()), 1.0)
        self.assertAlmostEqual(float(m[0, 0]), 0.0)

    def test_model_home_respects_the_users_choice(self):
        with patch.dict(os.environ, {"U2NET_HOME": "/somewhere", "REMBG_HOME": ""}):
            footage._rembg_home(Path("/skill"))
            self.assertEqual(os.environ["U2NET_HOME"], "/somewhere")
        env = {k: v for k, v in os.environ.items() if k not in ("U2NET_HOME", "REMBG_HOME")}
        with patch.dict(os.environ, env, clear=True):
            footage._rembg_home(Path("/skill"))
            self.assertEqual(Path(os.environ["U2NET_HOME"]), Path("/skill") / "tools" / "rembg")


@unittest.skipIf(np is None or shutil.which("ffmpeg") is None, "numpy + FFmpeg needed")
class CutoutPngTests(unittest.TestCase):
    def test_cutout_png_keeps_the_masked_subject_only(self):
        try:
            import cv2
        except ImportError:
            self.skipTest("OpenCV needed")
        w, h = 160, 90

        def seg(rgb):  # stand-in for rembg: a centred blob
            m = np.zeros(rgb.shape[:2], np.float32)
            m[25:65, 60:100] = 1.0
            return m

        with tempfile.TemporaryDirectory() as d:
            vid = Path(d) / "shot.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={w}x{h}:r=25:d=1",
                            "-pix_fmt", "yuv420p", str(vid)], check=True)
            with patch.object(footage, "cutout_segmenter", return_value=seg):
                png = footage.subject_cutout(vid, Path(d) / "carry" / "c.png", w, h)
            a = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)[..., 3]
        self.assertGreater(int(a[45, 80]), 200)   # inside the subject
        self.assertEqual(int(a[5, 5]), 0)          # background is transparent


if __name__ == "__main__":
    unittest.main()
