"""Inspect a local movie's presentation times and optionally make an SDR review sheet."""

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path
from statistics import median


def run(*args):
    result = subprocess.run(args, capture_output=True, stdin=subprocess.DEVNULL)
    if result.returncode or result.stderr:
        raise ValueError(
            result.stderr.decode(errors="replace").strip() or f"{args[0]} failed"
        )
    return result.stdout


def probe(path):
    entries = (
        "stream=width,height,sample_aspect_ratio,pix_fmt,time_base,duration_ts,"
        "avg_frame_rate,color_space,color_transfer,color_primaries,color_range:"
        "stream_side_data=rotation:frame=pts,duration,width,height"
    )
    data = json.loads(
        run(
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-select_streams",
            "V:0",
            "-show_entries",
            entries,
            "-of",
            "json",
            path,
        )
    )
    frames = data.get("frames")
    if not frames or not data.get("streams"):
        raise ValueError("no decoded video frames")
    stream = data["streams"][0]
    if any("pts" not in f for f in frames):
        raise ValueError("missing presentation timestamps")
    if any(
        (f["width"], f["height"]) != (stream["width"], stream["height"]) for f in frames
    ):
        raise ValueError("frame dimensions change within the video")
    return stream, frames


def inspect(stream, frames, fps=None, count=None):
    tick = Fraction(stream["time_base"])
    if tick <= 0:
        raise ValueError("invalid time base")
    start = frames[0]["pts"]
    times = [(f["pts"] - start) * tick for f in frames]
    issues = []
    if count is not None and len(times) != count:
        issues.append(f"expected {count} frames, decoded {len(times)}")
    bad = [i for i in range(1, len(times)) if times[i] <= times[i - 1]]
    if bad:
        issues.append(f"non-increasing presentation times starting at frame {bad[0]}")

    report = dict(
        stream=stream,
        decoded_frames=len(times),
        first_pts_seconds=float(start * tick),
        last_relative_pts_seconds=float(times[-1]),
        issues=issues,
    )
    # Stream duration and final sample duration are separate evidence. Either may be absent.
    ends = {}
    if stream.get("duration_ts", 0) > 0:
        ends["stream"] = stream["duration_ts"] * tick
    if frames[-1].get("duration", 0) > 0:
        ends["last_sample"] = times[-1] + frames[-1]["duration"] * tick
    report["duration_seconds"] = {k: float(v) for k, v in ends.items()}
    if len(ends) == 2 and abs(ends["stream"] - ends["last_sample"]) > tick:
        report["duration_note"] = (
            "stream and last sample disagree by more than one tick"
        )
    if not ends:
        report["duration_note"] = "final hold duration unavailable"
    if len(times) > 1:
        steps = [b - a for a, b in zip(times, times[1:])]
        shortest, longest = min(steps), max(steps)
        report["interval_seconds"] = {
            "min": float(shortest),
            "median": float(median(steps)),
            "max": float(longest),
            "first_min_ends_at_frame": steps.index(shortest) + 1,
            "first_max_ends_at_frame": steps.index(longest) + 1,
        }
    if fps is not None:
        if tick > 1 / fps:
            raise ValueError("time base too coarse for requested frame rate")
        errors = [abs(t - i / fps) for i, t in enumerate(times)]
        # Allow less than one tick for rounding differences relative to the first PTS.
        off = [i for i, d in enumerate(errors) if d >= tick]
        report.update(
            expected_fps=str(fps),
            max_abs_drift_seconds=float(max(errors)),
            off_grid_frames=len(off),
            first_off_grid_indices=off[:10],
        )
        if off:
            issues.append(f"{len(off)} frames off the requested presentation grid")
        if "stream" in ends and abs(ends["stream"] - len(times) / fps) >= tick:
            issues.append("stream duration disagrees with frame count and rate")
        # Containers may round a sample duration separately from its timestamp.
        if (
            "last_sample" in ends
            and abs(frames[-1]["duration"] * tick - 1 / fps) >= tick
        ):
            issues.append("last frame duration disagrees with frame rate")
    return report, times


