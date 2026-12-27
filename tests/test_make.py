"""mv make: script check, channel defaults, rebuilds and guards. Speech and rendering are replaced by stand-ins."""
import argparse
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills" / "mv-maker"
sys.path.insert(0, str(SKILL / "scripts"))
import make  # noqa: E402
import motion  # noqa: E402
import mv  # noqa: E402
import narration  # noqa: E402

NODES = [dict(icon="phone", label="App"), dict(icon="server", label="Server")]


def script(**top):
    return dict(title="How", style="tech-night", **top, scenes=[
        dict(kind="title", title="How?", tts="how does it work"),
        dict(kind="flow", title="Path", nodes=NODES, tts="the app asks the server",
             events=[{"at": "@asks", "send": [0, 1]}, {"at": "@server", "node": 1, "tag": "Busy"}])])


class MakeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.said, self.ran = [], []

    def write(self, data, name="script.yaml"):
        f = self.root / name
        f.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return f

    def speak(self, folder, _python, units, _force):
        """One second of silence per sentence, cached like the real worker."""
        folder.mkdir(parents=True, exist_ok=True)
        out = []
        for u in units:
            f = folder / (str(abs(hash((u["voice"], u["text"])))) + ".wav")
            if not f.is_file():
                self.said.append((u["voice"], u["text"]))
                with wave.open(str(f), "wb") as w:
                    w.setparams((1, 2, narration.RATE, 0, "NONE", ""))
                    w.writeframes(bytes(2 * narration.RATE))
            out.append(f)
        return out

    def run_make(self, config=None, project="edit", **options):
        a = dict(project=self.root / project, config=config, format=None, check=False, final=False, replace=False,
                 voice=None, tts_python=None, jobs=None)
        steps = {n: (lambda root, mode, n=n: self.ran.append((n, mode))) for n in ("review", "render", "proof", "beats", "srt", "qa")}
        with patch.object(narration, "clips", self.speak), patch.object(narration, "interpreter", lambda p: p), \
                patch.object(motion, "check", return_value=[]), contextlib.redirect_stdout(io.StringIO()) as out:
            make.run(argparse.Namespace(**{**a, **options}), steps)
        return out.getvalue()

    def test_preview_edit_and_final(self):
        f = self.write(script())
        with self.assertRaisesRegex(ValueError, "without --final"):
            self.run_make(f, final=True)
        self.run_make(f)
        self.assertEqual([n for n, _ in self.ran], ["review", "render", "proof", "beats", "srt", "qa"])
        self.assertEqual(len(self.said), 2)
        mv.Project(self.root / "edit").validate()
        (self.root / "edit" / "refs" / "mine.txt").write_text("keep", encoding="utf-8")

        data = script()
        data["scenes"][0]["tts"] = "so how does it work"
        self.write(data)
        with self.assertRaisesRegex(ValueError, "changed after the last preview"):
            self.run_make(final=True)
        self.run_make()
        self.assertEqual(len(self.said), 3)                      # only the changed sentence
        self.assertTrue((self.root / "edit/refs/mine.txt").is_file())
        mixes = [p for p in (self.root / "edit/audio/vieneu").iterdir() if p.name != "parts"]
        self.assertEqual(len(mixes), 1)
        self.ran.clear()
        self.run_make(final=True)
        self.assertEqual(self.ran, [("render", "final"), ("srt", "final"), ("qa", "final")])

    def test_hand_edits_and_foreign_folders_are_safe(self):
        f = self.write(script())
        self.run_make(f)
        board = self.root / "edit/storyboard.yaml"
        board.write_text(board.read_text(encoding="utf-8") + "# mine\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "edited by hand"):
            self.run_make()
        self.assertIn("# mine", board.read_text(encoding="utf-8"))
        self.run_make(replace=True)
        self.assertNotIn("# mine", board.read_text(encoding="utf-8"))
        self.assertEqual(len(list((self.root / "edit/build/make-backups").iterdir())), 1)
        (self.root / "other").mkdir()
        (self.root / "other/notes.txt").touch()
        with self.assertRaisesRegex(ValueError, "not made by mv make"):
            self.run_make(f, project="other")

    def test_all_problems_before_recording(self):
        data = script()
        data["scenes"][1]["events"][0]["at"] = "@sends"
        data["scenes"].append(dict(kind="steps", title="Do", items=["A", "B"], cues=["@one", "@two"], tts="one and three"))
        with self.assertRaises(ValueError) as caught:
            self.run_make(self.write(data))
        text = str(caught.exception)
        self.assertIn("2 problem(s)", text)
        self.assertIn("scene 2 (Path)", text)
        self.assertIn("scene 3 (Do)", text)
        self.assertEqual((self.said, self.ran), ([], []))
        self.assertFalse((self.root / "edit").exists())
        self.assertIn("script OK", self.run_make(self.write(script()), check=True))
        self.assertFalse((self.root / "edit").exists())

    def test_channel_defaults(self):
        channel = self.root / "channel"
        (channel / "cat").mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=20x40", "-frames:v", "1",
                        str(channel / "cat/wave.png")], check=True)
        (channel / "channel.yaml").write_text("voice: Mai\naspect: '9:16'\nhost: cat\nsfx: true\n", encoding="utf-8")
        data = script()
        data["scenes"][0]["pose"] = "wave"
        self.run_make(self.write(data), channel_folder=channel)
        sb = yaml.safe_load((self.root / "edit/storyboard.yaml").read_text(encoding="utf-8"))
        self.assertEqual((sb["format"], self.said[0][0], sb["soundtrack"]["sfx"]), ("9:16", "Mai", True))
        self.assertTrue((self.root / "edit/refs/host/wave.png").is_file())
        self.run_make(self.write(dict(data, aspect="16:9", voice="An")))    # the channel is remembered, the script wins
        sb = yaml.safe_load((self.root / "edit/storyboard.yaml").read_text(encoding="utf-8"))
        self.assertEqual((sb["format"], self.said[-1][0]), ("16:9", "An"))
        (channel / "channel.yaml").write_text("colour: red\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "allowed fields"):
            make.channel_defaults(channel)
        self.assertEqual(make.channel_defaults(self.root), {})

    @unittest.skipUnless(os.environ.get("MV_TEST_MOTION") == "1", "set MV_TEST_MOTION=1 for the browser test")
    def test_layout_check_names_every_scene(self):
        self.assertEqual(make.problems(self.write(script()))[0], [])
        data = script()
        data["scenes"][0]["title"] = "word " * 900
        data["scenes"][1]["nodes"] = [dict(NODES[0], label="W" * 60), NODES[1]]
        errors = make.problems(self.write(data))[0]
        self.assertEqual(len(errors), 2)
        self.assertIn("scene 1", errors[0])
        self.assertIn("WWW", errors[1])


if __name__ == "__main__":
    unittest.main()
