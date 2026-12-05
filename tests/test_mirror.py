"""lv-mirror pieces: the `shine` lyric style, `lyric_flip` (per-line colour) and `lyric_mirror` (water reflection)."""
import sys
import types
import unicodedata
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mv-maker" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import lyrics  # noqa: E402
import mv  # noqa: E402

LINES = [{"start": 1.0, "end": 3.0, "text": "Ngày hôm ấy nắng vàng trên phố"},
         {"start": 4.0, "end": 6.0, "text": "Em đi qua"},
         {"start": 7.0, "end": 9.0, "text": "Một mùa hè"}]


def writer(flips=None):
    aw = lyrics.AssWriter(1920, 1080, "Arial", "Arial", "#E8122B", 0.0, 12.0)
    aw.flips = flips or []
    aw.lyrics([dict(l) for l in LINES], lambda t: "shine", lead=0.1)
    return aw


class FlipParseTests(unittest.TestCase):
    def test_entry_forms(self):
        f = mv.parse_flip(["none", "#B3121B", ["#000000", "#FF0000"], {"solid": "$3"}],
                          ["#0b0b10", "#B3121B", "#F6F2F0"], "#E8122B")
        self.assertEqual([e["kind"] for e in f], ["none", "map", "map", "solid"])
        self.assertEqual(f[1]["cols"], ["#000000", "#B3121B", "#FFFFFF"])
        self.assertEqual(f[3]["cols"], ["#F6F2F0"])
        self.assertEqual(f[3]["text"], "#E8122B")          # light background -> accent-coloured lyric
        self.assertIsNone(f[1]["text"])                      # dark mid tone -> lyric stays white

    def test_bad_colour_dies(self):
        with self.assertRaises(SystemExit):
            mv.parse_flip(["red"])
        with self.assertRaises(SystemExit):
            mv.parse_flip(["$4"], ["#000000"])

    def test_filters_run_in_rgb(self):
        m = mv.flip_filter({"kind": "map", "cols": ["#000000", "#B3121B", "#FFFFFF"]})
        self.assertTrue(m.startswith("format=gbrp,"))
        self.assertIn("lutrgb=r='if(lt(val,128),0+179*val/128", m)
        s = mv.flip_filter({"kind": "solid", "cols": ["#F6F2F0"]})
        self.assertIn("color=0xF6F2F0:t=fill", s)

    def test_windows_hold_until_the_next_shown_line(self):
        w = mv.flip_windows([(7.0, 9.0, 0), (1.0, 3.0, 0), (4.0, 6.0, 1)], 2, 12.0)
        self.assertEqual(w, {0: [(1.0, 4.0), (7.0, 12.0)], 1: [(4.0, 7.0)]})


class ShineTests(unittest.TestCase):
    def test_glow_and_sharp_layers_animate_alpha_per_letter(self):
        aw = writer()
        ev = [e for e in aw.events if ",shine," in e]
        self.assertEqual(len(ev), 6)                          # two layers per line
        self.assertEqual({e.split(",")[0] for e in ev}, {"Dialogue: 0", "Dialogue: 1"})
        first = ev[0]
        self.assertIn("\\blur", first.split("}")[0])          # the glow layer is blurred once, not per letter
        self.assertIn("\\N", first)                            # a long line breaks into two rows
        self.assertGreater(first.count("\\t("), 20)            # one alpha transform per letter
        self.assertNotIn("\\t(0,", first.split("\\N")[1][:40])  # the second row starts later than the first

    def test_decomposed_vietnamese_is_composed_before_splitting(self):
        aw = lyrics.AssWriter(1920, 1080, "Arial", "Arial", "#E8122B", 0.0, 12.0)
        nfd = unicodedata.normalize("NFD", "Nắng")
        aw.lyrics([{"start": 1.0, "end": 2.0, "text": nfd}], lambda t: "shine")
        txt = aw.events[-1].split(",,", 1)[1]
        self.assertIn("}ắ", txt)                               # the letter and its marks stay one character

    def test_flip_text_colour_and_shown_windows(self):
        aw = writer([{"kind": "none", "text": None}, {"kind": "solid", "text": "#E8122B"}])
        self.assertEqual([fi for _, _, fi in aw.shown], [0, 1, 0])
        second = [e for e in aw.events if "0:00:03.90" in e]
        self.assertTrue(second and all("\\1c&H002B12E8" in e for e in second))
        self.assertTrue(all("\\1c" not in e for e in aw.events if "0:00:00.90" in e))


WT = {"start": 2.0, "end": 4.0, "text": "Ride a supercar",
      "words": [["Ride", 2.0, 2.4], ["a", 2.4, 2.6], ["supercar", 2.6, 4.0]]}


def styled(st, ln=WT, flips=None, water=None):
    aw = lyrics.AssWriter(1920, 1080, "Arial", "Arial", "#FFC83D", 0.0, 12.0)
    aw.flips = flips or []
    aw.water_y = water
    aw.lyrics([dict(ln, style=st)], lambda t: "lyric", lead=0.05)
    return aw


