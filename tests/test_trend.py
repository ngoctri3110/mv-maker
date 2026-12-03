import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import mv  # noqa: E402
import trend as TR  # noqa: E402


class WatchdogTests(unittest.TestCase):
    def test_output_file_only_for_ffmpeg_writing_a_file(self):
        self.assertEqual(mv._output_file(["ffmpeg", "-i", "a.mp4", "out.mp4"], Path("/w")), Path("/w") / "out.mp4")
        self.assertIsNone(mv._output_file(["ffmpeg", "-i", "a", "-f", "null", "-"], None))
        self.assertIsNone(mv._output_file(["ffmpeg", "-i", "a", "f_%04d.png"], None))
        self.assertIsNone(mv._output_file(["python", "x.py", "out.mp4"], None))

    def test_a_process_whose_output_stops_growing_is_killed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.bin"
            cmd = [sys.executable, "-c", f"open(r'{out}', 'w').write('x'); import time; time.sleep(60)"]
            t = time.time()
            self.assertIsNone(mv._run_watched(cmd, None, True, out, stall=2))
            self.assertLess(time.time() - t, 20)

    def test_run_retries_then_dies_on_a_repeated_hang(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.bin"
            with patch.object(mv, "_output_file", return_value=out), \
                    patch.object(mv, "_run_watched", return_value=None) as w, self.assertRaises(SystemExit):
                mv.run(["ffmpeg", "x"], stall=1)
            self.assertEqual(w.call_count, 2)


class SongStartTests(unittest.TestCase):
    def test_beats_and_lyrics_move_to_the_storyboard_timeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "analysis.json").write_text(json.dumps({"beats": [29.5, 30.0, 30.5, 31.0], "downbeats_guess": [30.0]}))
            (root / "lyrics.yaml").write_text(yaml.safe_dump({"lines": [
                {"start": 30.4, "end": 31.6, "text": "a b", "words": [["a", 30.4, 30.9], ["b", 31.0, 31.6]]}]}))
            (root / "storyboard.yaml").write_text(yaml.safe_dump({
                "song_start": 30, "lyrics_file": "lyrics.yaml", "shots": [{"id": "S1", "start": 0, "end": 2}]}))
            p = mv.Project(root)
            self.assertEqual(p.beats, [0.0, 0.5, 1.0])
            self.assertEqual(p.beats_audio[0], 29.5)
            self.assertEqual(p.downbeats, [0.0])
            ln = p.lyric_lines()[0]
            self.assertAlmostEqual(ln["start"], 0.4)
            self.assertAlmostEqual(ln["words"][1][1], 1.0)
            self.assertAlmostEqual(p.lyric_lines(audio=True)[0]["start"], 30.4)


