"""Timing invariants plus a lossless end-to-end decode and sheet check."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from review_video import inspect


def audit(ticks, fps=25, last=None, duration=None, count=None):
    stream = {"time_base": "1/1000"}
    if duration is not None:
        stream["duration_ts"] = duration
    frames = [{"pts": t} for t in ticks]
    if last is not None:
        frames[-1]["duration"] = last
    return inspect(stream, frames, Fraction(fps), count)[0]


class TimingTests(unittest.TestCase):
    def test_fractional_rate_nonzero_origin(self):
        fps = Fraction(30000, 1001)
        ticks = [321 + round(1000 * i / fps) for i in range(300)]
        report = audit(ticks, fps, 33, 10010, 300)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["first_pts_seconds"], 0.321)
        self.assertLessEqual(report["max_abs_drift_seconds"], 0.0005)

    def test_separate_rounding_of_last_duration(self):
        ticks = [round(i * 1000 / 24) for i in range(60)]
        self.assertFalse(audit(ticks, 24, 41)["issues"])
        self.assertTrue(audit(ticks, 24, 84)["issues"])

    def test_gap_hidden_by_average_rate(self):
        report = audit([0, 40, 120, 130, 160], last=40, duration=200)
        self.assertEqual(report["first_off_grid_indices"], [2, 3])
        self.assertTrue(report["issues"])

    def test_variable_rate_evidence(self):
        report, _ = inspect(
            {"time_base": "1/1000", "duration_ts": 120},
            [{"pts": 0}, {"pts": 40}, {"pts": 120, "duration": 40}],
        )
        self.assertEqual(report["interval_seconds"]["first_max_ends_at_frame"], 2)
        self.assertEqual(report["interval_seconds"]["max"], 0.08)
        self.assertIn("duration_note", report)
        self.assertFalse(report["issues"])

    def test_counts_duplicates_and_duration(self):
        self.assertTrue(audit([0, 40, 80], count=4)["issues"])
        self.assertTrue(audit([0, 40, 40], fps=25)["issues"])
        self.assertTrue(audit([0, 40, 80], duration=200)["issues"])
        self.assertIn("duration_note", audit([0, 40, 80]))


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg"
)
class FileTests(unittest.TestCase):
    def test_decode_seam_and_bad_inputs(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp) / "clip.mkv"
            output = Path(tmp) / "review.png"
            colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
            # Left and right halves differ so a wrong crop is visible.
            samples = b"".join((bytes(120 * 3) + bytes(c) * 120) * 60 for c in colors)
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    "240x60",
                    "-r",
                    "25",
                    "-i",
                    "pipe:0",
                    "-c:v",
                    "ffv1",
                    film,
                ],
                input=samples,
                check=True,
            )

            def check(code, *args):
                cmd = [
                    sys.executable,
                    Path(__file__).with_name("review_video.py"),
                    film,
                    *args,
                ]
                result = subprocess.run(cmd, capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)
                return json.loads(result.stdout) if code != 2 else None

            report = check(
                0,
                "--fps",
                "25",
                "--frames",
                "3",
                "--sheet",
                output,
                "--pick",
                "-1",
                "0",
                "-1",
                "--crop",
                "121",
                "3",
                "115",
                "51",
            )
            self.assertEqual(report["sheet_indices"], [2, 0, 2])
            with Image.open(output) as sheet:
                w = sheet.width // 3
                self.assertEqual(
                    [sheet.getpixel((i * w + w // 2, 15)) for i in range(3)],
                    [colors[2], colors[0], colors[2]],
                )
            check(1, "--fps", "24")
            check(1, "--frames", "4")
            check(2, "--fps", "1/0")
            before = output.read_bytes()
            check(2, "--sheet", output)
            self.assertEqual(output.read_bytes(), before)
            check(2, "--sheet", Path(tmp) / "bad.png", "--pick", "3")
            check(2, "--sheet", Path(tmp) / "bad.png", "--crop", "2", "0", "240", "50")
            film.write_bytes(b"broken")
            check(2)


if __name__ == "__main__":
    unittest.main()
