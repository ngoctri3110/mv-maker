import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/mv-maker/scripts"))
import dossier as ds


class DossierTest(unittest.TestCase):
    def test_matching(self):
        index = {"general": {"tags": ["job"]}, "specific": {"tags": ["first job"]}}
        self.assertEqual(ds.index_match("FIRST job", index), "specific")
        with self.assertRaises(ValueError):
            ds.index_match("unrelated", index)

    def test_starter_preserves_manual_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            shots = [dict(start=0, end=3, lyric="An example of a short phrase with eight words")]
            ds.starter(p, p/"input.mp4", shots, 4)
            file = p/"dossier.yaml"
            plan = yaml.safe_load(file.read_text(encoding="utf8"))
            self.assertEqual(plan["cuts"][0]["in"],4)
            self.assertEqual(len(plan["cuts"][0]["cues"]),2)
            file.write_text("edited",encoding="utf8")
            ds.starter(p,p/"input.mp4",shots,0)
            self.assertEqual(file.read_text(encoding="utf8"),"edited")
            with self.assertRaises(ValueError):
                ds.asset(p,Path(__file__))

    def test_subtitles_across_cuts(self):
        c = {"text":["one","two"]}
        rows = [(None,c,0,21),(None,c,21,50)]
        self.assertEqual(ds.subtitles(rows),["1\n00:00:00,000 --> 00:00:02,000\none\ntwo"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_offline_render(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def ff(*args):
                subprocess.run(["ffmpeg","-loglevel","error",*args],cwd=root,check=True)
            ff("-f","lavfi","-i","testsrc2=s=320x180:r=25:d=2","-f","lavfi","-i",
               "sine=d=2","-c:v","libx264","-c:a","aac","source.mp4")
            ff("-f","lavfi","-i","color=white:s=300x140","-frames:v","1","paper.png")
            (root/"paper.source.json").write_text(json.dumps(dict(
                lines=[[8,21,140,20]],quote="Test",url="https://example.org/")),encoding="utf8")
            plan = dict(slug="demo",video="source.mp4",
                documents={"article":dict(label="Demo",image="paper.png",tags=["example"])},
                broll={"scene":dict(path="source.mp4",tags=["example"])},
                cuts=[dict(speaker="Speaker",duration=1.2,cues=[
                    dict(at=0,view="close",text=["an","example"],broll="auto"),
                    dict(at=.4,view="paper",doc="auto",text=["an","example"]),
                    dict(at=.8,view="split",focus=[.25,.75],text=["one","two"])])])
            f = root/"dossier.yaml"
            f.write_text(yaml.safe_dump(plan),encoding="utf8")
            ds.command(SimpleNamespace(project=folder,plan=None,check=False,mode="proxy",sheet=False,force=False))
            target = root/"out/demo_proxy.mp4"
            info = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                "stream=codec_type,duration","-of","json",str(target)]))
            self.assertEqual({s["codec_type"] for s in info["streams"]},{"audio","video"})
            for stream in info["streams"]:
                self.assertAlmostEqual(float(stream["duration"]),1.2,delta=.05)
            plan["cuts"][0]["cues"][2]["at"] = .4
            f.write_text(yaml.safe_dump(plan),encoding="utf8")
            with self.assertRaises(ValueError):
                ds.load(root,f)
