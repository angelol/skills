"""Lay reference views beside renders from the matching cameras and measure the outlines.

Writes sheet.png (rows: reference, render, 50/50 blend, outlines), one NAME_pair.png per
view at native size (reference left, render right) and report.json. Images of a view must
already share one size and framing. Nothing is aligned here, since that would hide errors.
Requires NumPy, SciPy and Pillow.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

REFERENCE_LINE = (0, 200, 255)
RENDER_LINE = (255, 90, 0)


def read(path):
    with Image.open(path) as im:
        if "A" in im.getbands() and im.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"{path}: composite transparent pixels before comparing")
        return np.asarray(im.convert("RGB"))


def lab(rgb):
    x = rgb / 255.0
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    to_xyz = [[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]
    xyz = x @ np.array(to_xyz).T / [0.9505, 1.0, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack(
        [116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1
    )


def subject(rgb, tolerance, path):
    """Largest region that differs from the backdrop, sampled in both top corners."""
    smooth = lab(ndimage.gaussian_filter(rgb.astype(float), (2, 2, 0)))
    h, w = rgb.shape[:2]
    a, b = max(2, h // 25), max(2, w // 12)
    corners = np.concatenate([smooth[:a, :b].reshape(-1, 3), smooth[:a, -b:].reshape(-1, 3)])
    mask = np.linalg.norm(smooth - np.median(corners, 0), axis=-1) > tolerance
    labels, count = ndimage.label(mask)
    if count:
        mask = labels == 1 + np.argmax(ndimage.sum(mask, labels, range(1, count + 1)))
    mask = ndimage.binary_fill_holes(mask)
    if not 0.02 < mask.mean() < 0.95:
        raise ValueError(f"{path}: no clear subject on a plain backdrop, pass --mask for this view")
    return mask


def read_mask(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("L")) > 127


def first_last(line):
    hits = np.flatnonzero(line)
    return (int(hits[0]), int(hits[-1])) if len(hits) else None


def beyond(a, b, last):
    """How much further out the render reaches at both ends of one line of pixels.

    An end where both subjects run off the image says nothing about the outline."""
    if not a or not b:
        return None, None
    return (
        None if a[0] == b[0] == 0 else a[0] - b[0],
        None if a[1] == b[1] == last else b[1] - a[1],
    )


def outline(ref, ren, top, bottom, steps):
    """Render minus reference in pixels. Positive means the render extends further out."""
    ref, ren = ref[top:bottom], ren[top:bottom]
    height, width = ref.shape
    sides, tops = [], []
    for y in np.linspace(0, height - 1, steps + 2).round().astype(int)[1:-1]:
        left, right = beyond(first_last(ref[y]), first_last(ren[y]), width - 1)
        sides.append({"y": int(y + top), "left": left, "right": right})
    for x in np.linspace(0, width - 1, steps + 2).round().astype(int)[1:-1]:
        above, _ = beyond(first_last(ref[:, x]), first_last(ren[:, x]), height - 1)
        tops.append({"x": int(x), "top": above})
    values = [v for r in sides for v in (r["left"], r["right"]) if v is not None]
    values += [r["top"] for r in tops if r["top"] is not None]
    union = (ref | ren).sum()
    return {
        "overlap": round(float((ref & ren).sum() / union), 4) if union else None,
        "median_abs_px": round(float(np.median(np.abs(values))), 2) if values else None,
        "max_abs_px": int(np.max(np.abs(values))) if values else None,
        "sides": sides,
        "tops": tops,
    }


def lines(rgb, ref, ren):
    gray = np.repeat((rgb.mean(-1, keepdims=True) * 0.45 + 60).astype(np.uint8), 3, -1)
    for mask, color in ((ref, REFERENCE_LINE), (ren, RENDER_LINE)):
        gray[mask ^ ndimage.binary_erosion(mask, iterations=2, border_value=1)] = color
    return gray


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--view", nargs=3, action="append", required=True,
                     metavar=("NAME", "REFERENCE", "RENDER"))
    cli.add_argument("--mask", nargs=3, action="append", default=[],
                     metavar=("NAME", "REFERENCE_MASK", "RENDER_MASK"),
                     help="white-on-black subject masks for a view without a plain backdrop")
    cli.add_argument("--out", type=Path, required=True, help="new folder for this revision")
    cli.add_argument("--rows", nargs=2, type=int, metavar=("TOP", "BOTTOM"),
                     help="measure the outline between these rows, for example above the collar")
    cli.add_argument("--tolerance", type=float, default=9,
                     help="CIE Lab distance from the backdrop that counts as subject")
    cli.add_argument("--steps", type=int, default=12, help="outline samples per direction")
    cli.add_argument("--mm-per-px", type=float, help="also report the median error in millimetres")
    args = cli.parse_args()
    if args.steps < 1:
        cli.error("--steps must be at least 1")
    names = [name for name, *_ in args.view]
    masks = {name: paths for name, *paths in args.mask}
    if len(set(names)) != len(names) or any(Path(n).name != n for n in names):
        cli.error("give each view its own plain name")
    if set(masks) - set(names):
        cli.error("--mask names a view that is not listed")
    try:
        columns, report = [], {}
        for name, ref_path, ren_path in args.view:
            ref, ren = read(ref_path), read(ren_path)
            if ref.shape != ren.shape:
                raise ValueError(
                    f"{name}: sizes differ, {ref.shape[1::-1]} and {ren.shape[1::-1]}. "
                    "Render at the reference crop or resample the reference first."
                )
            if name in masks:
                a, b = (read_mask(p) for p in masks[name])
                if a.shape != ref.shape[:2] or b.shape != ref.shape[:2]:
                    raise ValueError(f"{name}: masks must match the image size")
            else:
                a, b = (subject(i, args.tolerance, p) for i, p in ((ref, ref_path), (ren, ren_path)))
            top, bottom = args.rows or (0, ref.shape[0])
            if not 0 <= top < bottom <= ref.shape[0]:
                raise ValueError(f"{name}: rows must lie within 0 and {ref.shape[0]}")
            result = outline(a, b, top, bottom, args.steps)
            if args.mm_per_px and result["median_abs_px"] is not None:
                result["median_abs_mm"] = round(result["median_abs_px"] * args.mm_per_px, 2)
            report[name] = {"size": list(ref.shape[1::-1]), "rows": [top, bottom], **result}
            blend = ((ref.astype(np.uint16) + ren) // 2).astype(np.uint8)
            columns.append((name, ref, ren, blend, lines(ref, a, b)))
        args.out.mkdir(parents=True)
        height = min(720, max(c[1].shape[0] for c in columns))
        strips = []
        for name, ref, ren, *rest in columns:
            Image.fromarray(np.hstack([ref, ren])).save(args.out / f"{name}_pair.png")
            width = round(ref.shape[1] * height / ref.shape[0])
            strips.append(np.vstack([
                np.asarray(Image.fromarray(i).resize((width, height), Image.LANCZOS))
                for i in (ref, ren, *rest)
            ]))
        Image.fromarray(np.hstack(strips)).save(args.out / "sheet.png")
        (args.out / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    except (OSError, ValueError) as error:
        cli.error(f"{type(error).__name__}: {error}")
    keys = ("overlap", "median_abs_px", "max_abs_px", "median_abs_mm")
    print(json.dumps({n: {k: r[k] for k in keys if k in r} for n, r in report.items()}))


if __name__ == "__main__":
    main()
