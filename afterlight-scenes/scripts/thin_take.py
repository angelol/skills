"""Keep only the keys each channel needs, against a dense Blender bake.

python3 thin_take.py dense.json --out compact.json
Requires NumPy. All tolerances are absolute, per channel. Whole-body
vertex errors accumulate through ancestors. Check the resulting skin.
"""
import argparse
import json
import math
from pathlib import Path
import numpy as np


def refine(values, mode, tolerance):
    """Subdivide a channel at its largest interpolation error.

    Work on the float32 samples used for playback. Check the quaternion
    chord against a spherical interpolant with continuous signs. Refuse to
    shortcut a half turn. Never let a negative dot reverse a turn.
    """
    def norm(v):
        return np.sqrt(np.einsum("ij,ij->i",v,v))
    rotation = mode == "rotation"
    length = len(values)
    if rotation:
        sizes = norm(values)
        if np.max(abs(sizes-1)) > 1e-4:
            raise ValueError("Non-unit rotation")
        values = values / sizes[:,None]
        if ((values[1:]*values[:-1]).sum(axis=1)<0).any():
            raise ValueError("Non-continuous quaternion signs")
    def error(diff):
        if mode == "weights":
            return np.max(abs(diff),axis=1)
        return norm(diff)
    worst = float(error(values-values[0]).max())
    if worst <= tolerance:
        return [0],worst
    chosen=[0,length-1]
    pending=[(0,length-1)]
    deviation=0.
    while pending:
        i,j=pending.pop()
        if j<=i+1:
            continue
        a,b=values[i],values[j]
        t=(np.arange(1,j-i,dtype=np.float64)/(j-i))[:,None]
        if rotation:
            cosine=float(np.clip(a@b,-1.,1.))
            if cosine<0:
                k=(i+j)//2
                chosen.append(k)
                pending.extend([(i,k),(k,j)])
                continue
            if cosine<.99999:
                angle=math.acos(cosine)
                predicted=(np.sin((1-t)*angle)*a+np.sin(t*angle)*b)/math.sin(angle)
            else:
                predicted=a+(b-a)*t
                predicted/=norm(predicted)[:,None]
        else:
            predicted=a+(b-a)*t
        dist=error(values[i+1:j]-predicted)
        index=int(dist.argmax())
        peak=float(dist[index])
        if peak>tolerance:
            # Pick the centre of a long flat maximum to avoid quadratic
            # behaviour on alternating signals.
            middle=(j-i-2)//2
            if dist[middle]>=.99*peak and dist[middle]>tolerance:index=middle
            k=i+index+1
            chosen.append(k)
            pending.extend([(i,k),(k,j)])
        else:
            deviation=max(peak,deviation)
    return sorted(chosen),deviation


def thin(take,limits):
    if take["schema"]!="afterlight.take/1":
        raise ValueError("Expected a dense bake from bake_take.py")
    if not all(math.isfinite(x) and x>0 for x in limits.values()):
        raise ValueError("Use positive finite tolerances")
    total=(take["frames"]-1)*take["substeps"]+1
    data=[]
    stats={k:dict(tolerance=t,keys=0,max_error=0.) for k,t in limits.items()}
    for label,kind,samples in take["tracks"]:
        width=len(take["targets"][label]) if kind=="weights" else 4 if kind=="rotation" else 3
        values=np.asarray(samples,dtype=np.float32).reshape(-1,width).astype(float)
        if len(values) not in (1,total) or not np.isfinite(values).all():
            raise ValueError(f"Inconsistent track {label} {kind}")
        ids,error=refine(values,kind,limits[kind])
        track=[label,kind,[v for i in ids for v in samples[i*width:i*width+width]]]
        if len(ids) not in (1,total):track.append(ids)
        data.append(track)
        stats[kind]["keys"]+=len(ids)
        stats[kind]["max_error"]=max(stats[kind]["max_error"],error)
    return dict(take,schema="afterlight.take/2",tracks=data,reduction=stats)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--metres",type=float,default=.00000038,help="Local translation distance")
    p.add_argument("--quaternion",type=float,default=.00000045,help="Unit quaternion chord")
    p.add_argument("--scale",type=float,default=.00000056,help="Local scale vector distance")
    p.add_argument("--weight",type=float,default=.000013,help="Largest individual morph difference")
    opt=p.parse_args()
    if opt.out.exists() or opt.out.suffix.lower()!=".json":
        p.error("Choose an unused JSON path")
    take=json.loads(opt.source.read_text(encoding="utf8"))
    compact=thin(take,dict(translation=opt.metres,rotation=opt.quaternion,
                           scale=opt.scale,weights=opt.weight))
    with opt.out.open("x",encoding="utf8") as f:
        json.dump(compact,f,ensure_ascii=False,separators=(",",":"),allow_nan=False)
        f.write("\n")
    print(opt.out, opt.source.stat().st_size, "to", opt.out.stat().st_size, "bytes")
    print(json.dumps(compact["reduction"],indent=2))


if __name__=="__main__":
    main()
