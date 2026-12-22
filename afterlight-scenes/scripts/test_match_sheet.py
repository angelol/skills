"""Black-box regression tests for match_sheet.py. Requires NumPy, SciPy and Pillow."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from PIL import Image, ImageDraw

TOOL = Path(__file__).resolve().with_name("match_sheet.py")


class MatchSheet(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def head(self, name, box=(60, 50, 180, 230), size=(240, 300), backdrop=(118, 116, 114)):
        im = Image.new("RGB", size, backdrop)
        ImageDraw.Draw(im).ellipse(box, fill=(196, 150, 128))
        im.save(self.dir / name)
        return str(self.dir / name)

    def run_tool(self, *args, out="out"):
        done = subprocess.run(
            [sys.executable, str(TOOL), *args, "--out", str(self.dir / out)],
            capture_output=True, text=True,
        )
        report = self.dir / out / "report.json"
        return done, json.loads(report.read_text()) if report.exists() else None

    def test_identical_views_match(self):
        a = self.head("a.png")
        done, report = self.run_tool("--view", "front", a, a)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(report["front"]["overlap"], 1)
        self.assertEqual(report["front"]["max_abs_px"], 0)
        for name, size in (("front_pair", (480, 300)), ("sheet", (240, 1200))):
            with Image.open(self.dir / f"out/{name}.png") as im:
                self.assertEqual(im.size, size)

    def test_signs_show_which_side_sticks_out(self):
        a, b = self.head("a.png"), self.head("b.png", box=(60, 40, 192, 230))
        done, report = self.run_tool("--view", "front", a, b, "--mm-per-px", "0.5")
        self.assertEqual(done.returncode, 0, done.stderr)
        middle = min(report["front"]["sides"], key=lambda r: abs(r["y"] - 138))
        self.assertLessEqual(abs(middle["left"]), 1)
        self.assertLessEqual(abs(middle["right"] - 12), 1)
        crown = min(report["front"]["tops"], key=lambda r: abs(r["x"] - 122))
        self.assertLessEqual(abs(crown["top"] - 10), 1)
        self.assertLess(report["front"]["overlap"], 1)
        self.assertGreater(report["front"]["median_abs_mm"], 0)

    def test_backdrops_may_differ(self):
        a, b = self.head("a.png"), self.head("b.png", backdrop=(60, 62, 66))
        _, report = self.run_tool("--view", "front", a, b)
        self.assertGreater(report["front"]["overlap"], 0.97)

    def test_rows_limit_the_measurement(self):
        a, b = self.head("a.png"), self.head("b.png")
        with Image.open(b) as im:
            im = im.convert("RGB")
        ImageDraw.Draw(im).rectangle((10, 225, 230, 299), fill=(20, 20, 24))
        im.save(b)
        _, whole = self.run_tool("--view", "front", a, b)
        _, head = self.run_tool("--view", "front", a, b, "--rows", "0", "200", out="head")
        self.assertLess(whole["front"]["overlap"], 0.9)
        self.assertGreater(head["front"]["overlap"], 0.99)

    def test_edges_cut_by_the_frame_are_skipped(self):
        a, b = self.head("a.png"), self.head("b.png", box=(50, 50, 190, 230))
        for path in (a, b):
            with Image.open(path) as im:
                im = im.convert("RGB")
            ImageDraw.Draw(im).rectangle((0, 200, 239, 299), fill=(20, 20, 24))
            im.save(path)
        _, report = self.run_tool("--view", "front", a, b)
        sides = report["front"]["sides"]
        self.assertTrue(all(r["left"] is None for r in sides if r["y"] > 210))
        self.assertGreater(min(r["left"] for r in sides if 100 < r["y"] < 180), 7)

    def test_masks_replace_a_plain_backdrop(self):
        a = self.head("a.png", backdrop=(196, 150, 128))
        done, _ = self.run_tool("--view", "front", a, a)
        self.assertEqual(done.returncode, 2)
        self.assertIn("--mask", done.stderr)
        mask = Image.new("L", (240, 300))
        ImageDraw.Draw(mask).ellipse((60, 50, 180, 230), fill=255)
        mask.save(self.dir / "m.png")
        m = str(self.dir / "m.png")
        done, report = self.run_tool("--view", "front", a, a, "--mask", "front", m, m, out="two")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(report["front"]["overlap"], 1)

    def test_errors_leave_no_output(self):
        a, b = self.head("a.png"), self.head("b.png", size=(240, 320))
        done, report = self.run_tool("--view", "front", a, b)
        self.assertEqual((done.returncode, report), (2, None))
        self.assertIn("sizes differ", done.stderr)
        self.assertFalse((self.dir / "out").exists())

    def test_existing_folder_is_kept(self):
        a = self.head("a.png")
        (self.dir / "out").mkdir()
        (self.dir / "out/notes.txt").write_text("keep")
        done, _ = self.run_tool("--view", "front", a, a)
        self.assertEqual(done.returncode, 2)
        self.assertEqual((self.dir / "out/notes.txt").read_text(), "keep")


if __name__ == "__main__":
    main()
