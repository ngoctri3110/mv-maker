"""Exercise the reusable renderer without any personal listings or online map requests."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "rental-video"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make = load("rental_make", "make.py")
area = load("rental_area", "scripts/area3d.py")
city = load("rental_city", "scripts/city3d.py")


class StudioTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.channel = self.root / "Video Studio/channels/demo"
        self.episode = self.channel / "topics/one/episodes/test"
        self.episode.mkdir(parents=True)
        self.episode.joinpath("listing.json").write_text("{}", encoding="utf-8")
        self.lst = make.L(str(self.episode))

    def test_public_tree_has_no_user_listings(self):
        if not (ROOT.parent / ".git").exists():
            self.skipTest("source archive without Git metadata")
        # Windows Python can omit empty values from Git's numbered environment pairs.
        env = os.environ.copy()
        if os.name == "nt":
            for i in range(int(env.get("GIT_CONFIG_COUNT", 0))):
                env.setdefault(f"GIT_CONFIG_VALUE_{i}", "")
        files = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "listings/", "channels/", "assets/audio/",
             ":(glob)**/listing.json"], cwd=ROOT, env=env)
        self.assertFalse(files, "Private listing data must stay in Video Studio")

    def test_new_from_clean_install_and_existing_episode(self):
        renderer = self.root / "renderer"
        renderer.mkdir()
        for name in ("listing-template.json", "make.py"):
            shutil.copyfile(ROOT / name, renderer / name)
        for target in (self.episode.parent / "new", self.channel / "episodes/new"):
            cmd = [sys.executable, str(renderer / "make.py"), "new", str(target)]
            subprocess.run(cmd, cwd=self.root, check=True, capture_output=True)
            listing = make.L(str(target))
            self.assertEqual(listing.slug, "new")
            self.assertEqual(listing.audio_assets, self.channel / "assets/audio")
            self.assertEqual(listing.data()["place"]["pin"], "TODO")
            self.assertTrue(listing.img.is_dir())
            listing.save({"keep": True})
            self.assertNotEqual(subprocess.run(cmd, cwd=self.root, capture_output=True).returncode, 0)
            self.assertEqual(listing.data(), {"keep": True})
        self.assertFalse((renderer / "listings").exists())

    def test_legacy_and_invalid_slug(self):
        with patch.object(make, "ROOT", self.root), patch.object(sys, "argv", ["make.py", "new"]):
            self.assertEqual(make.L("example").dir, self.root / "listings/example")
            self.assertEqual(make.L("example").audio_assets, self.root / "assets/audio")
            for slug in ("../private", "..", "a/b", "."):
                with self.assertRaises(SystemExit):
                    make.L(slug)

    def test_voice_settings(self):
        config = self.root / "resources.json"
        config.write_text(json.dumps({"vieneu_python": sys.executable}), encoding="utf-8")
        with patch.object(make, "ROOT", self.root / "renderer"), patch.dict(
                os.environ, {"MV_MAKER_HOME": str(self.root), "VIENEU_PY": ""}):
            self.assertEqual(make.voice_python(), Path(sys.executable))
            os.environ["VIENEU_PY"] = "custom-python"
            self.assertEqual(make.voice_python(), Path("custom-python"))

    def test_cached_clip_and_fallback(self):
        self.lst.public.mkdir(parents=True)
        scene = {"kind": "area3d"}
        def prepare(*args, out, **kwargs):
            out.mkdir(exist_ok=True)
            (out / "index.html").write_text("template", encoding="utf-8")
        def render(out, dest, ffmpeg, strict):
            self.assertTrue(strict)
            dest.touch()
        with patch.dict(sys.modules, {"area3d": area, "city3d": city}), patch.object(
                make, "ROOT", self.root / "renderer"), patch.object(area, "prepare", prepare), patch.object(
                area, "render", side_effect=render) as renderer, patch.object(sys, "path", sys.path.copy()):
            for _ in range(2):
                make.clip3d(self.lst, {}, {}, 0, scene, 4)
            renderer.assert_called_once()
            self.assertTrue((self.lst.public / "clip1.mp4").is_file())

    def test_rejects_blank_video(self):
        output = self.root / "blank.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=black:s=64x64:r=30:d=0.2", str(output)], check=True)
        self.assertEqual(area.frame_spikes(output, "ffmpeg"), (list(range(6)), 6))

    def test_synthetic_maps(self):
        self.lst.build.mkdir()
        data = {"place": {"pin": [10.79, 106.68], "pinLabel": "Demo"}, "sections": [],
                "city": {"from": {"at": [10.8, 106.7]}, "dests": [
                    {"title": "Test", "model": "office", "at": [10.8, 106.69]}]}}
        points = [[-300, -300], [300, -300], [300, 300], [-300, 300]]
        sample = {"pois": [{"icon": "park", "label": "Park", "km": 0.4, "p": [300, 300]}],
                  "roads": [], "water": [], "street": [], "wards": [{"gv": True, "rings": [points]}]}
        errors = []
        area_dir, _ = area.prepare(self.lst, data, sample, errors, inline=4)
        self.assertFalse((area_dir / "assets/music.wav").exists())
        cases = [("area3d", area_dir)]
        with patch.object(city, "road_km", return_value=3):
            for mode in ("far", "near"):
                folder, show = city.prepare(self.lst, data, {"mode": mode}, {}, 5,
                                            self.lst.build / mode, errors)
                self.assertEqual(show["mode"], mode)
                cases.append(("city3d", folder))
        self.assertEqual(errors, [])
        if os.environ.get("MV_TEST_MOTION") != "1":
            return
        import cv2
        for kind, folder in cases:
            # Sample a short interval. The browser must ignore the user directory's HTML.
            (folder / "index.html").write_text("invalid", encoding="utf-8")
            path = folder / "assets/show.js"
            show = json.loads(path.read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
            show["dur"] = 0.2
            path.write_text("window.SHOW = " + json.dumps(show) + ";", encoding="utf-8")
            output = folder / "clip.mp4"
            subprocess.run(["node", str(ROOT / "scripts/inline.mjs"), kind, str(folder),
                            str(output), "ffmpeg"], check=True, timeout=120)
            self.assertEqual(area.frame_spikes(output, "ffmpeg"), ([], 6))
            video = cv2.VideoCapture(str(output))
            try:
                ok, frame = video.read()
                self.assertTrue(ok)
                self.assertEqual(frame.shape[:2], (1920, 1080))
                self.assertGreater(frame.std(), 5)
            finally:
                video.release()