"""Disk accounting, scoped cache cleanup, runtime sharing and reversible demo packing."""
from argparse import Namespace
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/mv-maker/scripts"))
sys.path.insert(0, str(ROOT / "tools"))
import archive_demo_runs as archive  # noqa: E402
import mv  # noqa: E402
import narration  # noqa: E402
import runtime  # noqa: E402
import storage  # noqa: E402


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.project = self.root / "project"
        self.write("storyboard.yaml", b"shots: []")
        self.args = Namespace(project=self.project, mode="all", apply=False, json=True, path=self.root)

    def write(self, name, data=b"abc"):
        p = self.project / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def test_preview_apply_preserves_inputs_exports_and_nle(self):
        keep = [self.write(k) for k in (
            "sources/movie.mp4", "out/final.mp4", "out/nle/capcut/draft_content.json",
            "audio/vieneu/parts/clip.wav", "build/final/shots/000_M001.mp4", "build/proxy/shots/001_S02.mp4",
            "build/narration-backups/board.yaml", "build/final/motion/notes.mp4", "build/proxy/labels/user.txt")]
        files = [self.write(k) for k in ("build/proxy/blender/scene_1234567890abcdef.mkv",
                                        "build/final/motion/123456789012345678901234.mp4",
                                        "build/audiofeat/audio_123456abcdef_v2.npz")]
        storage.clean(self.args)
        self.assertTrue(all(p.is_file() for p in files))
        self.assertEqual(storage.report(self.project)["cache"], 9)
        self.args.mode = "proxy"
        self.args.apply = True
        storage.clean(self.args)
        self.assertFalse(files[0].exists())
        self.assertEqual(storage.report(self.project)["cache"], 6)
        self.args.mode = "all"
        storage.clean(self.args)
        storage.clean(self.args)
        self.assertTrue(all(p.read_bytes() == b"abc" for p in keep))
        self.assertEqual(storage.report(self.project)["cache"], 0)

    def test_summary_does_not_treat_cache_as_extra_storage(self):
        self.write("build/proxy/gen/dust_10x12.png")
        self.write("out/final.mp4", b"12345")
        with patch.object(storage, "usage", return_value=0), contextlib.redirect_stdout(io.StringIO()) as buf:
            storage.storage(self.args)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["bytes"], len(b"shots: []")+8)
        self.assertEqual(data["cache"], 3)
        self.assertEqual(data["entries"][0]["out"], 5)

    def test_fresh_clone_storage_is_read_only(self):
        self.args.path = None
        with patch.object(storage, "usage", return_value=0), patch("os.getcwd", return_value=str(self.root)), \
                contextlib.redirect_stdout(io.StringIO()) as buf:
            storage.storage(self.args)
        self.assertEqual(json.loads(buf.getvalue())["entries"], [])
        self.assertFalse((self.root / "projects").exists())

    def test_guard_no_board_or_hardlinks(self):
        self.args.project = self.root
        self.args.apply = True
        with self.assertRaises(ValueError):
            storage.clean(self.args)
        self.args.project = self.project
        f = self.write("build/proxy/gen/bokeh_60x60.png")
        os.link(f, self.root / "keep.png")
        storage.clean(self.args)
        self.assertTrue(f.exists())

    def test_cache_named_source_stays_protected(self):
        f = self.write("build/proxy/gen/dust_60x60.png")
        self.write("picks.yaml", b"pic: {path: build/proxy/gen/dust_60x60.png}")
        self.args.apply = True
        storage.clean(self.args)
        self.assertTrue(f.exists())
        self.assertEqual(storage.report(self.project)["cache"], 0)

    def test_skips_linked_subdirectory(self):
        original = self.write("sources/dust_10x12.png")
        link = self.project / "build/proxy/gen"
        link.parent.mkdir(parents=True)
        try:
            link.symlink_to(original.parent, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            import _winapi
            _winapi.CreateJunction(str(original.parent), str(link))
        self.args.apply = True
        storage.clean(self.args)
        self.assertTrue(original.exists())
        self.assertEqual(storage.report(self.project)["cache"], 0)

    def test_temporary_demo_never_replaces_existing_project(self):
        existing = self.write("demo-story/precious.txt")
        args = Namespace(temporary=True, name="story", dir=self.project, mode="proxy", force=True)
        work = []

        def build(a):
            work.append(Path(a.dir))
            self.assertFalse(a.force)
            (work[0] / "demo-story").mkdir()
            (work[0] / "demo-story/storyboard.yaml").write_text("shots: [{start: 0, end: 2}]", encoding="utf-8")

        with patch.object(mv, "_render_demos", side_effect=build), patch.object(mv, "_demo_frames") as frames:
            mv.cmd_demo(args)
            frames.assert_called_once()
        self.assertTrue(existing.exists())
        self.assertFalse(work[0].exists())

    def test_registered_runtime_reuses_tools_and_voice_without_install(self):
        settings = self.root / "settings"
        local = self.root / "copy"
        tool = self.write("tools/blender/" + ("blender.exe" if runtime.WIN else "blender"))
        tts = self.write("tts/python")
        self.write("runtime.json", json.dumps(dict(vieneu_python=str(tts))).encode())
        with patch.object(runtime, "SHARED_HOME", settings), patch.object(runtime, "SKILL_DIR", self.project), \
                patch.object(runtime, "RUNTIME_JSON", self.project / "runtime.json"), \
                patch.object(runtime, "probe_python", return_value={"mods": runtime.REQUIRED}), \
                patch.dict(os.environ, {}, clear=True):
            runtime.share_runtime()
            self.assertEqual(runtime.registered_python(), Path(sys.executable).absolute())
            with patch.object(runtime, "SKILL_DIR", local), patch.object(runtime, "RUNTIME_JSON", local / "runtime.json"):
                runtime.apply_runtime_env()
                self.assertEqual(os.environ["MV_BLENDER"], str(tool))
                self.assertEqual(narration.interpreter(), tts)
                os.environ["MV_BLENDER"] = "override"
                runtime.apply_runtime_env()
                self.assertEqual(os.environ["MV_BLENDER"], "override")

    def test_registered_venv_protected(self):
        exe = self.write(".venv/bin/python")
        with patch.object(runtime, "SKILL_DIR", self.project), patch.object(runtime, "registered_python", return_value=exe):
            with self.assertRaisesRegex(RuntimeError, "shared across"):
                runtime.remove_local_venv()
            self.assertTrue(exe.is_file())

    def test_verified_archive_and_restore(self):
        runs = [self.project / "a", self.project / "b"]
        for prefix in ("", "a/", "b/"):
            self.write(prefix + "demo-test/storyboard.yaml", b"shots: []")
            self.write(prefix + "demo-test/audio/song.mp3")
        (runs[0] / "demo-test/build/empty").mkdir(parents=True)
        outside = self.write("a/review.html")
        target = self.root / "archive.zip"
        archive.pack(self.project, runs, target)
        changed = self.write("b/demo-test/audio/song.mp3", b"edited")
        with self.assertRaises(ValueError):
            archive.compact_verified(self.project, runs, target)
        self.assertTrue((runs[0] / "demo-test/audio/song.mp3").exists())
        changed.write_bytes(b"abc")
        archive.compact_verified(self.project, runs, target)
        self.assertFalse((runs[0] / "demo-test").exists())
        self.assertTrue(outside.exists())
        self.assertTrue((self.project / "demo-test/audio/song.mp3").exists())
        restored = self.root / "restored"
        index = archive.verify(target, restored)
        self.assertEqual(len(index), 4)
        self.assertEqual(len(set(index.values())), 2)
        self.assertEqual((restored / "b/demo-test/audio/song.mp3").read_bytes(), b"abc")
        with self.assertRaises(FileExistsError):
            archive.verify(target, restored)
