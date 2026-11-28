"""Checks the Python engine against the web app on its own example leaf.
Run: python -m unittest tests.test_engine -v   (from the BLS_Analyzer_py folder)"""
import os
import unittest

import numpy as np
from PIL import Image

from bls_analyzer import engine

HERE = os.path.dirname(__file__)


class TestMatchesApp(unittest.TestCase):
    def test_example_leaf_bls02(self):
        # Values shown by https://tapishpwr24.github.io/BLS_Image_Analyzer/app/
        rgb = np.asarray(Image.open(os.path.join(HERE, "data", "BLS_02.jpg")).convert("RGB"))
        r = engine.analyze(rgb)
        self.assertEqual((r["width"], r["height"]), (326, 2048))
        self.assertEqual(r["leafPixels"], 667602)
        self.assertEqual(r["healthyPct"], 74.22)
        self.assertEqual(r["chloroticPct"], 0.0)
        self.assertEqual(r["necroticPct"], 25.78)
        self.assertEqual(r["score"], 6)
        self.assertEqual(r["category"], "Moderately Susceptible")
        self.assertEqual(r["qc"], "PASS")

    def test_scale_boundaries(self):
        cases = [(0, 1), (0.5, 1), (0.51, 2), (2, 2), (6, 3), (12, 4), (25, 5), (40, 6), (60, 7), (75, 8), (75.01, 9)]
        for pct, score in cases:
            self.assertEqual(engine.bls_score(pct), score, pct)

    def test_combine_pools_pixels(self):
        a = engine.summarize(100, 90, 0, 10)
        b = engine.summarize(300, 150, 0, 150)
        c = engine.combine([a, b])
        self.assertEqual(c["diseasedPct"], 40.0)
        self.assertEqual(c["sections"], 2)


class TestCroppedLeaf(unittest.TestCase):
    """A photo already cropped to the leaf (as in example_data) is scored whole in auto
    mode, as the R pipeline does, instead of letting the leaf finder pick one lesion."""

    def test_auto_mode_scores_cropped_leaf_whole(self):
        from bls_analyzer.batch import process
        root = os.path.dirname(os.path.dirname(HERE))
        want = {"BLS_01.JPEG": (0.82, 2), "BLS_02.JPEG": (25.78, 6), "BLS_03.JPEG": (71.89, 8)}
        for name, (pct, score) in want.items():
            row = process((os.path.join(root, "example_data", name), "auto", None, None, False, True))
            self.assertEqual(row["method"], "cropped leaf", name)
            self.assertAlmostEqual(row["diseased_pct"], pct, delta=0.05, msg=name)
            self.assertEqual(row["score"], score, name)

    def test_phone_photo_shape_is_not_treated_as_cropped(self):
        from bls_analyzer.batch import is_cropped_leaf
        self.assertFalse(is_cropped_leaf(3000, 4000, {"leafPixels": 12_000_000}))   # 4:3 photo full of foliage
        self.assertTrue(is_cropped_leaf(326, 2048, {"leafPixels": 667_000}))


class TestImageFormats(unittest.TestCase):
    """The same leaf saved as PNG, TIFF (several compressions), WebP (lossless) and BMP
    must load to the same pixels and score as the original."""

    def test_formats_score_the_same(self):
        import tempfile
        from bls_analyzer.batch import load_rgb, EXTS
        src = Image.open(os.path.join(HERE, "data", "BLS_02.jpg")).convert("RGB")
        want = engine.analyze(np.asarray(src))
        variants = [("leaf.png", {}), ("leaf.tif", {"compression": None}), ("leaf_lzw.tiff", {"compression": "tiff_lzw"}),
                    ("leaf_zip.tif", {"compression": "tiff_adobe_deflate"}), ("leaf.webp", {"lossless": True}), ("leaf.bmp", {})]
        with tempfile.TemporaryDirectory() as d:
            for name, kw in variants:
                self.assertTrue(name.lower().endswith(EXTS), name)
                p = os.path.join(d, name)
                src.save(p, **kw)
                got = engine.analyze(load_rgb(p))
                for k in ("leafPixels", "diseasedPct", "score"):
                    self.assertEqual(got[k], want[k], f"{name}: {k}")


if __name__ == "__main__":
    unittest.main()
