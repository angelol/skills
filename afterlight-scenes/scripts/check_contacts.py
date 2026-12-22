"""Report surface intersections between named evaluated meshes in a Blender scene.

Run with Blender, for example
blender -b --disable-autoexec scene.blend --python-exit-code 1 -P check_contacts.py -- \
  --pair "Eye.L" "Upper lid.L" --start 1 --end 24 --substeps 2 --out contacts.json
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree


def evaluate(obj, graph):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        raise ValueError(f"No evaluated mesh on {obj.name}")
    try:
        # FromObject trees use the object's local coordinates. Bake both into
        # the same space, including nonuniform object scale, after the modifiers.
        mesh.calc_loop_triangles()
        m = evaluated.matrix_world
        pts = [m @ v.co for v in mesh.vertices]
        if not pts or not len(mesh.loop_triangles):
            raise ValueError(f"Empty geometry on {obj.name}")
        if not all(math.isfinite(n) for p in pts for n in p):
            raise ValueError(f"Invalid world coordinate on {obj.name}")
        tris = [tuple(t.vertices) for t in mesh.loop_triangles]
        return BVHTree.FromPolygons(pts, tris, all_triangles=True)
    finally:
        evaluated.to_mesh_clear()


def audit(scene, pairs, start, end, steps):
    if end < start or steps < 1:
        raise ValueError("Provide an increasing frame range and at least one sample per frame")
    names = sorted({name for pair in pairs for name in pair})
    for name in names:
        if name not in scene.objects or scene.objects[name].type != "MESH":
            raise ValueError(f"Missing mesh {name!r}")
    if any(a == b for a, b in pairs):
        raise ValueError("Self-intersection requires an adjacency filter")
    report = dict(
        file=bpy.data.filepath,
        scene=scene.name,
        start=start,
        end=end,
        substeps=steps,
        samples=(end - start) * steps + 1,
        pairs=pairs,
        contacts=[],
    )
    graph = bpy.context.evaluated_depsgraph_get()
    saved = scene.frame_current, scene.frame_subframe
    try:
        for tick in range(start * steps, end * steps + 1):
            frame, fraction = divmod(tick, steps)
            scene.frame_set(frame, subframe=fraction / steps)
            trees = {name: evaluate(scene.objects[name], graph) for name in names}
            for a, b in pairs:
                hits = trees[a].overlap(trees[b])
                if hits:
                    report["contacts"].append(
                        dict(frame=tick / steps, objects=[a, b], count=len(hits), example=hits[0])
                    )
    finally:
        scene.frame_set(saved[0], subframe=saved[1])
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pair", action="append", nargs=2, required=True, metavar=("A", "B"))
    p.add_argument("--start", type=int, default=bpy.context.scene.frame_start)
    p.add_argument("--end", type=int, default=bpy.context.scene.frame_end)
    p.add_argument("--substeps", type=int, default=1)
    p.add_argument("--out", type=Path)
    p.add_argument("--require-clear", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    report = audit(bpy.context.scene, args.pair, args.start, args.end, args.substeps)
    data = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        args.out.write_text(data + "\n", encoding="utf-8")
    else:
        print(data)
    print(f"{report['samples']} samples, {len(args.pair)} mesh pairs, {len(report['contacts'])} overlaps")
    if args.require_clear and report["contacts"]:
        raise ValueError("Unexpected triangle overlap")


if __name__ == "__main__":
    main()
