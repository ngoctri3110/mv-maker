"""VieNeu integration without a model, network access or real speech. FFmpeg supplies synthetic tones."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"))
import explain  # noqa: E402
import mv  # noqa: E402
import narration as voice  # noqa: E402


class NarrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "project"
        self.config = self.root / "script.json"
        self.data = dict(voice="A", scenes=[dict(id="first", display="Headline", tts="Spoken text", seconds=9),
                                           dict(id="second", tts="Another line", voice="B"),
                                           dict(id="third", tts="Spoken text")])
        self.config.write_text(json.dumps(self.data), encoding="utf-8")
        self.args = argparse.Namespace(project=self.project, config=self.config, tts=True, force=False,
                                       voice=None, gap=None, audio=None, audio_dir=None, timing=None, beats=None,
                                       lyrics=None, style=None, format=None, tts_python=sys.executable)
        worker = patch.object(voice, "execute", side_effect=self.fake)
        self.worker = worker.start()
        self.addCleanup(worker.stop)

    @staticmethod
    def fake(python, jobs):
        for job in jobs:
            frequency = 440 if job["voice"] == "A" else 660
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                            f"sine=f={frequency}:d=0.38", "-ar", "24000", job["out"]], check=True)

    def test_narration_timing_mix_and_captions(self):
        explain.create(self.args)
        p = mv.Project(self.project)
        p.validate()
        self.assertEqual(p.motion_opts("M001")["title"], "Headline")
        self.assertEqual(p.sb["loudness"], -14)
        self.assertEqual(p.lyric_lines()[0]["text"], "Spoken text")
        self.assertAlmostEqual(p.lyric_lines()[0]["end"], .38, places=4)
        self.assertEqual([j["voice"] for j in self.worker.call_args.args[1]], ["A", "B"])
        audio = self.project / p.sb["audio"]
        timing = json.loads(audio.with_name("timing.json").read_text(encoding="utf-8"))
        self.assertEqual([s["id"] for s in timing["scenes"]], ["first", "second", "third"])
        for row, sh in zip(timing["scenes"], p.shots):
            self.assertGreaterEqual(row["seconds"], .38 + voice.DEFAULT_GAP)
            self.assertTrue((self.project / row["audio"]).is_file())
            for fps in [24, 30]:
                self.assertAlmostEqual(sh["end"] * fps, round(sh["end"] * fps), places=4)
        with wave.open(str(audio), "rb") as wav:
            self.assertEqual((wav.getframerate(), wav.getnchannels()), (48000, 1))
            self.assertEqual(wav.getnframes(), round(p.shots[-1]["end"] * 48000))
            wav.setpos(20000)
            self.assertFalse(any(wav.readframes(800)))
        # Reuse the original episode's IDs through mv explain --timing ... --audio-dir ...
        self.args.project = self.root / "reimport"
        self.args.tts = False
        self.args.tts_python = None
        self.args.timing = audio.with_name("timing.json")
        self.args.audio_dir = self.project
        explain.create(self.args)
        self.assertEqual(voice.wav_size(self.args.project / "audio/narration.wav"), voice.wav_size(audio))

    def test_cache_edit_pause_and_force(self):
        explain.create(self.args)
        sbfile = self.project / "storyboard.yaml"
        original = sbfile.read_bytes()
        p = mv.Project(self.project)
        old = self.project / p.sb["audio"]
        stamp = old.stat().st_mtime_ns
        voice.regenerate(self.args)
        self.assertEqual(self.worker.call_count, 1)
        self.assertEqual(original, sbfile.read_bytes())
        self.assertEqual(stamp, old.stat().st_mtime_ns)
        self.args.gap = 1.0
        voice.regenerate(self.args)
        self.assertEqual(self.worker.call_count, 1)
        self.assertTrue(old.exists())
        self.assertNotEqual(p.sb["audio"], mv.Project(self.project).sb["audio"])
        updated = yaml.safe_load(sbfile.read_bytes())
        updated["shots"][1]["tts"] = "Edited line"
        sbfile.write_text(yaml.safe_dump(updated), encoding="utf-8")
        voice.regenerate(self.args)
        self.assertEqual([j["text"] for j in self.worker.call_args.args[1]], ["Edited line"])
        self.args.force = True
        self.args.voice = "New speaker"
        voice.regenerate(self.args)
        self.assertEqual([j["voice"] for j in self.worker.call_args.args[1]], ["New speaker"] * 2)
        self.assertTrue(any((self.project / "build/narration-backups").glob("*.yaml")))

    def test_corrupt_cache_is_rebuilt(self):
        explain.create(self.args)
        next((self.project / "audio/vieneu/parts").glob("*.wav")).write_bytes(b"broken")
        voice.regenerate(self.args)
        self.assertEqual(len(self.worker.call_args.args[1]), 1)

    def test_failure_does_not_publish_or_rewrite_project(self):
        self.worker.side_effect = RuntimeError("worker failed")
        with self.assertRaisesRegex(RuntimeError, "worker failed"):
            explain.create(self.args)
        self.assertFalse(self.project.exists())
        self.args.tts = False
        self.args.tts_python = None
        explain.create(self.args)
        self.args.tts_python = sys.executable
        original = (self.project / "storyboard.yaml").read_bytes()
        with self.assertRaisesRegex(RuntimeError, "worker failed"):
            voice.regenerate(self.args)
        self.assertEqual((self.project / "storyboard.yaml").read_bytes(), original)

    def test_text_paragraphs_and_validation(self):
        f = self.root / "script.txt"
        f.write_text("# Intro\nFirst paragraph.\n\n# Next\nSecond paragraph.\n", encoding="utf-8")
        sb = explain.convert(f)[0]
        self.assertEqual([s["tts"] for s in sb["shots"]], ["First paragraph.", "Second paragraph."])
        with self.assertRaisesRegex(ValueError, "nonempty"):
            voice.units_for({"shots": [dict(tts=" ")]}, None)
        for gap in (-1, float("nan"), 20):
            with self.assertRaisesRegex(ValueError, "gap"):
                voice.synthesize(self.root, sb, gap=gap)
        self.assertFalse(self.worker.called)
        self.args.lyrics = "external.yaml"
        with self.assertRaisesRegex(ValueError, "timeline"):
            explain.create(self.args)

    def test_foreign_track_not_replaced(self):
        self.project.mkdir()
        f = self.project / "storyboard.yaml"
        f.write_text('audio: audio/song.mp3\nshots: [{tts: "Test"}]', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "another soundtrack"):
            voice.regenerate(self.args)
        self.assertFalse(self.worker.called)

    def test_external_interpreter_and_runtime_settings(self):
        cfg = self.root / "runtime.json"
        cfg.write_text('{"ffmpeg_dir":"existing"}', encoding="utf-8")
        with patch.object(voice.runtime, "RUNTIME_JSON", cfg):
            self.args.remember = True
            voice.voices(self.args)
            saved = json.loads(cfg.read_text(encoding="utf-8"))
            self.assertEqual(saved["ffmpeg_dir"], "existing")
            self.assertEqual(Path(saved["vieneu_python"]), Path(sys.executable))
            with self.assertRaisesRegex(ValueError, "not found"):
                voice.interpreter(str(self.root / "missing"))
