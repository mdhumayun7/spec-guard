#!/usr/bin/env python
"""E35: depth sign and depth ordering on ground-truth boxes, MiDaS against Depth Anything V2 (registered in
docs/experiments.md before the run).

Rows: every RefCOCO testA and RefCOCO+ testA referent whose first expression contains a nearness word
(closest, nearest, closer) or a farness word (farthest, furthest), and whose image holds at least two
ground-truth COCO annotations of the target's category. Candidates are those ground-truth boxes; no detector is
in the path, so the measurement isolates depth.

For each depth model and each row, the candidate chosen is the nearest (or farthest) by depth, measured two ways:
  crop   - compute_depth on the cropped patch, the path the ImagePatch API uses
  region - depth_of_region on one whole-image depth map
and also with the sign flipped (the choice an un-inverted signal would make). Chance is the mean of 1/n.
Correct: the chosen annotation is the target annotation.

Control (runs before any result is written): same rows for both models; every crop is non-empty; the sign
convention of each model, read from the depth map of the first image, is near = larger raw value (as job 32875).

Usage: python scripts/e35_depth_gt.py  -> results/e35/e35_depth_gt.json
(GPU by default; E35_DEVICE=cpu runs on CPU, deviation D41)
"""
import glob
import json
import os
import pickle
import random
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
DATA = Path(os.environ.get("SG_DATA", REPO / "data"))
OUT = REPO / "results/e35/e35_depth_gt.json"
MODELS = [("midas", "Intel/dpt-hybrid-midas"), ("dav2", "depth-anything/Depth-Anything-V2-Large-hf")]
NEAR, FAR = ("closest", "nearest", "closer"), ("farthest", "furthest")
SPLITS = [("refcoco", "refcoco"), ("refcoco+", "refcocop")]
B, SEED = 2000, 0


def rows():
    out = []
    for folder, tag in SPLITS:
        vdir = DATA / "refcoco" / folder
        rf = sorted(glob.glob(str(vdir / "refs(*).p")), key=lambda x: ("unc" not in os.path.basename(x), x))[0]
        refs = pickle.load(open(rf, "rb"))
        inst = json.load(open(vdir / "instances.json"))
        ann = {a["id"]: a for a in inst["annotations"]}
        img = {i["id"]: i for i in inst["images"]}
        by_img_cat = {}
        for a in inst["annotations"]:
            by_img_cat.setdefault((a["image_id"], a["category_id"]), []).append(a)
        for r in refs:
            if r.get("split") != "testA":
                continue
            q = r["sentences"][0]["sent"].lower()
            words = set(q.replace(",", " ").split())
            near, far = bool(words & set(NEAR)), bool(words & set(FAR))
            if near == far:
                continue
            a = ann[r["ann_id"]]
            cands = by_img_cat.get((a["image_id"], a["category_id"]), [])
            if len(cands) < 2 or any(c["bbox"][2] < 8 or c["bbox"][3] < 8 for c in cands):
                continue                           # the wrapper returns no depth for a patch under 8 px
            out.append({"split": tag, "ref_id": r["ref_id"], "query": q, "want": "near" if near else "far",
                        "file": img[a["image_id"]]["file_name"], "target": a["id"],
                        "cands": [(c["id"], c["bbox"]) for c in cands]})
    return out


def choose(depths, want, flip=False):
    order = np.argsort(depths)                     # larger = further after the wrapper's inversion
    near_first = order if not flip else order[::-1]
    return int(near_first[0] if want == "near" else near_first[-1])


def boot(vals, b=B, seed=SEED):
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
    return [100.0 * sum(vals) / n, 100.0 * means[int(0.025 * b)], 100.0 * means[int(0.975 * b) - 1]]


def main():
    device = os.environ.get("E35_DEVICE", "cuda:0")
    if device.startswith("cuda"):
        assert torch.cuda.is_available(), "no GPU (set E35_DEVICE=cpu to run on CPU, D41)"
    else:
        torch.set_num_threads(int(os.environ.get("SLURM_CPUS_PER_TASK", "8")))
    from specguard.tools.legacy.depth import DepthModel
    R = rows()
    assert R, "no eligible rows"
    print(f"eligible rows: {len(R)}  ({sum(r['split']=='refcoco' for r in R)} RefCOCO, "
          f"{sum(r['split']=='refcocop' for r in R)} RefCOCO+)")
    res = {"rows": len(R), "models": {}}
    per_row = {}
    for key, ckpt in MODELS:
        dm = DepthModel({"depth_model": ckpt, "device": device, "depth_center_fraction": 0.5})
        hits = {"crop": [], "region": [], "crop_flip": [], "region_flip": []}
        chance = []
        sign_checked = False
        for r in R:
            pil = Image.open(DATA / "coco/train2014" / r["file"]).convert("RGB")
            W, H = pil.size
            t = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
            if not sign_checked:                   # control: raw map larger at the bottom (nearer floor)
                m = dm.depth_map_for(t)
                assert m[2 * m.shape[0] // 3:].mean() > m[: m.shape[0] // 3].mean(), f"{key}: sign differs from job 32875"
                sign_checked = True
            ids = [c[0] for c in r["cands"]]
            dcrop, dreg = [], []
            for _, (x, y, w, h) in r["cands"]:
                x0, y0, x1, y1 = int(x), int(y), int(x + w), int(y + h)
                crop = t[:, y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)]
                assert crop.numel() > 0
                dcrop.append(dm.compute_depth(crop))
                dreg.append(dm.depth_of_region(t, (x0, H - y1, x1, H - y0), (W, H)))
            assert None not in dcrop and None not in dreg, f"no depth on row {r['ref_id']}"
            tgt = ids.index(r["target"])
            for name, d in (("crop", dcrop), ("region", dreg)):
                hits[name].append(int(choose(d, r["want"]) == tgt))
                hits[name + "_flip"].append(int(choose(d, r["want"], flip=True) == tgt))
            chance.append(1.0 / len(ids))
            per_row.setdefault(r["ref_id"], {})[key] = {k: v[-1] for k, v in hits.items()}
        res["models"][key] = {"checkpoint": ckpt, **{k: boot(v) for k, v in hits.items()}}
        res["chance"] = [100.0 * sum(chance) / len(chance)]
        del dm
        if device.startswith("cuda"):
            torch.cuda.empty_cache()
    a, b = [per_row[r["ref_id"]]["dav2"]["crop"] for r in R], [per_row[r["ref_id"]]["midas"]["crop"] for r in R]
    res["dav2_minus_midas_crop"] = boot([x - y for x, y in zip(a, b)])
    a, b = [per_row[r["ref_id"]]["dav2"]["region"] for r in R], [per_row[r["ref_id"]]["midas"]["region"] for r in R]
    res["dav2_minus_midas_region"] = boot([x - y for x, y in zip(a, b)])
    assert all(set(v) == {"midas", "dav2"} for v in per_row.values()), "rows differ between models"
    res["device"] = device
    res["control"] = "passed"
    res["note"] = "values are percent: [point, 2.5th, 97.5th]; row bootstrap 2000 draws, seed 0"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"summary": res, "per_row": per_row}, open(OUT, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
