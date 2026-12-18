"""nle.py: the edit as FCP7 XML / EDL / CapCut draft. A synthetic project made with FFmpeg only."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import mv  # noqa: E402
import nle  # noqa: E402

FPS = 30


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


STORYBOARD = """title: nle test
slug: nletest
audio: audio/song.wav
song_start: 1.5
format: "16:9"
fps: 30
cut_lead: 1f
sources:
  clip: {path: sources/clip.mp4}
  pic: {path: sources/pic.png}
  short: {path: sources/short.mp4}
shots:
  - {id: S01, start: 0, end: 1.234, layers: [{src: clip, in: 2}]}
  - {id: S02, start: 1.234, end: 2.5, layers: [{src: pic}], transition: "fade:0.3"}
  - {id: S03, start: 2.5, end: 3.75, layers: [{src: clip, in: 10, speed: 0.5}]}
  - {id: S04, start: 3.75, end: 5, layers: [{src: short, in: 0.5}]}
  - {id: S05, start: 5, end: 6.1, layers: [{src: clip, in: 20}]}
"""


class NleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="mv_nle_"))
        root = cls.tmp / "proj"
        (root / "sources").mkdir(parents=True)
        (root / "audio").mkdir()
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=30", "-pix_fmt", "yuv420p", str(root / "sources" / "clip.mp4"))
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=1", "-pix_fmt", "yuv420p", str(root / "sources" / "short.mp4"))
        ff("-f", "lavfi", "-i", "color=c=red:s=640x360", "-frames:v", "1", str(root / "sources" / "pic.png"))
        ff("-f", "lavfi", "-i", "sine=f=440:d=12", str(root / "audio" / "song.wav"))
        (root / "storyboard.yaml").write_text(STORYBOARD, encoding="utf-8")
        cls.root = root

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def timeline(self, shot_file: bool = False):
        p = mv.Project(str(self.root))
        if shot_file:                                    # a built shot file stands in for S03 (speed 0.5)
            d = p.build / "final" / "shots"
            d.mkdir(parents=True, exist_ok=True)
            ff("-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=1.6", "-pix_fmt", "yuv420p", str(d / "002_S03.mp4"))
        lead = p.apply_cut_lead(FPS)
        self.assertAlmostEqual(lead, 1 / FPS)
        return nle.build(p, FPS, 1920, 1080, mv.tsec, mv.parse_transition, mv.IMAGE_EXT, "nletest")

    def test_frames_and_in_points(self):
        tl = self.timeline()
        self.assertEqual(tl.frames, round(6.1 * FPS))
        by = {c.shot: c for c in tl.clips}
        # boundaries rounded once, cut_lead moves each cut one frame early, the first start and last end stay
        self.assertEqual((by["S01"].start, by["S01"].end), (0, round((1.234 - 1 / FPS) * FPS)))
        self.assertEqual(by["S01"].src_in, 2 * FPS)
        self.assertEqual(by["S05"].end, tl.frames)
        self.assertEqual(by["S02"].media.kind, "image")
        self.assertTrue(by["S01"].reframed is False and by["S02"].reframed is False)
        # speed 0.5 with no shot file: an empty slot + marker; the 1 s clip cannot hold 1.25 s from 0.5 s: empty too
        self.assertNotIn("S03", by)
        self.assertNotIn("S04", by)
        self.assertEqual(len([m for m in tl.markers if ": empty - " in m[1]]), 2)
        self.assertTrue(any(m[1].startswith("transition fade:0.3") and m[0] == by["S02"].end for m in tl.markers))
        # the song from song_start + the first shot, as long as the edit
        self.assertEqual((tl.audio.src_in, tl.audio.frames), (round(1.5 * FPS), tl.frames))

    def test_shot_file_fallback(self):
        tl = self.timeline(shot_file=True)
        s3 = next(c for c in tl.clips if c.shot == "S03")
        self.assertTrue(s3.rendered)
        self.assertEqual(s3.src_in, 0)
        shutil.rmtree(self.root / "build", ignore_errors=True)

    def test_fcp7_xml(self):
        tl = self.timeline()
        x = ET.fromstring(nle.fcp7_xml(tl).split("\n", 2)[2])
        seq = x.find("sequence")
        self.assertEqual(int(seq.findtext("duration")), tl.frames)
        items = seq.findall("./media/video/track/clipitem")
        self.assertEqual(len(items), len(tl.clips))
        defined = [f.get("id") for f in x.iter("file") if f.find("pathurl") is not None]
        self.assertEqual(len(defined), len(set(defined)))   # each file defined once, then referenced
        self.assertEqual(len(defined), 3)                  # clip, pic, song
        for ci in items:
            st, en, i, o = (int(ci.findtext(k)) for k in ("start", "end", "in", "out"))
            self.assertEqual(o - i, en - st)
        self.assertTrue(x.find(".//pathurl").text.startswith("file://localhost/"))
        self.assertEqual(len(seq.findall("marker")), len(tl.markers))

    def test_rates(self):
        for fps, want in ((23.976, ("24", "TRUE")), (24, ("24", "FALSE")), (29.97, ("30", "TRUE")), (25, ("25", "FALSE"))):
            r = ET.Element("x")
            nle._rate(r, fps)
            self.assertEqual((r.findtext("rate/timebase"), r.findtext("rate/ntsc")), want)

    def test_edl(self):
        tl = self.timeline()
        e = nle.edl(tl)
        self.assertIn("FCM: NON-DROP FRAME", e)
        first = next(ln for ln in e.splitlines() if ln.startswith("001"))
        c0 = tl.clips[0]
        self.assertTrue(first.endswith(f"{nle._tc(c0.src_in, FPS)} {nle._tc(c0.src_in + c0.frames, FPS)} "
                                       f"{nle._tc(0, FPS)} {nle._tc(c0.end, FPS)}"))
        self.assertEqual(first[:10], "001  AX   ")
        self.assertEqual(nle._tc(3725 * FPS + 7, FPS), "01:02:05:07")
        self.assertIn("* FROM CLIP NAME: clip.mp4", e)
        self.assertEqual(sum(1 for ln in e.splitlines() if ln[:3].isdigit()), len(tl.clips) + 1)

    def test_capcut(self):
        tl = self.timeline()
        d, m = nle.capcut(tl, self.tmp / "draft")
        ids = {x["id"] for v in d["materials"].values() if isinstance(v, list) for x in v if isinstance(x, dict)}
        for t in d["tracks"]:
            for s in t["segments"]:
                self.assertTrue({s["material_id"], *s["extra_material_refs"]} <= ids)
        vt, at = d["tracks"]
        self.assertEqual((vt["type"], at["type"]), ("video", "audio"))
        segs = vt["segments"]
        c0 = tl.clips[0]
        self.assertEqual(segs[0]["source_timerange"]["start"], round(c0.src_in * 1e6 / FPS))
        self.assertEqual(segs[0]["target_timerange"]["duration"], round(c0.frames * 1e6 / FPS))
        self.assertEqual(d["duration"], round(tl.frames * 1e6 / FPS))
        self.assertEqual({v["type"] for v in d["materials"]["videos"]}, {"video", "photo"})
        self.assertEqual(at["segments"][0]["source_timerange"]["start"], round(1.5 * 1e6))
        self.assertEqual((d["canvas_config"]["width"], d["canvas_config"]["height"]), (1920, 1080))
        self.assertEqual(m["draft_name"], "draft")
        blob = json.dumps(d)
        self.assertNotIn(str(Path.home()), blob)           # only the media paths of this project

    def test_install_never_touches_other_drafts(self):
        tl = self.timeline()
        root = self.tmp / "com.lveditor.draft"
        (root / "mine").mkdir(parents=True)
        (root / "mine" / "draft_content.json").write_text("{}", encoding="utf-8")
        idx = {"all_draft_store": [{"draft_name": "mine", "draft_fold_path": "x", "tm_duration": 1,
                                   "tm_draft_cloud_entry_id": 77, "cloud_draft_sync": True}], "draft_ids": 1,
               "root_path": root.as_posix()}
        (root / "root_meta_info.json").write_text(json.dumps(idx), encoding="utf-8")
        src = nle.write_capcut(tl, self.tmp / "out" / "nletest")
        a = nle.install_capcut(src, root)
        b = nle.install_capcut(src, root)
        self.assertEqual((a.name, b.name), ("nletest", "nletest (2)"))
        self.assertEqual((root / "mine" / "draft_content.json").read_text(encoding="utf-8"), "{}")
        r = json.loads((root / "root_meta_info.json").read_text(encoding="utf-8"))
        self.assertEqual([e["draft_name"] for e in r["all_draft_store"]], ["nletest (2)", "nletest", "mine"])
        self.assertEqual(r["draft_ids"], 3)
        new = r["all_draft_store"][0]                      # no cloud link copied from the user's draft
        self.assertEqual((new["tm_draft_cloud_entry_id"], new["cloud_draft_sync"]), (0, False))
        bak = json.loads((root / "root_meta_info.json.mv-maker.bak").read_text(encoding="utf-8"))
        self.assertEqual(bak, idx)                         # the first backup is the untouched index
        meta = json.loads((b / "draft_meta_info.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["draft_fold_path"], b.as_posix())


if __name__ == "__main__":
    unittest.main()
