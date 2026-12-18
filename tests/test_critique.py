import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import critique as CR  # noqa: E402
import deliver as DL  # noqa: E402
import match as MT  # noqa: E402
import mv  # noqa: E402


class FixesTests(unittest.TestCase):
    def test_fixes_merge_over_the_storyboard_without_rewriting_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb = {"shots": [{"id": "S01", "start": 0, "end": 2, "fx": ["warm"]},
                            {"id": "S02", "start": 2, "end": 4, "beat_fx": ["flash"]}]}
            (root / "storyboard.yaml").write_text(yaml.safe_dump(sb), encoding="utf-8")
            (root / "fixes.yaml").write_text(yaml.safe_dump({"top": {"color_match": 0.6}, "shots": {
                "S01": {"fx": ["bright:-0.12", "warm"]}, "S02": {"beat_fx": ["zoom"]}}}), encoding="utf-8")
            p = mv.Project(root)
            self.assertEqual(p.shots[0]["fx"], ["warm", "bright:-0.12"])
            self.assertEqual(p.shots[1]["beat_fx"], ["flash"])        # the storyboard's own choice wins
            self.assertEqual(p.sb["color_match"], 0.6)
            self.assertNotIn("color_match", (root / "storyboard.yaml").read_text(encoding="utf-8"))


class CritiqueTests(unittest.TestCase):
    def test_score_counts_repeats_of_one_kind_less(self):
        one = CR.score([{"kind": "readable", "severity": 1}])
        three = CR.score([{"kind": "readable", "severity": 1}] * 3)
        mixed = CR.score([{"kind": "readable", "severity": 1}, {"kind": "hook", "severity": 1},
                          {"kind": "dead", "severity": 1}])
        self.assertEqual(one, 92)
        self.assertGreater(three, mixed)
        self.assertEqual(CR.score([]), 100)

    def test_dead_zones_are_split_by_cuts_and_lyrics(self):
        import numpy as np
        act = np.full(int(10 * CR.FPS), 0.3, np.float32)
        act[20:80] = 0.0                                  # 2 s - 8 s: nothing moves
        z = CR.dead_zones(act, 0.0, [5.0], [])
        self.assertEqual([(d["at"], d["end"]) for d in z], [(2.0, 5.0), (5.0, 8.0)])
        self.assertEqual(CR.dead_zones(act, 0.0, [4.0, 6.0], [3.0]), [])

    def test_energy_mismatch_flags_static_shots_on_loud_parts(self):
        import numpy as np
        shots = [{"id": f"S{i}", "start": i * 2.0, "end": i * 2.0 + 2, "beat_fx": None} for i in range(5)]
        music = [0.1, 0.2, 0.3, 0.9, 1.0]
        act = np.full(10 * CR.FPS, 0.5, np.float32)
        act[8 * CR.FPS:] = 0.01                           # the loudest shot (S4) is static
        iss = CR.energy_issues(shots, music, act, 0.0)
        self.assertEqual([i["shot"] for i in iss], ["S4"])
        self.assertEqual(iss[0]["fix"], {"beat_fx": ["zoom"]})

    def _text(self, bg, fill, outline=None):
        import numpy as np
        import cv2
        plain = np.full((200, 200, 3), bg, np.uint8)
        final = plain.copy()
        glyph = np.zeros((200, 200), np.uint8)
        cv2.putText(glyph, "ABCD", (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.6, 255, 3)
        if outline is not None:                           # a libass-style outline around the glyphs
            ring = cv2.dilate(glyph, np.ones((5, 5), np.uint8)) > 0
            final[ring] = outline
        final[glyph > 0] = fill
        return CR.readability(final, plain)

    def test_readability_counts_the_outline(self):
        self.assertLess(self._text((235, 235, 210), (255, 255, 255))["ratio"], 1.5)          # white on cream
        self.assertGreater(self._text((235, 235, 210), (255, 255, 255), (0, 0, 0))["ratio"], 3)  # with an outline
        self.assertGreater(self._text((20, 20, 30), (255, 255, 255))["ratio"], 7)
        self.assertIsNone(CR.readability(*(self._img(),) * 2))

    def _img(self):
        import numpy as np
        return np.full((50, 50, 3), 128, np.uint8)

    def test_similar_and_colour_jump(self):
        import numpy as np
        rng = np.random.default_rng(1)
        a = (rng.random((96, 54, 3)) * 255).astype(np.uint8)
        self.assertGreater(CR.similar(a, a), 0.99)
        self.assertLess(CR.similar(a, (rng.random((96, 54, 3)) * 255).astype(np.uint8)), 0.3)
        self.assertGreater(CR.colour_jump(np.zeros((9, 9, 3), np.uint8), np.full((9, 9, 3), 200, np.uint8)), 0.7)


class EnergyMatchTests(unittest.TestCase):
    def test_loud_shots_rank_with_moving_scenes(self):
        er, mr = MT.energy_fit([0.1, 0.9, 0.5], {"calm": 0.001, "busy": 0.05, "mid": 0.01})
        self.assertEqual(er, [0.0, 1.0, 0.5])
        self.assertEqual(mr, {"calm": 0.0, "busy": 1.0, "mid": 0.5})


    def test_rerank_puts_moving_scenes_on_loud_shots(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "audio").mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "aevalsrc='0.05*sin(2*PI*220*t)+0.9*gt(t,4)*sin(2*PI*110*t)':s=22050:d=8",
                            str(root / "audio" / "s.wav")], check=True)
            shots = [{"id": "Q", "start": 0, "end": 4}, {"id": "L", "start": 4, "end": 8}]
            (root / "storyboard.yaml").write_text(yaml.safe_dump({"audio": "audio/s.wav", "shots": shots}))
            p = mv.Project(root)
            lib = [{"src": s_, "start": 0.0, "end": 5.0} for s_ in ("calm", "mid", "busy")]
            cands = {sid: [{"key": f"{s_}@0.00", "score": 1.0} for s_ in ("calm", "mid", "busy")] for sid in ("Q", "L")}
            motion = {"calm": 0.001, "mid": 0.01, "busy": 0.05}
            with patch.object(MT, "scene_motion", side_effect=lambda f, a, b: motion[f.stem]),                     patch.object(mv.Project, "source_file", lambda self, sid: Path(f"{sid}.mp4")):
                mv._energy_rerank(p, p.shots, cands, lib, root, 0.03)
            self.assertEqual(cands["L"][0]["key"], "busy@0.00")
            self.assertEqual(cands["Q"][0]["key"], "calm@0.00")
            self.assertEqual(cands["L"][0]["fit"], 1.0)


