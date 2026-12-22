"""Sample Blender's evaluated pose onto the named joints in an existing GLB.

blender -b Actor.blend --python-exit-code 1 -P bake_take.py -- \
  --template Actor.glb --rig Rig --action "Reach" --out reach.json --end 120

Assumes an unscaled metre scene, an identity armature object at bind,
one identity-root glTF skin, and a neutral GLB exported from the same rig.
Joint helpers can differ. Skinning, rest geometry and morph names must agree.
Use pack_takes.py to create a new GLB playable in an ordinary glTF viewer.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector


def read_header(path):
    with path.open("rb") as f:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", f.read(20))
        if (magic, version, kind) != (b"glTF", 2, b"JSON") or path.stat().st_size != size:
            raise ValueError("Expected a binary glTF 2.0 template")
        return json.loads(f.read(length))


def transform(node):
    if "matrix" in node:
        a = node["matrix"]
        return Matrix([a[j:j+4] for j in range(0,16,4)]).transposed()
    x,y,z,w = node.get("rotation", [0,0,0,1])
    return Matrix.LocRotScale(Vector(node.get("translation", [0]*3)),
                              Quaternion((w,x,y,z)),Vector(node.get("scale",[1]*3)))


def inventory(data, rig):
    if len(data.get("skins", [])) != 1:
        raise ValueError("Provide a single-skin GLB")
    nodes = data["nodes"]
    parents = {child:i for i,node in enumerate(nodes) for child in node.get("children",[])}
    joints = set(data["skins"][0]["joints"])
    rest, hierarchy, names, shapes = {}, {}, {}, {}
    def world(i):
        if i not in rest:
            parent = parents.get(i)
            rest[i] = (world(parent) if parent is not None else Matrix.Identity(4)) @ transform(nodes[i])
        return rest[i]
    for i in sorted(joints):
        name = nodes[i]["name"]
        if name in names.values() or name not in rig.pose.bones:
            raise ValueError(f"Missing or ambiguous joint {name}")
        names[i] = name
        world(i)
    for i,name in names.items():
        p = parents.get(i)
        if p is not None and p not in joints and world(p) != Matrix.Identity(4):
            raise ValueError("A non-joint parent transforms "+name)
        hierarchy[name] = names.get(p)
    for node in nodes:
        if "skin" not in node:
            continue
        mesh = data["meshes"][node["mesh"]]
        labels = mesh.get("extras",{}).get("targetNames",[])
        if not labels:
            if mesh.get("weights"):
                raise ValueError("Export morph names on "+node["name"])
            continue
        name = node["name"]
        obj = bpy.context.scene.objects[name]
        keys = obj.data.shape_keys.key_blocks
        if set(labels) != set(keys.keys()[1:]) or len(set(labels)) != len(labels):
            raise ValueError("Morphs differ on "+name)
        shapes[name] = labels
    return {name:rest[i] for i,name in names.items()}, hierarchy, shapes


def sample(scene, rig, template, start, end, steps):
    rest, parents, shapes = inventory(template, rig)
    axis = Matrix.Rotation(-math.pi/2,4,"X")
    inv_axis = axis.inverted()
    t = {k:dict(translation=[],rotation=[],scale=[]) for k in rest}
    curves = {k:[] for k in shapes}
    blocks = {name:[scene.objects[name].data.shape_keys.key_blocks[k] for k in labels]
              for name,labels in shapes.items()}
    last = {}
    total = (end-start)*steps+1
    identity = Matrix.Identity(4)
    for index in range(total):
        frame = start + index/steps
        scene.frame_set(int(frame),subframe=frame%1)
        posed = {}
        for name, reference in rest.items():
            b = rig.pose.bones[name]
            # The evaluated displacement includes IK, constraints, driver
            # dependencies, root motion and non-exported helper ancestors.
            posed[name] = axis @ rig.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ inv_axis @ reference
        for name, world in posed.items():
            local = posed.get(parents[name],identity).inverted() @ world
            pos, rot, scale = local.decompose()
            check = Matrix.LocRotScale(pos,rot,scale)
            if max(abs(a-b) for col,row in zip(check,local) for a,b in zip(col,row)) > 1.e-5:
                raise ValueError(f"Local shear on {name} at {frame}. Bake to a rigid joint chain.")
            if name in last and last[name].dot(rot) < 0:
                rot.negate()
            last[name] = rot.copy()
            t[name]["translation"].extend(pos)
            t[name]["rotation"].extend([rot.x,rot.y,rot.z,rot.w])
            t[name]["scale"].extend(scale)
        for name,keys in blocks.items():
            curves[name].extend(0. if k.mute else float(k.value) for k in keys)
    def compact(values, width):
        # Collapse a channel only when all samples are identical. Even
        # constant non-zero channels must survive switching from another take.
        if values == values[:width]*total:
            values = values[:width]
        return [0 if value == 0 else round(value,9) for value in values]
    tracks = []
    for name, channels in t.items():
        for path,values in channels.items():
            tracks.append([name,path,compact(values,4 if path=="rotation" else 3)])
    for name,labels in shapes.items():
        tracks.append([name,"weights",compact(curves[name],len(labels))])
    return dict(schema="afterlight.take/1",fps=scene.render.fps/scene.render.fps_base,
                first=start,frames=end-start+1,substeps=steps,parents=parents,targets=shapes,tracks=tracks)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--template",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--action",help="Defaults to the rig's current action")
    p.add_argument("--rig",default="Rig")
    p.add_argument("--start",type=int)
    p.add_argument("--end",type=int)
    p.add_argument("--substeps",type=int,choices=(1,2,4,8,16,32,64,128,256),default=8)
    p.add_argument("--name",help="New clip name, defaults to the action name")
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.out.suffix.lower()!=".json" or args.out.exists():
        p.error("Use a fresh path ending in .json")
    scene = bpy.context.scene
    rig = scene.objects[args.rig]
    data = rig.animation_data
    if rig.type!="ARMATURE" or not data:
        p.error("Select an animated armature")
    if abs(scene.unit_settings.scale_length-1)>1.e-6:
        p.error("Expected a metre scene")
    start = scene.frame_start if args.start is None else args.start
    end = scene.frame_end if args.end is None else args.end
    if not 0<=start<end:
        p.error("Choose two or more frames starting at a nonnegative frame")
    original, slot = data.action, data.action_slot
    time, fraction = scene.frame_current, scene.frame_subframe
    try:
        if args.action:
            action = bpy.data.actions[args.action]
            if len(action.slots)!=1:
                p.error("Choose the desired slot in Blender and export the current action")
            data.action = action
            data.action_slot = action.slots[0]
        if data.action is None:
            p.error("No active action")
        take = sample(scene,rig,read_header(args.template),start,end,args.substeps)
        take.update(name=args.name or data.action.name,action=data.action.name,template=args.template.name)
    finally:
        if args.action:
            data.action = original
            if slot is not None:
                data.action_slot=slot
        scene.frame_set(time,subframe=fraction)
    content = json.dumps(take,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x",encoding="utf8") as f:
        f.write(content+"\n")
    print(take["name"],take["frames"],"frames",len(take["tracks"]),"tracks",args.out)


if __name__ == "__main__":
    main()
