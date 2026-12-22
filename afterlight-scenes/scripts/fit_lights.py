"""Fit relative light controls from single-parameter trial renders.

python3 fit_lights.py trials.json --out suggested.json
python3 fit_lights.py trials.json --verify new.png --out measured.json

Paths inside the job are relative to the JSON. Use the same crop and view
transform for every render. Geometry, framing and exposure stay fixed.
Requires NumPy, SciPy and Pillow. See references/character-performance.md.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import least_squares


def read_patches(path, boxes, resolution):
    with Image.open(path) as im:
        width, height = im.size
        sx, sy = width / resolution[0], height / resolution[1]
        if abs(sx / sy - 1) > .01:
            raise ValueError(f"Different aspect ratio on {path}")
        rgb = np.asarray(im.convert("RGB"), dtype=np.float64)
    rows = []
    for x, y, w, h in boxes:
        x0, x1 = round((x-w)*sx), round((x+w)*sx)
        y0, y1 = round((y-h)*sy), round((y+h)*sy)
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError(f"Bad box {(x,y,w,h)} on {path}")
        rows.append(rgb[y0:y1, x0:x1].mean(axis=(0, 1)))
    return np.asarray(rows)


def estimate(job, verify=None):
    data = json.loads(job.read_text())
    lamps, regions = data["controls"], data["regions"]
    if not lamps or not regions:
        raise ValueError("Supply at least one control and measured region")
    labels = [v["name"] for v in lamps]
    names = [v["name"] for v in regions]
    if len(set(labels)) != len(labels) or len(set(names)) != len(names):
        raise ValueError("Give each light control and region a unique name")
    def values(field):
        return np.array([c[field] for c in lamps], dtype=np.float64)
    lo, hi, base, delta = map(values, ["min", "max", "base", "step"])
    centre = np.array([c.get("prior",c["base"]) for c in lamps])
    penalty = np.array([c.get("penalty",10.) for c in lamps])
    weight = np.array([r.get("weight",1.) for r in regions])
    assess = np.array([bool(r.get("check",False)) for r in regions])
    if (np.any(lo >= hi) or np.any(base < lo) or np.any(base > hi)
            or np.any(delta == 0) or np.any(penalty < 0)
            or np.any(weight <= 0) or np.all(assess)):
        raise ValueError("Check bounds, base, perturbations, penalties and usable regions")
    ref_boxes = [r["box"] for r in regions]
    boxes = [r.get("sample", r["box"]) for r in regions]
    dims = data["size"]
    if len(dims) != 2 or min(dims) <= 0:
        raise ValueError("Use a positive width and height for size")
    def measure(path):
        return read_patches(job.parent / path, boxes, dims)
    target = read_patches(job.parent / data["reference"], ref_boxes, dims)
    original = measure(data["baseline"])
    response = np.stack([(measure(c["render"])-original)/step
                         for c,step in zip(lamps,delta)])
    def predict(x):
        return original + np.tensordot(x-base,response,axes=1)
    def residual(x):
        diff = (predict(x)-target)*weight[:,None]
        return np.r_[diff[~assess].ravel(), penalty*(x-centre)]
    if not np.isfinite(residual(base)).all():
        raise ValueError("Non-finite measurements or settings")
    opt = least_squares(residual,base,bounds=(lo,hi),loss="soft_l1",f_scale=12.)
    if not opt.success:
        raise ValueError(opt.message)
    def score(image):
        error = np.abs(image-target)
        return dict(fit=float(error[~assess].mean()),
                    check=float(error[assess].mean()) if assess.any() else None,
                    overall=float(error.mean()), rgb=image.round(3).tolist())
    jac = response[:,~assess].reshape(len(lamps),-1)
    rank = int(np.linalg.matrix_rank(jac))
    out = dict(metric="Unweighted mean absolute difference of patch means, 8-bit RGB",
               settings=dict(zip(labels,opt.x.tolist())), regions=names,
               check_regions=[n for i,n in enumerate(names) if assess[i]],
               target=target.round(3).tolist(), before=score(original),
               estimate=score(predict(opt.x)), response_rank=rank,
               bounds_reached=[n for i,n in enumerate(labels) if opt.active_mask[i]])
    if rank < len(labels):
        out["warning"] = "Controls have dependent responses. Combine lights or choose more regions."
    if verify:
        out["measured"] = score(read_patches(verify,boxes,dims))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job",type=Path)
    parser.add_argument("--verify",type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    result = json.dumps(estimate(args.job,args.verify),indent=2,allow_nan=False)+"\n"
    if args.out:
        if args.out.suffix.lower() != ".json":
            parser.error("Use a new .json report path")
        with args.out.open("x") as f:
            f.write(result)
    else:
        print(result,end="")


if __name__ == "__main__":
    main()
