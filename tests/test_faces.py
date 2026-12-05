"""faces.py: YuNet first, Haar fallback, the frontal test from landmarks. Synthetic images only."""
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import faces  # noqa: E402

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover - CI installs OpenCV
    cv2 = None


class FrontalTests(unittest.TestCase):
    # (right eye, left eye, nose, right mouth, left mouth) of a 100 px face
    FRONT = ((30, 40), (70, 40), (50, 60), (35, 78), (65, 78))

    def test_front_face(self):
        self.assertTrue(faces.frontal(self.FRONT, 100))
        self.assertTrue(faces.Face(0, 0, 100, 100, marks=self.FRONT).frontal)

    def test_profile_eyes_together(self):
        self.assertFalse(faces.frontal(((45, 40), (60, 40), (75, 60), (50, 78), (62, 78)), 100))

    def test_nose_outside_the_eyes(self):
        self.assertFalse(faces.frontal(((30, 40), (70, 40), (72, 60), (50, 78), (70, 78)), 100))

    def test_upside_down(self):
        self.assertFalse(faces.frontal(((30, 78), (70, 78), (50, 60), (35, 40), (65, 40)), 100))

    def test_haar_boxes(self):
        self.assertTrue(faces.Face(0, 0, 10, 10).frontal)
        self.assertFalse(faces.Face(0, 0, 10, 10, turned=True).frontal)


@unittest.skipIf(cv2 is None, "OpenCV not installed")
class DetectTests(unittest.TestCase):
    def test_model_ships_and_loads(self):
        self.assertTrue(faces.MODEL.exists())
        if hasattr(cv2, "FaceDetectorYN"):
            self.assertEqual(faces.backend(), "yunet")

    def test_no_faces_in_flat_or_noise_frames(self):
        rng = np.random.default_rng(1)
        for im in (np.zeros((180, 320, 3), np.uint8), rng.integers(0, 255, (360, 640, 3), dtype=np.uint8),
                   np.full((90, 160), 128, np.uint8)):   # grey input is accepted too
            self.assertEqual(faces.detect(im), [])
        self.assertEqual(faces.detect(None), [])

    def test_sizes_change_between_calls(self):
        for w, h in ((320, 180), (1280, 720), (90, 160)):
            self.assertEqual(faces.detect(np.zeros((h, w, 3), np.uint8), rgb=True), [])

    def test_haar_fallback(self):
        saved = dict(faces._state)
        try:
            faces._state.clear()
            faces._state["kind"] = None
            self.assertEqual(faces.detect(np.zeros((90, 160, 3), np.uint8)), [])   # no detector: no faces
            faces._state.clear()
            if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
                faces._state.update(kind="haar", haar=[cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in
                                                       ("haarcascade_frontalface_default.xml",
                                                        "haarcascade_profileface.xml")])
                self.assertEqual(faces.detect(np.zeros((180, 320, 3), np.uint8), profile=True), [])
        finally:
            faces._state.clear()
            faces._state.update(saved)


if __name__ == "__main__":
    unittest.main()
