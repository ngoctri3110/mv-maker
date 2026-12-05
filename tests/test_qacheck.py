"""qacheck.py: sound vs song, cuts vs plan, render-made shake. Synthetic signals and FFmpeg-made clips only."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import numpy as np  # noqa: E402

import mv  # noqa: E402
import qacheck as QC  # noqa: E402

SR = 8000


def clicks(seconds: float, seed: int = 3):
    """Noise bursts at random times: a signal whose flux has one clear alignment."""
    rng = np.random.default_rng(seed)
    x = np.zeros(int(seconds * SR), np.float32)
    t = 0.0
    while t < seconds - 0.1:
        t += rng.uniform(0.08, 0.35)
        a = int(t * SR)
        n = int(SR * rng.uniform(0.01, 0.04))
        x[a:a + n] += rng.normal(0, rng.uniform(0.2, 0.8), len(x[a:a + n])).astype(np.float32)
    return x


class SoundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.song = clicks(30.0)
        cls.song_f = mv._flux(cls.song)
        cls.pre = 1.0

    def out(self, start: float, dur: float, late_ms: float = 0.0, slip_at: float | None = None, slip_ms: float = 0.0):
        a = int((start - late_ms / 1000) * SR)
        x = self.song[a:a + int(dur * SR)].copy()
        if slip_at is not None:                           # from slip_at on, the sound is late by slip_ms more
            k, d = int(slip_at * SR), int(slip_ms / 1000 * SR)
            x[k + d:] = x[k:len(x) - d]
        return x

    def offsets(self, x, start):
        song_f = mv._flux(self.song[int((start - self.pre) * SR):])
        return QC.window_offsets(song_f, mv._flux(x), int(self.pre * QC.FPS_FLUX))

    def test_in_sync_passes(self):
        offs = self.offsets(self.out(5.0, 20.0), 5.0)
        self.assertTrue(all(abs(o) <= 15 for _, o, _ in offs), offs)
        self.assertIsNone(QC.judge_audio(offs))

    def test_late_sound_fails(self):
        offs = self.offsets(self.out(5.0, 20.0, late_ms=80), 5.0)
        msg = QC.judge_audio(offs)
        self.assertIsNotNone(msg)
        self.assertIn("late", msg)
        self.assertTrue(all(65 <= o <= 95 for _, o, p in offs if p >= 0.3), offs)

    def test_slip_halfway_fails_on_spread(self):
        offs = self.offsets(self.out(5.0, 20.0, slip_at=13.0, slip_ms=90), 5.0)
        msg = QC.judge_audio(offs)
        self.assertIsNotNone(msg)
        self.assertIn("slips", msg)

    def test_silence_is_not_judged(self):
        self.assertIsNone(QC.judge_audio([(1.0, 300.0, 0.05), (2.0, -200.0, 0.1)]))


class CutTests(unittest.TestCase):
    def test_in_sync_footage_through_a_boundary_is_no_cut(self):
        shots = [{"id": "A", "start": 0, "end": 2, "layers": [{"src": "mv", "in": 10.0}]},
                 {"id": "B", "start": 2, "end": 4, "layers": [{"src": "mv", "in": 12.0}]},
                 {"id": "C", "start": 4, "end": 6, "layers": [{"src": "mv", "in": 40.0}]},
                 {"id": "D", "start": 6, "end": 8, "transition": "dissolve", "layers": [{"src": "x"}]},
                 {"id": "E", "start": 8, "end": 9, "layers": [{"src": "y"}]}]
        cuts = QC.visible_cuts(shots, 0.0, 0.0, 0.0, 30, mv.parse_transition)
        self.assertEqual(cuts, [4.0, 6.0])               # B plays on from A; D -> E dissolves

    def test_cut_lead_and_offset(self):
        shots = [{"id": "A", "start": 10, "end": 12, "layers": [{"src": "a"}]},
                 {"id": "B", "start": 12, "end": 14, "layers": [{"src": "b"}]}]
        self.assertAlmostEqual(QC.visible_cuts(shots, 10.0, 0.0, 0.05, 30, mv.parse_transition)[0], 1.95)

    def test_pairs_and_judgement(self):
        planned = [1.0, 2.0, 3.0, 4.0, 5.0]
        fps = 30
        self.assertIsNone(QC.judge_cuts(QC.cut_offsets(planned, planned, fps), 5))
        late = [t + 3 / fps for t in planned]
        msg = QC.judge_cuts(QC.cut_offsets(late, planned, fps), 5)
        self.assertIn("3.0 frames late", msg)
        drift = [t + ((i - 2) * 0.8) / fps for i, t in enumerate(planned)]   # median 0, grows 3.2 frames
        self.assertIn("drifts", QC.judge_cuts(QC.cut_offsets(drift, planned, fps), 5))

    def test_two_hits_near_one_cut_are_ambiguous(self):
        self.assertEqual(QC.cut_offsets([1.0, 1.05], [1.0], 30), [])
        self.assertEqual(QC.cut_offsets([2.0], [1.0], 30), [])          # nothing within 3 frames

    def test_parse_scenes(self):
        log = "[Parsed_metadata_3 @ 0x1] frame:12 pts:12 pts_time:0.4\n[Parsed_metadata_3 @ 0x1] lavfi.scd.time=0.4\n"
        self.assertEqual(QC.parse_scenes(log), [0.4])


@unittest.skipIf(shutil.which("ffmpeg") is None, "needs FFmpeg")
class ShakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.tex = cls.tmp / "tex.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "nullsrc=s=800x800,geq=random(1)*255:128:128",
                        "-frames:v", "1", "-vf", "gblur=sigma=1.2", str(cls.tex)], check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def clip(self, name: str, x: str, y: str) -> Path:
        out = self.tmp / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "2", "-i", str(self.tex),
                        "-vf", f"crop=640:360:'{x}':'{y}',format=yuv420p", "-c:v", "libx264", "-crf", "12",
                        str(out)], check=True)
        return out

    def shake(self, f: Path) -> float:
        fps, w, h, dx, dy, rr = QC.shifts(f)
        return QC.shake_px(dx, dy, rr, fps)

    def test_static_and_slow_pan_pass(self):
        self.assertLess(self.shake(self.clip("static", "60", "60")), QC.RMS_PX)
        self.assertLess(self.shake(self.clip("pan", "20+n*2", "60")), QC.RMS_PX)

    def test_rounded_pan_stutters(self):
        # 1.5 px a frame, rounded to whole (even) pixels by crop: steps of 0 / 2 px - the zoompan rounding look
        self.assertGreater(self.shake(self.clip("stutter", "20+n*1.5", "60")), QC.RMS_PX)

    def test_shake_is_caught(self):
        px = self.shake(self.clip("shake", "60+3*sin(n*2.1)", "60+2*cos(n*1.7)"))
        self.assertGreater(px, QC.RMS_PX)
        self.assertIn("shakes", QC.judge_shake(px, "S01"))

    def test_portrait_and_landscape_read_alike(self):
        tall = self.tmp / "tall.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "2", "-i", str(self.tex),
                        "-vf", "crop=360:640:'60+3*sin(n*2.1)':'0',format=yuv420p", "-c:v", "libx264", "-crf", "12",
                        str(tall)], check=True)
        wide = self.shake(self.clip("wide", "60+3*sin(n*2.1)", "60"))
        self.assertAlmostEqual(self.shake(tall), wide, delta=0.25 * wide)

    def test_transition_ends_are_left_out(self):
        fps, w, h, dx, dy, rr = QC.shifts(self.clip("calm", "60", "60"))
        dx = dx.copy()
        dx[:9] = [0, 30, -30, 25, -25, 20, -20, 15, -15]             # a spin / glitch drawn over the first frames
        self.assertGreater(QC.shake_px(dx, dy, rr, fps), QC.RMS_PX)
        self.assertLess(QC.shake_px(dx, dy, rr, fps, head=0.15 + 0.3), QC.RMS_PX)

    def test_still_shot_choice(self):
        still = lambda s: s in ("img", "img2")  # noqa: E731
        self.assertTrue(QC.still_shot({"layers": [{"src": "img", "camera": "push"}]}, still))
        self.assertTrue(QC.still_shot({"layers": [{"src": "img"}, {"src": "vid", "blend": "screen"}]}, still))
        self.assertFalse(QC.still_shot({"layers": [{"src": "vid"}]}, still))
        self.assertFalse(QC.still_shot({"beat_fx": ["zoom"], "layers": [{"src": "img"}]}, still))
        self.assertFalse(QC.still_shot({"fx": ["handheld:1"], "layers": [{"src": "img"}]}, still))
        self.assertFalse(QC.still_shot({"layers": [{"src": "img", "fx": ["weave"]}]}, still))


if __name__ == "__main__":
    unittest.main()