def sheet(path, output, stream, times, picks, crop):
    from PIL import Image, ImageDraw

    if stream.get("color_transfer") in ("smpte2084", "arib-std-b67", "linear"):
        raise ValueError(
            "make a display-referred SDR preview before extracting a sheet"
        )
    if stream.get("sample_aspect_ratio", "1:1") not in ("1:1", "0:1") or any(
        s.get("rotation") for s in stream.get("side_data_list", [])
    ):
        raise ValueError("sheet requires square pixels and no rotation metadata")
    if output.suffix.lower() != ".png" or output.exists():
        raise ValueError("choose a new .png path for the sheet")
    n = len(times)
    if picks is None:
        picks = [round(i * (n - 1) / max(1, min(n, 9) - 1)) for i in range(min(n, 9))]
    if len(picks) > 36 or any(i < -n or i >= n for i in picks):
        raise ValueError("select up to 36 frame indices within the video")
    indices = [i % n for i in picks]
    unique = sorted(set(indices))
    x, y, w, h = crop or (0, 0, stream["width"], stream["height"])
    if (
        min(x, y) < 0
        or min(w, h) < 1
        or x + w > stream["width"]
        or y + h > stream["height"]
    ):
        raise ValueError("crop must lie inside the video")
    scale = min(1, 480 / w, 360 / h)
    width, height = max(1, round(w * scale)), max(1, round(h * scale))
    select = "+".join(f"eq(n,{i})" for i in unique)
    filters = (
        f"select='{select}',format=rgb24,crop={w}:{h}:{x}:{y}:exact=1,"
        f"scale={width}:{height}:flags=lanczos"
    )
    raw = run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-protocol_whitelist",
        "file",
        "-i",
        path,
        "-map",
        "0:V:0",
        "-vf",
        filters,
        "-fps_mode",
        "passthrough",
        "-frames:v",
        str(len(unique)),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    )
    size = width * height * 3
    if len(raw) != len(unique) * size:
        raise ValueError("incomplete frame extraction")
    cols = 2 if len(indices) == 4 else min(3, len(indices))
    cw, ch = max(width, 170) + 8, height + 28
    canvas = Image.new(
        "RGB", (cols * cw, ((len(indices) + cols - 1) // cols) * ch), "#14171b"
    )
    draw = ImageDraw.Draw(canvas)
    for pos, i in enumerate(indices):
        offset = unique.index(i) * size
        tile = Image.frombytes("RGB", (width, height), raw[offset : offset + size])
        left, top = (pos % cols) * cw, (pos // cols) * ch
        canvas.paste(tile, (left + (cw - width) // 2, top + 4))
        draw.text(
            (left + 5, top + height + 8),
            f"#{i}   {float(times[i]):.4f} s",
            fill="white",
        )
    with output.open("xb") as file:
        canvas.save(file, format="PNG")
    return indices


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("movie", type=Path)
    cli.add_argument("--fps", help="expected constant frame rate, e.g. 24000/1001")
    cli.add_argument("--frames", type=int, help="expected decoded frame count")
    cli.add_argument(
        "--timestamps",
        action="store_true",
        help="include all relative presentation times",
    )
    cli.add_argument("--sheet", type=Path, help="new PNG for a visual review")
    cli.add_argument(
        "--pick", nargs="+", type=int, help="zero-based indices, -1 is last"
    )
    cli.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    args = cli.parse_args()
    if (args.pick or args.crop) and not args.sheet:
        cli.error("--pick and --crop require --sheet")
    try:
        fps = Fraction(args.fps) if args.fps is not None else None
        if (fps is not None and fps <= 0) or (
            args.frames is not None and args.frames <= 0
        ):
            cli.error("rate and count must be positive")
        path = args.movie.resolve(strict=True)
        if not path.is_file():
            cli.error("supply a local movie file")
        stream, frames = probe(path)
        report, times = inspect(stream, frames, fps, args.frames)
        if args.timestamps:
            report["relative_pts_seconds"] = [float(t) for t in times]
        if args.sheet:
            report["sheet_indices"] = sheet(
                path, args.sheet, stream, times, args.pick, args.crop
            )
        print(json.dumps(report, indent=2))
        return int(bool(report["issues"]))
    except (ImportError, OSError, ValueError, KeyError, ZeroDivisionError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
