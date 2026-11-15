#!/usr/bin/env python
"""D34 impact audit: which archived programs depend on crop pixels.

D34 changes only what a patch's cropped_image contains. Programs that never read crop
pixels (find on the full image, coordinate sorts, returning a detection) give identical
results before and after D34. A program is crop-dependent if its text calls any primitive
that reads cropped_image (verify_property, best_text_match, simple_query, compute_depth,
best_image_match, the depth helpers, crop) or calls find on a patch other than the root.
Static text analysis only; reads no result.

  python scripts/d34_impact_audit.py
"""
import glob, json, re, collections
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PIXEL_API = ["verify_property", "best_text_match", "simple_query", "compute_depth",
             "best_image_match", "depth_order", "is_behind", "is_in_front_of",
             "distance_3d", "is_between_3d", ".crop(",
             # Crop pixels or crop shape read directly (found by E18 P1, jobs 33432, 33433).
             "cropped_image", ".height", ".width"]
# exists() calls find(), so on a non-root patch it reads crop pixels too (found by E18 P1).
# Receivers may be indexed or called expressions, e.g. cars[0].find(...) (E18 P1).
FIND_ON = re.compile(r"([\w\]\)]+)\.(?:find|exists)\(")
ROOT = re.compile(r"(\w+)\s*=\s*ImagePatch\(\s*\w+\s*\)")  # whole image only; ImagePatch(img, left=...) is a crop


def classify(prog):
    used = [k for k in PIXEL_API if k in prog]
    receivers = set(FIND_ON.findall(prog))
    roots = set(ROOT.findall(prog)) | {"image_patch"}
    nested = bool(receivers - roots)
    return used, nested


def main():
    files = sorted(glob.glob(str(REPO / "results/phase1_programs/*.jsonl")))
    files += sorted(glob.glob(str(REPO / "results/e17/s4_programs/test_*_programs.jsonl")))
    out = {}
    print(f"{'programs file':78s} {'n':>6s} {'crop-dep':>9s} {'%':>6s}  top primitives")
    for f in files:
        n = dep = 0
        prim = collections.Counter()
        for l in open(f):
            r = json.loads(l)
            used, nested = classify(r.get("program", ""))
            n += 1
            if used or nested:
                dep += 1
                prim.update(used)
                prim["nested_find"] += nested
        name = Path(f).name
        out[name] = {"n": n, "crop_dependent": dep, "share": dep / n if n else 0.0, "primitives": dict(prim)}
        top = ", ".join(f"{k} {v}" for k, v in prim.most_common(3))
        print(f"{name[-78:]:78s} {n:6d} {dep:9d} {100*dep/max(1,n):6.1f}  {top}")
    dest = REPO / "results/d34"
    dest.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(dest / "impact_audit.json", "w"), indent=1)
    print(f"\nwritten {dest / 'impact_audit.json'}")


if __name__ == "__main__":
    main()
