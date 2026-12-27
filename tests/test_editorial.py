import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/mv-maker/scripts"))
import dossier
import editorial


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.args = SimpleNamespace(project=self.root, init=True, plan=None)
        self.brief = {key: key for key in editorial.FIELDS}
        self.brief.update(evidence={"page": "Source context"}, reflection=["Suppose...", "What then?"])
        self.plan = {"cuts": [{"beat": role, "cues": [{"doc": "page"}] if role == "evidence" else []}
                              for role in editorial.ROLES]}

    def test_init_does_not_overwrite(self):
        with contextlib.redirect_stdout(io.StringIO()):
            editorial.command(self.args)
        file = self.root/"editorial.yaml"
        self.assertTrue(set(editorial.FIELDS) <= set(yaml.safe_load(file.read_text(encoding="utf8"))))
        file.write_text("draft", encoding="utf8")
        with self.assertRaises(SystemExit):
            editorial.command(self.args)
        self.assertEqual(file.read_text(encoding="utf8"), "draft")

    def test_require_question_and_payoff(self):
        with self.assertRaisesRegex(ValueError, "question"):
            editorial.prepare(self.plan, dict(self.brief, reflection=["setup", "statement."]))
        self.plan["cuts"].pop()
        with self.assertRaisesRegex(ValueError, "payoff"):
            editorial.prepare(self.plan, self.brief)

    def test_require_matching_evidence(self):
        editorial.prepare(self.plan, self.brief)
        self.plan["cuts"][2]["cues"][0]["doc"] = "different"
        with self.assertRaisesRegex(ValueError, "evidence does not match"):
            editorial.audit(self.plan)

    def test_report_caption_timing_and_loop(self):
        import numpy as np
        cuts = self.plan["cuts"]
        for i, cut in enumerate(cuts):
            cut.update(speaker="Test", duration=1, cues=[{"at":0, "view":"close", "text":["test","clip"]}])
        cuts[2]["cues"][0].update(view="paper", doc="auto")
        (self.root/"source.mp4").touch()
        (self.root/"page.png").touch()
        (self.root/"page.source.json").write_text(
            '{"lines":[[0,0,10,10]],"quote":"excerpt","url":"https://example.org/page"}', encoding="utf8")
        self.plan.update(slug="episode", video="source.mp4", editorial="editorial.yaml",
                         documents={"page":{"image":"page.png", "label":"Page", "tags":["clip"]}})
        (self.root/"dossier.yaml").write_text(yaml.safe_dump(self.plan), encoding="utf8")
        (self.root/"editorial.yaml").write_text(yaml.safe_dump(self.brief), encoding="utf8")
        probe = b'{"streams":[{"codec_type":"video","width":320,"height":180},{"codec_type":"audio"}],"format":{"duration":"10"}}'
        with patch.object(dossier.subprocess, "check_output", return_value=probe):
            plan = dossier.load(self.root, self.root/"dossier.yaml")
            self.args.init = False
            log = io.StringIO()
            with contextlib.redirect_stdout(log):
                editorial.command(self.args)
        self.assertIn("https://example.org/page",log.getvalue())
        self.assertEqual(plan["frames"], 13*dossier.FPS)
        closing = plan["cuts"][-1]
        self.assertTrue(closing["silent"])
        captions = dossier.subtitles(dossier.timeline(plan))
        self.assertIn("What then?", captions[-1])
        self.assertIn("00:00:12,520", captions[-1])
        canvas = SimpleNamespace(w=180,h=320,s=.25,text=lambda *args:None,
            opening=np.full((320,180,3),210,np.uint8), last_picture=np.full((320,180,3),92,np.uint8))
        np.testing.assert_array_equal(editorial.reflection(canvas, closing, 0, 200), canvas.last_picture)
        np.testing.assert_array_equal(editorial.reflection(canvas, closing, 199, 200), canvas.opening)
