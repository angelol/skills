"""Append motion sampled by bake_take.py to an unchanged skinned GLB.

python3 pack_takes.py Actor.glb reach.json sit.json --out Animated.glb
Requires Python 3.10+. The input and output are separate. Run a glTF
validator and an independent pose check on the result.
"""
import argparse
import json
import math
from pathlib import Path
import struct


def read_glb(path):
    raw = path.read_bytes()
    magic, version, length, size, kind = struct.unpack_from("<4sIII4s",raw)
    if (magic,version,kind)!=(b"glTF",2,b"JSON") or length!=len(raw):
        raise ValueError("Expected binary glTF 2.0")
    data=json.loads(raw[20:20+size])
    num, kind=struct.unpack_from("<I4s",raw,20+size)
    if kind!=b"BIN\0" or len(data["buffers"])!=1 or num!=len(raw)-28-size:
        raise ValueError("Use a single embedded BIN chunk")
    if len(data.get("skins",[]))!=1:
        raise ValueError("Expected one skin")
    return data, bytearray(raw[28+size:])


def write_glb(path, data, binary):
    data["buffers"][0]["byteLength"]=len(binary)
    header=json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    header+=b" "*(-len(header)%4)
    with path.open("xb") as f:
        f.write(struct.pack("<4sIII4s",b"glTF",2,len(header)+len(binary)+28,len(header),b"JSON"))
        f.write(header)
        f.write(struct.pack("<I4s",len(binary),b"BIN\0"))
        f.write(binary)


def append_take(data, binary, take):
    if take.get("schema") not in {"afterlight.take/1","afterlight.take/2"}:
        raise ValueError("Expected a take from bake_take.py")
    name=take["name"]
    clips=data.setdefault("animations",[])
    if not name or any(c.get("name")==name for c in clips):
        raise ValueError(f"Missing or repeated clip name {name!r}")
    length, fps, step=take["frames"],take["fps"],take["substeps"]
    if not (2<=length<=100000 and 0<fps<=1000 and step in [1,2,4,8,16,32,64,128,256]):
        raise ValueError("Invalid timing")
    n=(length-1)*step+1
    nodes=data["nodes"]
    joints=set(data["skins"][0]["joints"])
    index={}
    expected=set()
    parents={child:i for i,node in enumerate(nodes) for child in node.get("children",[])}
    for i,node in enumerate(nodes):
        label=node.get("name")
        if i in joints:
            parent=parents.get(i)
            p=nodes[parent]["name"] if parent in joints else None
            if take["parents"][label]!=p:
                raise ValueError("Parent mismatch on "+label)
            expected.update((label,k) for k in ("translation","rotation","scale"))
        elif "skin" in node:
            targets=data["meshes"][node["mesh"]].get("extras",{}).get("targetNames",[])
            if not targets:
                continue
            if targets!=take["targets"][label]:
                raise ValueError("Morph order mismatch on "+label)
            expected.add((label,"weights"))
        else:
            continue
        if label in index:
            raise ValueError("Duplicate node name "+label)
        index[label]=i

    def buffer(values, width=1, limits=False):
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Non-finite animation samples")
        raw=struct.pack(f"<{len(values)}f",*values)
        view=dict(buffer=0,byteLength=len(raw),byteOffset=len(binary))
        binary.extend(raw)
        acc=dict(bufferView=len(data["bufferViews"]),componentType=5126,
                 count=len(values)//width,type={1:"SCALAR",3:"VEC3",4:"VEC4"}[width])
        if limits:
            acc.update(min=[values[0]],max=[struct.unpack_from("<f",raw,len(raw)-4)[0]])
        data["bufferViews"].append(view)
        data["accessors"].append(acc)
        return len(data["accessors"])-1

    inputs={}
    clip=dict(name=name,channels=[],samplers=[])
    reached_end=False
    for track in take["tracks"]:
        if len(track) not in (3,4) or len(track)==4 and take["schema"]!="afterlight.take/2":
            raise ValueError("Unexpected track format")
        label,path,values=track[:3]
        ticks=track[3] if len(track)==4 else None
        if (label,path) not in expected:
            raise ValueError(f"Unexpected target {label} {path}")
        expected.remove((label,path))
        width=len(take["targets"][label]) if path=="weights" else 4 if path=="rotation" else 3
        if ticks is None:
            if len(values) not in {width,n*width}:
                raise ValueError("Sample count mismatch on "+label)
            count=len(values)//width
            time_key=count
        else:
            if (not isinstance(ticks,list) or not 2<=len(ticks)<=n or ticks[0]!=0 or ticks[-1]!=n-1
                    or not all(type(t) is int for t in ticks)
                    or any(a>=b for a,b in zip(ticks,ticks[1:])) or len(values)!=len(ticks)*width):
                raise ValueError("Invalid sample indices on "+label)
            count=len(ticks)
            time_key=tuple(ticks)
        reached_end |= count>1
        if path=="rotation":
            for i in range(0,len(values),4):
                if abs(math.hypot(*values[i:i+4])-1)>.0001:
                    raise ValueError("Invalid quaternion on "+label)
        if time_key not in inputs:
            timeline=ticks if ticks is not None else range(count)
            inputs[time_key]=buffer([i/(step*fps) for i in timeline],limits=True)
        output=buffer(values,1 if path=="weights" else width)
        clip["channels"].append(dict(sampler=len(clip["samplers"]),target=dict(node=index[label],path=path)))
        clip["samplers"].append(dict(input=inputs[time_key],output=output,interpolation="LINEAR"))
    if expected or not reached_end:
        raise ValueError("Incomplete or completely static action")
    clips.append(clip)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("template",type=Path)
    p.add_argument("takes",nargs="+",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.out.exists() or args.out.suffix.lower()!=".glb":
        p.error("Choose a fresh output path ending in .glb")
    data,binary=read_glb(args.template)
    for path in args.takes:
        append_take(data,binary,json.loads(path.read_text(encoding="utf8")))
    write_glb(args.out,data,binary)
    print(args.out,[a["name"] for a in data["animations"]])


if __name__=="__main__":
    main()
