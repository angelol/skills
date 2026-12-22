"""Black-box regression tests for the frame-comparison CLI."""

from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from zlib import compress, crc32
import json
import subprocess
import sys

TOOL = Path(__file__).resolve().with_name("compare_frames.py")


def chunk(tag, data):
    return pack(">I", len(data)) + tag + data + pack(">I", crc32(tag + data))


def png(red, bits=8, *, alpha=None, second=None, default=False):
    # Preserve each 16-bit sample exactly, independent of the tested PNG decoder.
    channels = 3 if alpha is None else 4
    width, height = 12, 9

    def data(r):
        values = [r, 0, 0] + ([] if alpha is None else [alpha])
        pixel = pack(">" + ("H" if bits == 16 else "B") * channels, *values)
        return compress((b"\0" + pixel * width) * height)

    def control(seq):
        return chunk(b"fcTL", pack(">IIIIIHHBB", seq, width, height, 0, 0, 1, 24, 0, 0))

    result = b"\x89PNG\r\n\x1a\n" + chunk(
        b"IHDR", pack(">2I5B", width, height, bits, 2 if channels == 3 else 6, 0, 0, 0)
    )
    if second is not None:
        result += chunk(b"acTL", pack(">II", 1 if default else 2, 0))
        if not default:
            result += control(0)
    result += chunk(b"IDAT", data(red))
    if second is not None:
        result += control(0 if default else 1)
        result += chunk(b"fdAT", pack(">I", 1 if default else 2) + data(second))
    return result + chunk(b"IEND", b"")


class Contract(TestCase):
    def compare(self, a, b, code, flags=(), options=()):
        with TemporaryDirectory() as temp:
            first, second = Path(temp) / "a.png", Path(temp) / "b.png"
            first.write_bytes(a)
            second.write_bytes(b)
            cmd = [
                sys.executable,
                "-B",
                *flags,
                str(TOOL),
                str(first),
                str(second),
                "--max-fraction",
                "0",
                *options,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result)
        if code == 2:
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
        else:
            return json.loads(result.stdout)

    def test_controls(self):
        self.assertEqual(
            self.compare(png(32), png(32, alpha=255), 0)["changed_pixels"], 0
        )
        self.assertEqual(self.compare(png(32), png(33), 1)["changed_pixels"], 108)
        self.assertEqual(
            self.compare(png(32), png(33), 0, options=("--tolerance", "1"))[
                "changed_pixels"
            ],
            0,
        )

    def test_low_byte_changes(self):
        self.compare(png(4096, 16), png(4351, 16), 2)

    def test_16bit_alpha_and_mixed_depth(self):
        self.compare(png(16), png(4096, 16, alpha=65280), 2)
        self.compare(png(16), png(4096, 16), 2)

    def test_animation_with_same_opening(self):
        self.compare(png(32, second=0), png(32, second=255), 2)

    def test_poster_and_separate_animation(self):
        self.compare(png(32), png(32, second=255, default=True), 2)

    def test_concatenated_png_streams(self):
        self.compare(png(32) + png(0), png(32) + png(255), 2)

    def test_invalid_end_chunk(self):
        frame = png(32)
        for bad in (frame[:-4], frame[:-1] + b"\0", frame + b"trailing data"):
            with self.subTest(length=len(bad)):
                self.compare(frame, bad, 2)

    def test_end_marker_inside_ancillary_data(self):
        frame = png(32)
        # Place the exact IEND byte sequence inside a private ancillary chunk.
        extra = chunk(b"seAm", chunk(b"IEND", b""))
        self.compare(frame, frame[:33] + extra + frame[33:], 0)

    def test_missing_pillow(self):
        self.compare(png(0), png(0), 2, flags=("-I", "-S"))

    def test_size_guard(self):
        # Lower the limit only in a subprocess. Exercise both the size error and
        # a warning promoted to an error without allocating a large image.
        for limit in (12, 60):
            prelude = (
                "import runpy,sys; from PIL import Image; "
                f"Image.MAX_IMAGE_PIXELS={limit}; "
                "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
            )
            with self.subTest(limit=limit):
                self.compare(png(0), png(0), 2, flags=("-W", "error", "-c", prelude))

    def test_invalid_input(self):
        self.compare(png(0), png(0, alpha=254), 2)
        self.compare(png(0), png(0)[:22], 2)
        self.compare(png(0), b"not a PNG", 2)

    def test_corrupt_data(self):
        bad = bytearray(png(0))
        bad[bad.index(b"IDAT") + 5] ^= 1
        self.compare(png(0), bytes(bad), 2)


if __name__ == "__main__":
    main(verbosity=2)
