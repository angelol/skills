"""Blender 5.2. Bake mouth.json onto copies of the active actions and save a new file."""

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import sys
import bpy


def target(kind, name, track):
    controls = track["channels"] + track.get("mask_on_seal", [])
    obj = bpy.context.scene.objects.get(name)
    if obj is None:
        raise ValueError("Missing object " + name)
    if kind == "mesh":
        owner = getattr(obj.data, "shape_keys", None)
        if not owner or not owner.use_relative:
            raise ValueError("Expected relative shape keys on " + name)
        paths = [owner.key_blocks[c].path_from_id("value") for c in controls]
    else:
        owner = obj
        paths = []
        for c in controls:
            if type(obj.get(c)) is not float:
                raise ValueError(f"Expected a float custom property {name}[{c}]")
            paths.append('["' + bpy.utils.escape_identifier(c) + '"]')
    return owner, paths


def action_bag(owner, paths):
    ad = owner.animation_data_create()
    if any(driver.data_path in paths for driver in ad.drivers):
        raise ValueError(
            "A requested speech control is driven. Animate its source controller instead."
        )
    if ad.use_nla and any(not track.mute and track.strips for track in ad.nla_tracks):
        raise ValueError(
            "Isolate or bake the active NLA stack before adding speech to " + owner.name
        )
    if ad.action:
        if ad.action_influence != 1 or ad.action_blend_type != "REPLACE":
            raise ValueError(
                "Use an active action at full influence with Replace blending"
            )
        if (
            not ad.action_slot
            or len(ad.action.layers) != 1
            or len(ad.action.layers[0].strips) != 1
        ):
            raise ValueError("Use a single active layer and strip for " + owner.name)
        index = list(ad.action.slots).index(ad.action_slot)
        action = ad.action.copy()
        slot = action.slots[index]
        strip = action.layers[0].strips[0]
        bag = strip.channelbag(slot, ensure=True)
    else:
        action = bpy.data.actions.new(owner.name + " performance")
        slot = action.slots.new(owner.id_type, owner.name)
        strip = action.layers.new("Speech").strips.new(type="KEYFRAME")
        bag = strip.channelbags.new(slot)
    action.name = owner.name + " | Dialogue"
    ad.action = action
    ad.action_slot = slot
    return bag


def apply(owner, paths, track, fps):
    bag = action_bag(owner, paths)
    keys = track["keys"]
    original = {c.data_path: c for c in bag.fcurves if c.data_path in paths}
    times = [1 + row[0] * fps for row in keys]
    if not times or any(b - a < 0.0001 for a, b in zip(times, times[1:])):
        raise ValueError("Speech keys too close or not in time order")
    for i, path in enumerate(paths):
        old = original.get(path)
        if i < len(track["channels"]):
            values = [row[i + 1] for row in keys]
        else:
            # Evaluate existing expression on the same subframes as the speech mask.
            if old and old.mute:
                raise ValueError(
                    "Unmute or remove the expression before masking " + path
                )
            base = float(owner.path_resolve(path))
            values = [
                (old.evaluate(t) if old else base) * (1 - seal)
                for t, seal in zip(times, track["seal"], strict=True)
            ]
        if old:
            bag.fcurves.remove(old)
        curve = bag.fcurves.new(path, index=0, group_name="Speech")
        points = curve.keyframe_points
        points.add(len(times))
        coords = []
        for frame, value in zip(times, values):
            if not -0.000001 <= value <= 1.000001:
                raise ValueError("Bad weight for " + path)
            coords.extend((frame, max(0, min(value, 1))))
        points.foreach_set("co", coords)
        for p in points:
            p.interpolation = "LINEAR"
        curve.update()
        if len(points) != len(times):
            raise ValueError(
                "Blender merged keys on " + path + ". Check timing precision"
            )
    print("Speech", owner.name, len(paths), "controls", len(times), "samples")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("track", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--rig", action="append", default=[], metavar="ACTOR=OBJECT")
    cli.add_argument("--mesh", action="append", default=[], metavar="ACTOR=OBJECT")
    cli.add_argument("--mix", type=Path, help="Add a WAV at frame 1")
    cli.add_argument(
        "--mute-existing",
        action="store_true",
        help="Mute other audio strips in the output copy",
    )
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    doc = json.loads(args.track.read_text(encoding="utf8"))
    scene = bpy.context.scene
    fps = float(Fraction(doc["fps"]))
    out = args.out.resolve()
    if out.exists() or args.out.is_symlink() or out.suffix.lower() != ".blend":
        cli.error("Choose a new .blend path")
    if doc["format"] != "afterlight.mouth/1" or not math.isclose(
        scene.render.fps / scene.render.fps_base, fps, rel_tol=1e-6
    ):
        cli.error(
            "The scene rate must match mouth.json. Set it before applying animation."
        )
    if not args.rig and not args.mesh:
        cli.error("Provide --rig or --mesh")
    if args.mute_existing and not args.mix:
        cli.error("Use --mute-existing with --mix")
    used = set()
    for kind, bindings in [("rig", args.rig), ("mesh", args.mesh)]:
        for binding in bindings:
            actor, name = binding.split("=", 1)
            track = doc["actors"][actor]
            owner, paths = target(kind, name, track)
            if owner in used:
                cli.error("Bind each animated data block only once")
            used.add(owner)
            apply(owner, paths, track, fps)
    scene.frame_start, scene.frame_end = 1, doc["frames"]
    if args.mix:
        import wave

        with wave.open(str(args.mix), "rb") as wav:
            if (wav.getframerate(), wav.getnframes()) != (doc["rate"], doc["samples"]):
                cli.error("Use the PCM mix matching the track duration")
        seq = scene.sequence_editor_create()
        others = [s for s in seq.strips_all if s.type == "SOUND" and not s.mute]
        if others and not args.mute_existing:
            cli.error(
                "Shot already has audio. Use --mute-existing to mute it in this copy."
            )
        for strip in others:
            strip.mute = True
        channel = 1 + max([strip.channel for strip in seq.strips] or [0])
        seq.strips.new_sound("Dialogue mix", str(args.mix.resolve()), channel, 1)
        scene.sync_mode = "AUDIO_SYNC"
        scene.use_audio_scrub = True
    scene.frame_set(1)
    out.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.wm.save_as_mainfile(
        filepath=str(out), copy=True, relative_remap=True
    )
    if "FINISHED" not in result or not out.is_file():
        raise RuntimeError("Could not save speech scene")
    print("Saved", out)


if __name__ == "__main__":
    main()
