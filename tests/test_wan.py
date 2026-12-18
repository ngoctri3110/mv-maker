import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"))
import mv
import wan


class WanTests(unittest.TestCase):
    def test_prompt_only_and_image_workflow_use_the_same_timeline_dimensions(self):
        source = wan.Source.parse("lake", {"prompt": "Ripples", "frames": 17}, Path("."), "16:9")
        text = wan.workflow(source, None, "test/clip")
        image = wan.workflow(source, "test.png", "test/clip")
        self.assertEqual((source.width, source.height), (576, 320))
        self.assertEqual(text["7"]["inputs"]["length"], 17)
        self.assertNotIn("start_image", text["7"]["inputs"])
        self.assertEqual(image["7"]["inputs"]["start_image"], ["12", 0])
        self.assertEqual(image["12"]["inputs"]["image"], "test.png")
        self.assertEqual(image["11"]["inputs"]["codec"], "h264")

    def test_project_uses_generated_video_without_rewriting_storyboard_or_using_seed_as_footage(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sources = root / "sources"
            sources.mkdir()
            (sources / "lake.jpg").touch()
            storyboard = root / "storyboard.yaml"
            storyboard.write_text(yaml.safe_dump({
                "sources": {"lake": {"wan": {"prompt": "Ripples", "image": "sources/lake.jpg"}}},
                "shots": [{"start": 0, "end": 2, "layers": [{"src": "lake"}]}],
            }), encoding="utf-8")
            original = storyboard.read_bytes()
            project = mv.Project(root)
            self.assertEqual(project.pending_wan(), ["lake"])
            with self.assertRaisesRegex(SystemExit, "Wan clips missing"):
                mv.Renderer(project, "final", "libx264", 1, False)
            generated = sources / "lake.mp4"
            generated.touch()
            # Windows runners may use an 8.3 alias for the temporary directory.
            self.assertEqual(project.source_file("lake"), generated.resolve())
            self.assertEqual(project.pending_wan(), [])
            self.assertEqual(storyboard.read_bytes(), original)

    def test_download_publishes_complete_video_but_keeps_existing_clip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            destination = root / "lake.mp4"
            source = wan.Source.parse("lake", {"prompt": "Ripples"}, root, "9:16")
            backend = wan.Comfy(wan.DEFAULT_URL)
            probe = lambda file: (320, 576) if file.read_bytes() == b"new clip" else (1, 1)
            with patch.object(backend, "open", side_effect=lambda *args, **kw: io.BytesIO(b"new clip")):
                destination.write_bytes(b"existing")
                with self.assertRaisesRegex(RuntimeError, "Source already exists and was kept"):
                    backend.download({"filename": "test.mp4"}, source, destination, probe)
                self.assertEqual(destination.read_bytes(), b"existing")
                destination.unlink()
                backend.download({"filename": "test.mp4"}, source, destination, probe)
            self.assertEqual(destination.read_bytes(), b"new clip")
            self.assertEqual(list(root.iterdir()), [destination])