class VariantTests(unittest.TestCase):
    def test_peak_window_avoids_the_opening_and_shrinks_to_fit_a_chorus(self):
        import numpy as np
        level = np.zeros(300, np.float32)
        level[100:150] = 1.0                              # 10 - 15 s loudest
        level[190:230] = 0.8                              # 19 - 23 s second
        bars = [k * 2.0 for k in range(15)]
        self.assertEqual(DL.peak_window(level, 10, 0.0, 0.0, 30.0, 4.0, bars=bars), (10.0, 14.0))
        h = DL.peak_window(level, 10, 0.0, 0.0, 23.0, 4.0, avoid=(10.0, 20.0), bars=bars, within=[(10, 15), (19, 22)])
        self.assertTrue(19.0 <= h[0] and h[1] <= 22.0)    # second chorus, shortened to fit
        self.assertLess(h[1] - h[0], 4.0)

    def test_variant_graph_flash_join_and_loop(self):
        g, dur = DL.variant_graph([(20.0, 23.0), (10.0, 20.0)], True, 30)
        self.assertIn("xfade=transition=fadewhite:duration=0.15:offset=2.850", g)
        self.assertIn("loop=loop=-1:size=1", g)
        self.assertIn("fps=30,settb=AVTB[ls]", g)
        self.assertAlmostEqual(dur, 12.85)
        g2, d2 = DL.variant_graph([(0.0, 5.0)], False, 30, fade_out=False)
        self.assertNotIn("xfade", g2)
        self.assertEqual(d2, 5.0)

    def test_variants_from_a_synthetic_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "audio").mkdir()
            (root / "out").mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "aevalsrc='sin(2*PI*220*t)*exp(-8*mod(t,0.5))*(1+2*gt(t,6))':s=22050:d=12",
                            str(root / "audio" / "song.wav")], check=True)
            beats = [round(k * 0.5, 3) for k in range(24)]
            (root / "analysis.json").write_text(json.dumps({"beats": beats, "downbeats_guess": beats[::4], "tempo_bpm": 120}))
            shots = [{"id": "S1", "start": 0, "end": 6, "section": "verse"},
                     {"id": "S2", "start": 6, "end": 9, "section": "chorus"},
                     {"id": "S3", "start": 9, "end": 12, "section": "chorus"}]
            (root / "storyboard.yaml").write_text(yaml.safe_dump({"slug": "t", "audio": "audio/song.wav", "shots": shots}))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=24:d=12",
                            "-i", str(root / "audio" / "song.wav"), "-c:v", "libx264", "-preset", "ultrafast",
                            "-c:a", "aac", "-shortest", str(root / "out" / "t_proxy_9x16.mp4")], check=True)
            mv.cmd_variants(argparse.Namespace(project=str(root), mode="proxy", lengths="4,full", openings="asis,cold",
                                               loop=True))
            vd = root / "out" / "variants"
            names = sorted(f.name for f in vd.glob("*.mp4"))
            self.assertIn("t_4s_cold_loop_proxy.mp4", names)
            self.assertIn("t_full_asis_proxy.mp4", names)
            self.assertEqual(len(names), 6)
            self.assertTrue((vd / "t_4s_asis_proxy.jpg").exists())
            self.assertIn("| t_4s_cold_proxy.mp4", (vd / "variants.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
