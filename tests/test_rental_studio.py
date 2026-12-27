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
import wave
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

    def test_renderer_lookup_ignores_unrelated_working_directory(self):
        script = ROOT.parent / "skills/mv-maker/scripts/rental.py"
        copy = self.root / "copy/scripts/rental.py"
        copy.parent.mkdir(parents=True)
        shutil.copyfile(script, copy)
        env = os.environ.copy()
        env.pop("MV_RENTAL_DIR", None)

        def check(path):
            return subprocess.run([sys.executable, str(path)], cwd=ROOT, env=env,
                                  capture_output=True, text=True)

        self.assertIn(str(ROOT), check(script).stdout)
        self.assertIn("Planning only", check(copy).stderr)
        env["MV_RENTAL_DIR"] = "."
        self.assertNotEqual(check(copy).returncode, 0)
        env["MV_RENTAL_DIR"] = str(ROOT)
        self.assertIn(str(ROOT), check(copy).stdout)

    def test_photo_only_build_ignores_stale_map_and_needs_no_pin(self):
        line = {"text": "Interior"}
        data = {"voice": "demo", "sections": [
            {"kind": "photo", "photo": "room.jpg", "lines": [line]}]}
        self.lst.save(data)
        for folder in (self.lst.img, self.lst.voice, self.lst.audio_assets):
            folder.mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=64x64",
                        "-frames:v", "1", str(self.lst.img / "room.jpg")], check=True)
        voice = self.lst.voice / make.voice_name(0, line, data["voice"])
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1",
                        str(voice)], check=True)
        shutil.copyfile(voice, self.lst.audio_assets / "music.wav")
        self.lst.osm.write_text("stale cache", encoding="utf-8")
        make.cmd_build(self.lst)
        props = json.loads(self.lst.props.read_text(encoding="utf-8"))
        self.assertIsNone(props["map"])
        self.assertEqual(props["cams"], [])
        self.assertEqual(props["sections"][0]["photo"], "room.jpg")
        data["sections"].append({"kind": "location", "lines": [line]})
        self.lst.save(data)
        with self.assertRaises(SystemExit):
            make.cmd_build(self.lst)

    def test_opening_orbit_keeps_requested_stops_and_duration(self):
        data = {"place": {"pinLabel": "Demo"}, "sections": [],
                "area3d": {"openingOrbit": True, "floors": 5}}
        sample = {"roads": [], "water": [], "street": [], "wards": [], "pois": [
            {"icon": icon, "label": icon, "km": 0.6, "p": pos}
            for icon, pos in zip(("school", "market", "supermarket"),
                                 ([600, 100], [-400, 500], [-100, -600]))]}
        errors = []
        _, show = area.prepare(self.lst, data, sample, errors, inline=10)
        self.assertEqual(errors, [])
        self.assertEqual(show["dur"], 10)
        self.assertEqual({s["model"] for s in show["stops"]}, {"school", "market", "supermarket"})
        keys = show["keys"]
        self.assertTrue(all(a["t"] < b["t"] for a, b in zip(keys, keys[1:])))
        opening = [k for k in keys if k["t"] <= show["stops"][0]["route"][0]]
        self.assertLess(opening[0]["pos"][0], 0)
        self.assertGreater(opening[-1]["pos"][0], 0)
        self.assertTrue(all(k["tgt"] == opening[0]["tgt"] for k in opening))
        del data["area3d"]["openingOrbit"]
        _, original = area.prepare(self.lst, data, sample, errors, inline=10)
        self.assertGreater(original["home"]["arrive"], 0)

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

    def test_cast_voices_and_take_choice(self):
        d = {"cast": {"A": {"voice": "v1", "tone": "purple", "pitch": 1, "tempo": 1.2, "actedTempo": 1.1}}, "sections": [
            {"lines": [{"who": "A"}, {"who": "A", "emotion": "angry"}, {"who": "A", "voice": "own", "tempo": 1.0}, {"who": "B"}]}]}
        plain, acted, own, other = make.cast_voices(d)["sections"][0]["lines"]
        self.assertEqual((plain["voice"], plain["whoTone"], plain["pitch"], plain["tempo"]), ("v1", "purple", 1, 1.2))
        self.assertEqual(acted["tempo"], 1.1)
        self.assertEqual((own["voice"], own["tempo"]), ("own", 1.0))
        self.assertEqual(other, {"who": "B"})
        # an unclear take never wins, however lively it is
        self.assertEqual(make.pick_take([{"score": 1.0, "spread": 9}, {"score": 0.98, "spread": 13}, {"score": 0.7, "spread": 20}]), 1)

    def test_drama_template_builds_when_filled(self):
        self.lst.json.unlink()
        with patch.object(sys, "argv", ["make.py", "new"]):
            make.cmd_new(self.lst, "drama")
        with self.assertRaises(SystemExit):
            make.cmd_build(self.lst)  # still full of TODO
        d = json.loads(self.lst.json.read_text(encoding="utf-8"))

        def fill(x, key=""):
            if isinstance(x, dict):
                return {k: fill(v, k) for k, v in x.items()}
            if isinstance(x, list):
                return [fill(v) for v in x]
            if isinstance(x, str) and "TODO" in x:
                return {"at": 0.5, "warm": 0.5, "photo": "1.jpg"}.get(key, "Thử")
            return x

        d = fill(d)
        self.lst.save(d)
        self.lst.img.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=1500x2000", "-frames:v", "1",
                        str(self.lst.img / "1.jpg")], check=True)
        self.lst.voice.mkdir(parents=True)
        lines = make.all_lines(self.lst.data())
        for i, ln in enumerate(lines):
            with wave.open(str(self.lst.voice / make.voice_name(i, ln, d["voice"])), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(bytes(2 * 24000))
        self.lst.audio_assets.mkdir(parents=True, exist_ok=True)
        for name in ("click.wav", "ding.wav", "music.wav", "pop.wav", "whoosh.wav"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=0.2",
                            str(self.lst.audio_assets / name)], check=True)
        make.cmd_build(self.lst)
        out = json.loads(self.lst.props.read_text(encoding="utf-8"))["lines"]
        self.assertEqual(len(out), len(lines))
        for a, b in zip(out, out[1:]):
            gap = b["from"] - a["from"] - a["dur"]
            if a.get("overlap"):
                self.assertEqual(gap, -a["overlap"])  # the next speaker cuts in
            if a.get("pause"):
                self.assertGreaterEqual(gap, round(30 * a["pause"]))  # the silent beat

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
