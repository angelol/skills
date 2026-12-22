"""Build a short shot's cast, saved takes, stems, editable cues and mouth animation."""

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import re
import shutil
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf
import lip_sync as lips
from sound_design import RATE, mix, read

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
MODELS = Path(
    os.environ.get("AFTERLIGHT_KOKORO", CACHE / "afterlight-scenes/kokoro-v1")
)
GRAPH, BANK = "kokoro-v1.0.onnx", "voices-v1.0.bin"


def load(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f"Duplicate key in {path}")
        return result

    def finite(value):
        if not math.isfinite(float(value)):
            raise ValueError(f"Non-finite number in {path}")
        return float(value)

    return json.loads(
        path.read_text(encoding="utf8"),
        object_pairs_hook=unique,
        parse_float=finite,
        parse_constant=finite,
    )


def save(path, value, indent=2):
    path.write_text(
        json.dumps(value, ensure_ascii=False, allow_nan=False, indent=indent) + "\n",
        encoding="utf8",
    )


def digest(path):
    with open(path, "rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def settings(profile, line):
    weights = profile.get("voices", {})
    if not weights or any(value <= 0 for value in weights.values()):
        raise ValueError("Supply positive voice weights for " + line["actor"])
    speed = line.get("speed", profile.get("speed", 1))
    pauses = {
        key: line.get(key, profile.get(key, default))
        for key, default in [("sentence_pause", 0.25), ("clause_pause", 0.1)]
    }
    if not 0.5 <= speed <= 2 or any(not 0 <= sec <= 5 for sec in pauses.values()):
        raise ValueError("Use speed 0.5..2 and pauses 0..5 seconds")
    lang = profile.get("lang", "en-us")
    seed = line.get("voice_seed", profile.get("voice_seed", 17101))
    if type(seed) is not int or not 0 <= seed < 2**31:
        raise ValueError("voice_seed must be an integer in 0..2147483647")
    return dict(
        text=line["text"],
        lang=lang,
        speed=speed,
        voice_seed=seed,
        **pauses,
        voices={k: v / math.fsum(weights.values()) for k, v in sorted(weights.items())},
    )


class Studio:
    """Lazy load. Editing a saved performance or importing WAVs needs no voice model."""

    def __init__(self, models):
        self.models = models
        self.info = None

    def open(self, seed):
        graph, bank = self.models / GRAPH, self.models / BANK
        if not graph.is_file() or not bank.is_file():
            raise ValueError(
                f"See references/dialogue.md for {GRAPH} and {BANK} in {self.models}, or use --models"
            )
        import onnxruntime as ort
        from kokoro_onnx import Kokoro

        ort.disable_telemetry_events()
        # Random nodes hold session state. Reordering lines must leave the voice intact.
        ort.set_seed(seed)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        options.inter_op_num_threads = 1
        session = ort.InferenceSession(
            str(graph), sess_options=options, providers=["CPUExecutionProvider"]
        )
        engine = Kokoro.from_session(session, str(bank))
        if not engine.has_timings:
            raise ValueError("Use the Kokoro model with a duration output")
        self.info = self.info or {
            "kokoro-onnx": importlib.metadata.version("kokoro-onnx"),
            "onnxruntime": ort.__version__,
            "model_sha256": digest(graph),
            "voices_sha256": digest(bank),
        }
        return engine

    def speak(self, spec, path):
        args = spec.copy()
        engine = self.open(args.pop("voice_seed"))
        voices = args.pop("voices")
        voice = sum(
            engine.get_voice_style(name) * weight for name, weight in voices.items()
        )
        pcm, rate, spans = engine.create_timed(voice=voice, **args)
        if not spans or not np.isfinite(pcm).all() or not len(pcm):
            raise ValueError("No timed speech returned. Check text, voice and locale.")
        peak = float(max(abs(pcm)))
        gain = min(1.0, 0.99 / max(peak, 1e-9))
        sf.write(path, pcm * gain, rate, subtype="PCM_24")
        return [
            dict(phone=x.phoneme, start=float(x.start), end=float(x.end)) for x in spans
        ], dict(self.info, gain=gain)


def profiles(scene, root):
    """Place reusable character files beside their face maps. Shot overrides stay local."""
    for actor, entry in scene.get("cast", {}).items():
        if isinstance(entry, str):
            entry = {"profile": entry}
        profile = {}
        if "profile" in entry:
            path = root / entry["profile"]
            profile = load(path)
            if "poses" in profile:
                profile["poses"] = str(path.parent / profile["poses"])
        profile.update({k: v for k, v in entry.items() if k != "profile"})
        scene["cast"][actor] = profile


def fields(data, allowed, where):
    other = data.keys() - set(allowed.split())
    if other:
        raise ValueError(
            "Unknown settings for " + where + ": " + ", ".join(sorted(other))
        )


def validate(scene):
    fields(scene, "fps frames seed room ceiling_db lines sounds cast", "scene")
    fields(scene.get("room", {}), "wet decay", "room")
    fps = Fraction(str(scene["fps"]))
    frames = scene["frames"]
    if not (1 <= fps <= 240 and type(frames) is int and frames > 0):
        raise ValueError("Use a positive frame count and fps 1..240")
    scene.setdefault("lines", [])
    scene.setdefault("sounds", [])
    scene.setdefault("cast", {})
    for actor, profile in scene["cast"].items():
        fields(
            profile,
            "voices lang speed voice_seed sentence_pause clause_pause gain_db pan dry warmth_db presence_db poses phone_map",
            actor,
        )
        for phone, label in profile.get("phone_map", {}).items():
            if label is not None and label not in lips.LABELS:
                raise ValueError(f"Check {actor} phone {phone} -> {label}")
    for sound in scene["sounds"]:
        fields(sound, "id frame kind peak_db seconds bus pan wav pitch", sound["id"])
        if ("wav" in sound) != (sound["kind"] == "file"):
            raise ValueError("Use wav with kind file")
        if "pitch" in sound and sound["kind"] not in ("wood", "metal", "glass", "bell"):
            raise ValueError("Only resonant effects take pitch")
        if "peak_db" not in sound:
            raise ValueError("Specify peak_db for " + sound["id"])
    for group in (
        list(scene["cast"]),
        [item["id"] for item in scene["lines"] + scene["sounds"]],
    ):
        if not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", x) for x in group):
            raise ValueError(
                "Use short alphanumeric IDs. Hyphens and underscores are allowed."
            )
        if len({x.lower() for x in group}) != len(group):
            raise ValueError("IDs must be unique, ignoring case")
    for item in scene["lines"] + scene["sounds"]:
        if type(item["frame"]) is not int or not 1 <= item["frame"] <= frames:
            raise ValueError(f"{item['id']} starts outside frames 1..{frames}")
    for line in scene["lines"]:
        fields(
            line,
            "id actor frame text wav phones speed voice_seed sentence_pause clause_pause gain_db pan",
            line["id"],
        )
        if line["actor"] not in scene["cast"] or not line["text"].strip():
            raise ValueError(f"Supply a cast member and text for {line['id']}")
        if ("wav" in line) != ("phones" in line):
            raise ValueError("Import a matched pair of wav and phones files")
    return fps, frames


def take_for(line, profile, root, out, studio, reuse, previous):
    tag = line["id"]
    audio = out / "takes" / f"{tag}.wav"
    timing = audio.with_name(f"{tag}-phones.json")
    if "wav" in line:
        spec = {
            "text": line["text"],
            "recording": digest(root / line["wav"]),
            "timing": digest(root / line["phones"]),
        }
    else:
        spec = settings(profile, line)
    if tag in previous:
        old = previous[tag]
        if old["settings"] != spec or old["actor"] != line["actor"]:
            raise ValueError(
                f"{tag} has changed. Give the replacement take a new id or omit --takes."
            )
        for dest, key in ((audio, "sha256"), (timing, "phones_sha256")):
            source = reuse / "takes" / dest.name
            if digest(source) != old[key]:
                raise ValueError(
                    f"Saved {source.name} changed. Re-import as wav and phones."
                )
            shutil.copyfile(source, dest)
        provenance = old["source"]
    elif "wav" in line:
        shutil.copyfile(root / line["wav"], audio)
        save(timing, load(root / line["phones"]))
        provenance = "recording"
    else:
        spans, provenance = studio.speak(spec, audio)
        save(timing, spans)
    data = read(audio)
    if np.max(np.abs(data.mean(axis=1))) < 1e-8:
        raise ValueError(f"Silent or cancelling take {tag}")
    phones = load(timing)
    duration = len(data) / RATE
    lips.validate_phones(phones, duration)
    meta = dict(
        actor=line["actor"],
        frame=line["frame"],
        settings=spec,
        source=provenance,
        sha256=digest(audio),
        phones_sha256=digest(timing),
        duration=duration,
        reused=tag in previous,
    )
    return {"line": line, "samples": data, "phones": phones, "meta": meta}


def animate(scene, root, takes, fps, sample, total, edited):
    cues = dict(format="afterlight.cues/1", lines={})
    mouth = dict(
        format="afterlight.mouth/1",
        fps=str(fps),
        frames=scene["frames"],
        rate=RATE,
        samples=total,
        actors={},
    )
    warnings = []
    tracks, ends = {}, {}
    for take in sorted(takes, key=lambda x: x["line"]["frame"]):
        line, meta = take["line"], take["meta"]
        tag, actor = line["id"], line["actor"]
        profile = scene["cast"][actor]
        start = sample(line["frame"])
        end = start + len(take["samples"])
        if end > total:
            raise ValueError(
                f"{tag} exceeds shot by {(end - total) / RATE:.3f}s. Increase frames or retime."
            )
        if start < ends.get(actor, 0):
            raise ValueError(f"{actor} has overlapping speech at {tag}")
        ends[actor] = end
        warning = []
        meta["timing"] = lips.timing_hint(
            take["samples"], RATE, take["phones"], "wav" not in line
        )
        if tag in edited:
            edit = edited[tag]
            if edit["sha256"] != meta["sha256"] or edit["actor"] != actor:
                raise ValueError(f"Cues do not match the voice take for {tag}")
            keys = edit["keys"]
        else:
            keys = lips.estimate(
                take["phones"],
                float(fps),
                profile.get("phone_map", {}),
                warning,
                meta["timing"],
            )
        lips.check(keys, meta["duration"])
        if start / RATE + keys[0][0] < 0:
            warning.append(
                "Pre-roll shortened at frame 1. Leave more room for anticipation."
            )
        if end + RATE * 0.2 > total:
            warning.append("Check short tail at cut")
        warnings.extend(tag + ": " + w for w in warning)
        cues["lines"][tag] = dict(actor=actor, sha256=meta["sha256"], keys=keys)
        tracks.setdefault(actor, []).append(((line["frame"] - 1) / float(fps), keys))
    for actor, lines in tracks.items():
        filename = scene["cast"][actor].get("poses")
        poses = load(root / filename) if filename else None
        mouth["actors"][actor] = lips.curves(lines, poses, total / RATE, float(fps))
    return cues, mouth, warnings


def review(out, scene, cues, report, mouth):
    template = Path(__file__).resolve().parents[1] / "assets/speech-review.html"
    waveforms = {}
    for name in report["mix"]["levels"]:
        x = read(out / (name + ".wav"))
        hop = math.ceil(len(x) / 1800)
        waveforms[name] = (
            np.max(
                np.abs(np.pad(x, ((0, -len(x) % hop), (0, 0))).reshape(-1, hop, 2)),
                axis=(1, 2),
            )
            .round(4)
            .tolist()
        )
    data = dict(
        fps=float(Fraction(report["fps"])),
        frames=scene["frames"],
        labels=lips.LABELS,
        lines=[
            dict(item, seconds=report["takes"][item["id"]]["duration"])
            for item in scene["lines"]
        ],
        sounds=scene["sounds"],
        tracks=mouth["actors"],
        cues=cues,
        waveforms=waveforms,
        warnings=report["warnings"],
    )
    payload = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
    (out / "review.html").write_text(
        template.read_text(encoding="utf8").replace("/*SHOT_DATA*/null", payload),
        encoding="utf8",
    )


def build(args, out):
    scene = load(args.scene)
    root = args.scene.resolve().parent
    profiles(scene, root)
    fps, frames = validate(scene)

    def sample(frame):
        return round((frame - 1) * RATE / fps)

    total = sample(frames + 1)
    prev = load(args.takes / "report.json")["takes"] if args.takes else {}
    edited = {}
    if args.cues:
        document = load(args.cues)
        if document.get("format") != "afterlight.cues/1":
            raise ValueError("Use an exported cues.json")
        edited = document["lines"]
        unknown = edited.keys() - {line["id"] for line in scene["lines"]}
        if unknown:
            raise ValueError(
                "Remove stale lines from cue edits: " + ", ".join(sorted(unknown))
            )
    studio = Studio(args.models)
    (out / "takes").mkdir()
    takes = [
        take_for(
            item, scene["cast"][item["actor"]], root, out, studio, args.takes, prev
        )
        for item in scene["lines"]
    ]
    cues, mouth, warnings = animate(scene, root, takes, fps, sample, total, edited)
    save(out / "cues.json", cues)
    save(out / "mouth.json", mouth, indent=None)
    sound = mix(scene, root, out, takes, sample, total)
    report = dict(
        format="afterlight.dialogue/1",
        fps=str(fps),
        frames=frames,
        takes={t["line"]["id"]: t["meta"] for t in takes},
        mix=sound,
        warnings=warnings,
        scene_sha256=digest(args.scene),
        mix_sha256=digest(out / "mix.wav"),
    )
    save(out / "report.json", report)
    review(out, scene, cues, report, mouth)
    for warning in warnings:
        print("Review:", warning)
    print(
        f"{len(takes)} lines, {len(scene['sounds'])} sound events, {frames} frames at {fps} fps, {total} samples"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path, nargs="?")
    parser.add_argument("--out", type=Path, help="New output directory")
    parser.add_argument(
        "--models",
        type=Path,
        default=MODELS,
        help="Directory with Kokoro graph and voices",
    )
    parser.add_argument(
        "--takes",
        type=Path,
        help="Reuse matching raw WAVs and phones from this result directory",
    )
    parser.add_argument(
        "--cues", type=Path, help="Apply edited cues.json to matching takes"
    )
    parser.add_argument("--list-voices", action="store_true")
    args = parser.parse_args()
    if args.list_voices:
        with np.load(args.models / BANK, allow_pickle=False) as bank:
            print("\n".join(sorted(bank.files)))
        return
    if not args.scene or not args.out:
        parser.error("Supply scene.json and --out, or --list-voices")
    if args.out.exists() or args.out.is_symlink():
        parser.error("Choose a new --out directory to keep earlier takes intact")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        out = Path(temp) / "result"
        out.mkdir()
        build(args, out)
        out.rename(args.out)
    print(args.out.resolve() / "review.html")


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ImportError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        ZeroDivisionError,
    ) as exc:
        raise SystemExit(f"Dialogue build failed. {exc}") from exc