class TrendTests(unittest.TestCase):
    def test_zoom_and_shake_are_not_cuts(self):
        import numpy as np
        rng = np.random.default_rng(3)
        a = (rng.random((40, 24)) * 255).astype(np.uint8)
        a = np.kron(a, np.ones((4, 4), np.uint8))          # 160 x 96 blocky picture
        import cv2
        h, w = a.shape
        z = cv2.resize(a[8:h - 8, 5:w - 5], (w, h), interpolation=cv2.INTER_AREA)   # ~1.1x zoom
        self.assertTrue(TR.same_shot(a, z))
        self.assertTrue(TR.same_shot(a, np.roll(a, (2, 4), axis=(0, 1))))
        self.assertTrue(TR.same_shot(a, np.clip(a.astype(int) + 60, 0, 255).astype(np.uint8)))   # beat flash
        b = np.kron((rng.random((40, 24)) * 255).astype(np.uint8), np.ones((4, 4), np.uint8))
        self.assertFalse(TR.same_shot(a, b))

    def _rep(self, **kw):
        base = {"source": "x", "format": "9:16", "shot_beats": 1.9, "cut_on_beat": 0.9, "cut_offset_ms": -33,
                "transitions": {"cut": 0.6, "flash": 0.4}, "beat_zoom": 2.2, "beat_shake": 1.1, "beat_flashes": 0,
                "velocity": True, "look": {"grade": "teal-orange", "letterbox": False},
                "text": {"on_screen": 0.8, "changes_per_s": 1.5, "bands": {"bottom": 0.7, "middle": 0.2}},
                "hook": {"cuts_3s": 4, "flash_3s": True}, "loops": True}
        base.update(kw)
        return base

    def test_recipe_translates_beats_to_the_song_tempo(self):
        rc = TR.recipe([self._rep(), self._rep(shot_beats=2.2)], 120)
        ch = rc["plan"]["sections"]["chorus"]
        self.assertEqual(rc["trend"]["shot_beats"], 2)
        self.assertEqual(ch["shot_len"], 1.0)                 # 2 beats at 120 bpm
        self.assertEqual(ch["beat_fx"], ["zoom"])
        self.assertTrue(ch["velocity"])
        self.assertEqual(ch["transition"], "flash:0.12")
        self.assertEqual(ch["fx"], ["grade:teal-orange"])
        self.assertEqual(ch["lyric_style"], "word")
        self.assertEqual(rc["plan"]["cut_lead"], "1f")
        self.assertEqual(rc["plan"]["sections"]["verse"]["shot_len"], 2.0)
        self.assertIsNot(rc["plan"]["sections"]["verse"]["fx"], ch["fx"])     # no YAML aliases
        self.assertIn("shot_len", rc["plan"]["sections"]["chorus@last"])

    def test_recipe_without_song_tempo_stays_in_beats(self):
        rc = TR.recipe([self._rep()], None)
        self.assertNotIn("shot_len", rc["plan"]["sections"]["chorus"])
        self.assertIn("run mv analyze", rc["trend"]["notes"][0])

    def test_merge_plan_keeps_content_keys(self):
        plan = {"genre": "pop", "sections": {"chorus": {"look_for": ["friends on a beach"], "role": ["performance"],
                                                        "transition": "cut"}}}
        out = TR.merge_plan(plan, {"cut_lead": "1f", "sections": {"chorus": {"transition": "flash:0.12", "shot_len": 1.0},
                                                                   "verse": {"shot_len": 2.0}}})
        self.assertEqual(out["sections"]["chorus"]["look_for"], ["friends on a beach"])
        self.assertEqual(out["sections"]["chorus"]["transition"], "flash:0.12")
        self.assertEqual(out["sections"]["verse"]["shot_len"], 2.0)
        self.assertEqual(out["cut_lead"], "1f")
        self.assertEqual(out["genre"], "pop")

    def test_search_shorts_ranks_by_views_and_marks_fresh(self):
        def fake(q):
            if "sp=CAI" in q:                     # the date-sorted results page (yt-dlp dropped ytsearchdate)
                return [{"id": "B", "title": "new #vpop", "view_count": 50, "duration": 20}]
            return [{"id": "A", "title": "hit #vpop #edit", "view_count": 9000, "duration": 15},
                    {"id": "B", "title": "new #vpop", "view_count": 50, "duration": 20},
                    {"id": "C", "title": "long", "view_count": 99999, "duration": 600}]
        rows = TR.search_shorts("vpop edit", 5, runner=fake)
        self.assertEqual([r["url"].rsplit("/", 1)[-1] for r in rows], ["A", "B"])   # long video dropped
        self.assertTrue(rows[1]["fresh"])
        self.assertEqual(TR.hashtags([r["title"] for r in rows])[0], ("#vpop", 2))


class PipelineTests(unittest.TestCase):
    def test_trends_then_reference_offline(self):
        import argparse
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "prj"
            root.mkdir()
            vid = Path(tmp) / "ref.mp4"          # synthetic "trend": three shots cut every second, a beat-like click
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=1",
                            "-f", "lavfi", "-i", "mandelbrot=s=180x320:r=30", "-f", "lavfi", "-i", "smptebars=s=180x320:r=30:d=1",
                            "-f", "lavfi", "-i", "aevalsrc='sin(2*PI*220*t)*exp(-12*mod(t,0.5))':s=22050:d=3",
                            "-filter_complex", "[1]trim=duration=1,setpts=PTS-STARTPTS[m];[0][m][2]concat=n=3:v=1:a=0[v]",
                            "-map", "[v]", "-map", "3:a", "-t", "3", "-pix_fmt", "yuv420p", str(vid)], check=True)
            rows = [{"url": str(vid), "title": "ref #edit", "views": 10, "duration": 3, "creator": "c", "thumb": None,
                     "provider": "youtube", "fresh": False}]
            with patch.object(TR, "search_shorts", return_value=rows):
                mv.cmd_trends(argparse.Namespace(query=["x edit"], project=str(root), n=5, links=None, no_sheet=True))
            ty = yaml.safe_load((root / "trends.yaml").read_text(encoding="utf-8"))
            self.assertEqual(ty["results"][0]["n"], 1)
            self.assertEqual(ty["hashtags"], ["#edit"])
            mv.cmd_reference(argparse.Namespace(project=str(root), refs=[], pick="1", apply=True, keep=False))
            self.assertTrue(vid.exists())                       # a local reference is never deleted
            tr = yaml.safe_load((root / "trend.yaml").read_text(encoding="utf-8"))
            self.assertEqual(tr["trend"]["references"], [str(vid)])
            self.assertIn("sections", yaml.safe_load((root / "plan.yaml").read_text(encoding="utf-8")))
            rep = yaml.safe_load(next((root / "refs" / "trend").glob("ref_*.yaml")).read_text(encoding="utf-8"))
            self.assertEqual(rep["cuts"], 2)
            self.assertTrue(next((root / "refs" / "trend").glob("ref_*.jpg")).exists())


if __name__ == "__main__":
    unittest.main()
