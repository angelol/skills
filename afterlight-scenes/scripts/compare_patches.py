"""Compare named boxes in two matching opaque, display-referred sRGB images.
Requires Pillow. The first frame is the baseline. Boxes are in pixels from top left.
"""

import argparse
import json
import math
from pathlib import Path
from statistics import median
from PIL import Image


def linear(c):
    x = c / 255
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


CHANNEL = [linear(i) for i in range(256)]


def read(path):
    with Image.open(path) as im:
        if im.mode not in ("RGB", "RGBA") or (
            "A" in im.getbands() and im.getchannel("A").getextrema() != (255, 255)
        ):
            raise ValueError("Use opaque 8-bit RGB images converted to sRGB")
        return im.convert("RGB")


def measure(im, box):
    x, y, w, h = box
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > im.width or y + h > im.height:
        raise ValueError(f"Box outside image {box}")
    crop = im.crop((x, y, x + w, y + h))
    pixels = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    samples = sorted(0.2126 * CHANNEL[r] + 0.7152 * CHANNEL[g] + 0.0722 * CHANNEL[b] for r, g, b in pixels)
    return dict(
        median=median(samples), p10=samples[len(samples) // 10], p90=samples[(9 * len(samples)) // 10]
    )


def compare(first, second, regions):
    if first.size != second.size:
        raise ValueError("Match image sizes without rescaling the subject")
    result = {}
    for key, box in regions.items():
        baseline, other = (measure(im, box) for im in [first, second])
        a, b = baseline["median"], other["median"]
        result[key] = dict(
            box=box, first=baseline, second=other, delta_stops=math.log2(b / a) if min(a, b) > 0 else None
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument(
        "--box", nargs=5, action="append", metavar=("NAME", "X", "Y", "WIDTH", "HEIGHT"), required=True
    )
    args = parser.parse_args()
    boxes = {name: tuple(map(int, box)) for name, *box in args.box}
    if len(boxes) != len(args.box):
        parser.error("Each region needs a unique name")
    report = compare(read(args.first), read(args.second), boxes)
    print(json.dumps(dict(first=str(args.first), second=str(args.second), regions=report), indent=2))


if __name__ == "__main__":
    main()
