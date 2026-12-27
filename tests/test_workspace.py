import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "skills/mv-maker/scripts/mv.py"


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name).resolve()
        self.root = self.cwd / "Video Studio"
        self.channel = self.root / "channels/rooms"
        self.topic = self.channel / "topics/district-a"
        self.project = self.topic / "episodes/001-flat"

    def cli(self, *args, ok=True, root=True):
        env = dict(os.environ)
        env["MV_MAKER_HOME"] = str(self.cwd / "settings")
        env.pop("MV_WORKSPACE", None)
        env["HOME"] = env["USERPROFILE"] = str(self.cwd / "home")
        if root:
            env["MV_WORKSPACE"] = str(self.root)
        result = subprocess.run([sys.executable, str(CLI), *args], cwd=self.cwd, env=env,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout.splitlines()

    def test_setup_and_list(self):
        self.assertEqual(self.cli("channel", "list"), [])
        self.assertFalse(self.root.exists())
        self.cli("channel", "new", "rooms")
        self.assertTrue((self.root / "shared").is_dir())
        self.assertTrue((self.channel / "assets").is_dir())
        self.cli("topic", "new", "rooms", "district-a")
        self.assertTrue((self.topic / "episodes").is_dir())
        self.assertEqual(self.cli("channel", "list"), [str(self.channel)])
        self.assertEqual(self.cli("topic", "list", "rooms"), [str(self.topic)])
        self.assertEqual(self.cli("episode", "list", "rooms"), [])

    def test_nested_episode_and_repeat(self):
        ids = ("rooms", "district-a", "001-flat")
        self.cli("episode", "new", *ids)
        self.assertEqual(self.cli("episode", "path", *ids), [str(self.project)])
        self.assertTrue((self.project / "exports").is_dir())
        self.assertTrue((self.project / "audio").is_dir())
        self.cli("status", str(self.project))
        index = self.channel / "index.md"
        content = index.read_text(encoding="utf-8")
        self.assertEqual(content.count("](topics/district-a/episodes/001-flat/)"), 1)
        index.write_text(content.replace("Draft", "Approved"), encoding="utf-8")
        notes = [self.channel / "CHANNEL.md", self.topic / "TOPIC.md",
                 self.project / "brief.md", self.project / "storyboard.yaml"]
        for p in notes:
            p.write_text("custom", encoding="utf-8")
        before = index.read_bytes()
        self.cli("episode", "new", *ids)
        self.assertEqual(index.read_bytes(), before)
        for p in notes:
            self.assertEqual(p.read_text(encoding="utf-8"), "custom")

    def test_single_series_and_filter(self):
        self.cli("episode", "new", "rooms", "intro")
        self.cli("episode", "new", "rooms", "district-a", "001-flat")
        intro = str(self.channel / "episodes/intro")
        self.assertEqual(self.cli("episode", "path", "rooms", "intro"), [intro])
        self.assertEqual(self.cli("episode", "list", "rooms"), [intro, str(self.project)])
        self.assertEqual(self.cli("episode", "list", "rooms", "district-a"), [str(self.project)])

    def test_root_precedence(self):
        self.cli("channel", "new", "rooms", root=False)
        expected = self.cwd / "home/Video Studio/channels/rooms"
        self.assertTrue(expected.is_dir())
        self.assertFalse((self.cwd / "projects").exists())
        self.assertEqual(self.cli("channel", "list", root=False), [str(expected)])
        self.cli("channel", "new", "legacy", "--root", "projects")
        self.assertTrue((self.cwd / "projects/channels/legacy").is_dir())
        self.cli("topic", "new", "rooms", "district-a", "--root", "custom")
        self.assertTrue((self.cwd / "custom/channels/rooms/topics/district-a/TOPIC.md").is_file())
        self.assertFalse(self.root.exists())

    def test_reject_bad_names_and_partial_projects(self):
        for name in ("../other", "a/b", "con", "a\\b"):
            self.cli("topic", "new", "rooms", name, ok=False)
        self.cli("episode", "path", "rooms", "missing", ok=False)
        self.assertFalse(self.root.exists())
        self.project.mkdir(parents=True)
        brief = self.project / "brief.md"
        brief.write_text("preserve me", encoding="utf-8")
        self.cli("episode", "new", "rooms", "district-a", "001-flat", ok=False)
        self.assertEqual(brief.read_text(encoding="utf-8"), "preserve me")
        self.assertFalse((self.project / "storyboard.yaml").exists())

    def test_fresh_sessions_and_overrides(self):
        self.assertIn("(default)", self.cli("workspace", "show", root=False)[0])
        self.assertFalse((self.cwd / "settings").exists())
        saved = self.cwd / "My videos"
        self.cli("workspace", "set", "My videos", root=False)
        self.assertEqual(self.cli("workspace", "path", "film", root=False), [str(saved / "projects/film")])
        self.assertFalse((saved / "projects").exists())
        self.cli("channel", "new", "tech", root=False)
        self.assertEqual(self.cli("channel", "list", root=False), [str(saved / "channels/tech")])
        self.assertEqual(self.cli("channel", "list"), [])
        self.assertEqual(self.cli("channel", "list", "--root", str(saved)), [str(saved / "channels/tech")])
        (self.cwd / "bad").touch()
        self.cli("workspace", "set", "bad", root=False, ok=False)
        self.assertIn("(saved)", self.cli("workspace", "show", root=False)[0])

    def test_motion_check_create_resume(self):
        config = CLI.parents[1] / "examples/explain/transformer.yaml"
        args = ("episode", "explain", "rooms", "district-a", "001-flat", str(config), "--format", "9:16")
        plan = self.cli(*args, "--check")
        self.assertIn("9:16", plan[0])
        self.assertIn("explainer:llm-transformer-3d adapt", plan[2])
        self.assertFalse(self.root.exists())
        self.cli(*args, "--style", "explainer:typo", "--check", ok=False)
        self.assertFalse(self.root.exists())
        self.cli(*args)
        status = "\n".join(self.cli("status", str(self.project)))
        self.assertIn("llm-transformer-3d/original", status)
        self.assertNotIn("mv analyze", status)
        self.assertIn("001-flat", (self.channel / "index.md").read_text(encoding="utf-8"))
        self.cli(*args, ok=False)

    def test_alias_warning_and_unsupported_controls(self):
        source = self.cwd / "scene.yaml"
        source.write_text("scenes: [{style: llm-transformer-3d, title: Test}]", encoding="utf-8")
        args = ("explain", "project", str(source), "--check")
        self.assertIn("Use explainer:llm-transformer-3d", self.cli(*args)[0])
        source.write_text("scenes: [{style: neural-3d, mode: original}]", encoding="utf-8")
        self.cli(*args, ok=False)
        self.assertFalse((self.cwd / "project").exists())

    def test_redirected_channel(self):
        self.channel.parent.mkdir(parents=True)
        target = self.cwd / "outside"
        target.mkdir()
        try:
            self.channel.symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        self.cli("episode", "new", "rooms", "intro", ok=False)
        self.assertEqual(list(target.iterdir()), [])