class WordStyleTests(unittest.TestCase):
    def test_streak_words_arrive_at_their_sung_time_with_speed_lines(self):
        ev = styled("streak").events
        sharp = [e for e in ev if e.startswith("Dialogue: 1") and ",shine," in e]
        self.assertEqual(len(sharp), 3)                        # one event per word
        self.assertIn("\\move(", sharp[0])
        self.assertIn(",50,240)", sharp[0])                    # "Ride" sung 50 ms after the line appears
        self.assertEqual(len([e for e in ev if ",fxdraw," in e and "\\p1" in e]), 9)

    def test_rise_steps_up_and_lands_the_last_word_in_the_accent(self):
        ev = [e for e in styled("rise").events if e.startswith("Dialogue: 1")]
        ys = [int(e.split("\\move(")[1].split(")")[0].split(",")[3]) for e in ev]
        self.assertTrue(ys[0] > ys[1] > ys[2])                 # each word higher than the one before
        self.assertIn("\\1c&H003DC8FF", ev[-1])
        self.assertNotIn("\\1c", ev[0])

    def test_glint_star_and_emph_word(self):
        ev = styled("glint", dict(WT, emph="SUPERCAR")).events
        self.assertTrue(any("\\1c&H003DC8FF" in e and "}s{" in e for e in ev if ",shine," in e))
        self.assertEqual(len([e for e in ev if ",fxdraw," in e]), 2)   # star glow + sharp

    def test_strike_splits_on_commas_and_flips_per_hit(self):
        ln = {"start": 1.0, "end": 3.0, "text": "Bass drop, shake",
              "words": [["Bass", 1.0, 1.3], ["drop,", 1.3, 1.8], ["shake", 2.2, 3.0]]}
        aw = styled("strike", ln, flips=[{"kind": "none", "text": None}, {"kind": "solid", "text": "#E8122B"}],
                    water=950)
        hits = [e for e in aw.events if ",strike," in e and e.startswith("Dialogue: 1")]
        self.assertEqual([h.rsplit("}", 1)[1] for h in hits], ["Bass drop", "shake"])
        self.assertEqual([fi for _, _, fi in aw.shown], [0, 1])
        self.assertEqual(aw.strikes, [1.0, 2.2])
        rings = [e for e in aw.events if ",fxdraw," in e]
        self.assertTrue(rings and all(",950)\\p1" in r for r in rings))


class CtcGapTests(unittest.TestCase):
    def test_words_without_model_letters_keep_their_place(self):
        import ctc
        wl = [["(Tới", 1.0, 1.2], ["đê,", None, None], ["tới", 1.8, 2.0], ["đê)", None, None]]
        ctc._fill_gaps(wl)
        self.assertEqual(wl[1][1:], [1.2, 1.8])               # shares the gap before the next timed word
        self.assertEqual(wl[3][1:], [2.0, 2.3])               # after the last timed word
        wl = [["x", None, None], ["y", 1.0, 1.5]]
        ctc._fill_gaps(wl)
        self.assertEqual(wl[0][1:], [0.7, 1.0])


class MirrorGraphTests(unittest.TestCase):
    def fake(self, beats, sections):
        shots = [{"id": f"S{i}", "start": a, "end": b, "section": s} for i, (a, b, s) in enumerate(sections)]
        return types.SimpleNamespace(W=1920, H=1080, fps=30, p=types.SimpleNamespace(beats=beats, shots=shots))

    def test_cfg(self):
        self.assertIsNone(mv.mirror_cfg({}, 1920, 1080))
        c = mv.mirror_cfg({"lyric_mirror": True}, 1920, 1080)
        self.assertEqual(c["axis"] % 2, 0)
        self.assertEqual(c["beat"], "chorus")
        with self.assertRaises(SystemExit):
            mv.mirror_cfg({"lyric_mirror": {"axis": 0.3}}, 1920, 1080)

    def test_graph_is_rgb_and_struck_on_chorus_beats_only(self):
        r = self.fake([1.0, 2.0, 13.0, 14.0], [(0, 12, "verse"), (12, 24, "chorus")])
        mc = mv.mirror_cfg({"lyric_mirror": True}, 1920, 1080)
        graph = []
        out = mv.Renderer.mirror_filters(r, "subd", mc, 5, 24.0, 0.0, graph)
        g = ";".join(graph)
        self.assertEqual(out, "mOut")
        for part in ("format=gbrp,split", "vflip", "displace=edge=mirror", "maskedmerge", "[5:v]", "[8:v]"):
            self.assertIn(part, g)
        self.assertIn("between(t,13.000,13.250)", g)
        self.assertNotIn("between(t,1.000,", g)

    def test_smear_and_strike_hits(self):
        r = self.fake([], [(0, 24, "verse")])
        r._strikes = [5.0]
        mc = mv.mirror_cfg({"lyric_mirror": {"smear": 12}}, 1920, 1080)
        graph = []
        mv.Renderer.mirror_filters(r, "x", mc, 3, 24.0, 0.0, graph)
        g = ";".join(graph)
        self.assertIn("gblur=sigma=12.0:sigmaV=0.8", g)
        self.assertIn("between(t,5.000,5.250)", g)            # a strike hit strikes the water outside a chorus
        with self.assertRaises(SystemExit):
            mv.mirror_cfg({"lyric_mirror": {"smear": -1}}, 1920, 1080)

    def test_no_beats_still_builds(self):
        r = self.fake([], [(0, 24, "chorus")])
        graph = []
        mv.Renderer.mirror_filters(r, "x", mv.mirror_cfg({"lyric_mirror": {"beat": "all"}}, 1920, 1080), 3, 24.0, 0.0,
                                   graph)
        self.assertIn("nullsink", ";".join(graph))


if __name__ == "__main__":
    unittest.main()
