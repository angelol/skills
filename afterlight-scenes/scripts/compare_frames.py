"""Compare two single-frame, opaque 8-bit RGB or RGBA PNGs at original size."""

import argparse
import json
from contextlib import contextmanager
from struct import unpack
from zlib import crc32

try:
    from PIL import Image, ImageChops
except (ImportError, OSError):
    Image = ImageChops = None


def check_png_stream(source):
    """Validate framing that Pillow can discard before pixel comparison."""
    path = source.name
    if source.read(16) != b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR":
        raise ValueError(f"{path}: missing or invalid PNG header")
    # Check IHDR before the decoder can reduce 16-bit RGB to 8-bit RGB.
    header = source.read(13)
    if len(header) != 13 or header[8] != 8 or header[9] not in (2, 6):
        raise ValueError(f"{path}: expected an 8-bit RGB or RGBA PNG")
    source.seek(4, 1)  # Skip IHDR checksum, checked by Pillow.

    # Pillow can stop before the IEND checksum. Follow chunk boundaries to
    # the first real IEND so concatenated PNG streams cannot pass as a still.
    while True:
        chunk = source.read(8)
        if len(chunk) != 8:
            raise ValueError(f"{path}: missing PNG end chunk")
        length, kind = unpack(">I4s", chunk)
        if kind == b"IEND":
            if length or source.read(4) != crc32(kind).to_bytes(4, "big"):
                raise ValueError(f"{path}: incomplete or invalid PNG end chunk")
            if source.read(1):
                raise ValueError(
                    f"{path}: trailing data after PNG, extract one frame per file"
                )
            return
        if kind == b"IHDR":
            raise ValueError(f"{path}: unexpected second PNG header")
        if kind in (b"acTL", b"fcTL", b"fdAT"):
            raise ValueError(
                f"{path}: extract the intended animation frame as a still PNG"
            )
        source.seek(length + 4, 1)  # Skip payload and checksum.


@contextmanager
def open_frame(path):
    with open(path, "rb") as source:
        check_png_stream(source)
        source.seek(0)
        with Image.open(source, formats=["PNG"]) as check:
            if "transparency" in check.info:
                raise ValueError(
                    f"{path}: export an opaque frame without a transparency key"
                )
            check.verify()

        # verify() consumes the stream. Reopen the same file for decoding.
        source.seek(0)
        with Image.open(source, formats=["PNG"]) as frame:
            if frame.mode == "RGBA" and frame.getchannel("A").getextrema()[0] != 255:
                raise ValueError(
                    f"{path}: composite transparent pixels before comparing"
                )
            yield frame


def compare(a, b, region, tolerance):
    if a.size != b.size:
        raise ValueError(f"frame sizes differ ({a.size} and {b.size})")
    x, y, w, h = region or (0, 0, *a.size)
    if min(x, y) < 0 or min(w, h) < 1 or x + w > a.width or y + h > a.height:
        raise ValueError("region must be a nonempty rectangle within both frames")
    box = x, y, x + w, y + h

    red, green, blue = ImageChops.difference(
        a.crop(box).convert("RGB"), b.crop(box).convert("RGB")
    ).split()
    peak = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    counts = peak.histogram()
    changed = sum(counts[tolerance + 1 :])
    bounds = peak.point(lambda v: 255 if v > tolerance else 0).getbbox()
    if bounds:
        left, top, right, bottom = bounds
        bounds = [x + left, y + top, right - left, bottom - top]
    return {
        "region_xywh": [x, y, w, h],
        "tolerance": tolerance,
        "changed_pixels": changed,
        "changed_fraction": changed / (w * h),
        "changed_bounds_xywh": bounds,
        "max_channel_delta": peak.getextrema()[1],
        "mean_peak_delta": sum(v * n for v, n in enumerate(counts)) / (w * h),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("first")
    cli.add_argument("second")
    cli.add_argument("--region", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    cli.add_argument(
        "--tolerance",
        type=int,
        default=0,
        help="count a pixel if any channel changes by more than this (0–255)",
    )
    cli.add_argument(
        "--max-fraction",
        type=float,
        help="exit 1 if the fraction of changed pixels exceeds this limit (0–1)",
    )
    args = cli.parse_args()
    if not 0 <= args.tolerance <= 255:
        cli.error("--tolerance must be between 0 and 255")
    limit = args.max_fraction
    if limit is not None and not 0 <= limit <= 1:
        cli.error("--max-fraction must be between 0 and 1")

    if Image is None:
        cli.error("frame comparison requires Python with Pillow installed")
    try:
        with open_frame(args.first) as a, open_frame(args.second) as b:
            result = compare(a, b, args.region, args.tolerance)
        print(json.dumps(result), flush=True)
    except Exception as error:
        # At the CLI boundary, reserve 1 for a completed comparison. Pillow
        # reports failures through several exception types, including size guards.
        cli.error(f"{type(error).__name__}: {error}")
    return int(limit is not None and result["changed_fraction"] > limit)


if __name__ == "__main__":
    raise SystemExit(main())
