#!/usr/bin/env python
"""E30 and E31 manifests (written before any run; docs/experiments.md, E30 and E31 registration).

E30, gRefCOCO (GREC; Liu et al., CVPR 2023): every expression of testA and testB, one row per
sentence, with its ground-truth box set (zero, one or several boxes; COCO bbox xywh -> xyxy pixels)
from instances.json, and the COCO train2014 image it refers to. The expression is the "sent" field,
as read by the reference loader grefer.py. Nothing from train or val is used.
E31, Ref-Adv-s (Dong et al., ICLR 2026; the 1,142 released cases): expression "normal_caption",
ground truth "solution" (xyxy pixels, checked against normalized_solution on 0 to 1000), the image
written once from the parquet to images/<image_file>, distractor count, negation flag, source.

Needs pandas for the parquet (run with the base Anaconda python; no model is loaded):
  python scripts/e30_e31_manifest.py --store /home/mazaveri/hpc-prog/humayun/vipergpt_store
Writes eval/sample_ids/e30_grefcoco_{testA,testB}.jsonl and eval/sample_ids/e31_refadv_s.jsonl.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def grefcoco(store, out, splits=("testA", "testB")):
    d = store / "data/grefcoco"
    refs = json.load(open(d / "grefs(unc).json"))
    inst = json.load(open(d / "instances.json"))
    anns = {a["id"]: a for a in inst["annotations"]}
    imgs = {i["id"]: i for i in inst["images"]}
    coco = store / "data/coco/train2014"
    for split in splits:
        rows, c = [], Counter()
        for r in refs:
            if r["split"] != split:
                continue
            ids = [a for a in (r["ann_id"] if isinstance(r["ann_id"], list) else [r["ann_id"]]) if a not in (-1, None)]
            gt = []
            for a in ([] if r["no_target"] else ids):
                x, y, w, h = anns[a]["bbox"]
                gt.append([x, y, x + w, y + h])
            im = imgs[r["image_id"]]
            assert im["file_name"] == r["file_name"], r["ref_id"]
            for s in r["sentences"]:
                rows.append({"id": f"grefcoco_{split}_{r['ref_id']}_{s['sent_id']}", "ref_id": r["ref_id"], "sent_id": s["sent_id"],
                             "image": str(coco / r["file_name"]), "width": im["width"], "height": im["height"],
                             "expression": s["sent"], "gt": gt, "n_targets": len(gt)})
                c["none" if not gt else "single" if len(gt) == 1 else "multiple"] += 1
        missing = sum(1 for x in {r["image"] for r in rows} if not Path(x).exists())
        p = out / f"e30_grefcoco_{split}.jsonl"
        with open(p, "w") as f:
            for x in rows:
                f.write(json.dumps(x) + "\n")
        print(f"E30 {split}: {len(rows)} expressions, {dict(c)}, images missing: {missing} -> {p}")


def refadv(store, out):
    import pandas as pd
    d = store / "data/refadv_s"
    df = pd.read_parquet(d / "data/train-00000-of-00001.parquet")
    (d / "images").mkdir(exist_ok=True)
    rows, maxdev = [], 0.0
    for _, r in df.iterrows():
        f = d / "images" / r["image_file"]
        if not f.exists():
            f.write_bytes(r["image"]["bytes"])
        W, H = int(r["width"]), int(r["height"])
        box = [float(v) for v in r["solution"]]
        ns = [float(v) for v in r["normalized_solution"]]
        # E31 amendment 1: normalized_solution is a rounded 0-1000 copy made with a slightly different
        # scale (up to about 2 units, about 2 px, on 91 rows); solution is the pixel box. Tolerance 2.5
        # units; the box is clipped to the image to remove float overshoot (e.g. 768.0000000000001).
        dev = max(abs(box[i] / (W if i % 2 == 0 else H) * 1000 - ns[i]) for i in range(4))
        maxdev = max(maxdev, dev)
        assert dev <= 2.5, (r["row_idx"], dev)
        box = [min(max(box[0], 0.0), W), min(max(box[1], 0.0), H), min(max(box[2], 0.0), W), min(max(box[3], 0.0), H)]
        assert box[0] < box[2] and box[1] < box[3], r["row_idx"]
        rows.append({"id": f"refadv_{int(r['row_idx']):04d}", "image": str(f), "width": W, "height": H,
                     "expression": r["normal_caption"], "gt": [box], "n_targets": 1, "distractors": int(r["distractors"]),
                     "negation": bool(r["use_negation"]), "source": r["image_source"], "human_authored": bool(r["human_authored"])})
    p = out / "e31_refadv_s.jsonl"
    with open(p, "w") as fh:
        for x in rows:
            fh.write(json.dumps(x) + "\n")
    print(f"E31: largest box vs normalized_solution deviation {maxdev:.2f} units of 1000")
    print(f"E31: {len(rows)} rows, negation {sum(x['negation'] for x in rows)}, sources {dict(Counter(x['source'] for x in rows))} -> {p}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--grefcoco-splits", default="testA,testB", help="E32 adds val (confirmation split)")
    ap.add_argument("--skip-refadv", action="store_true")
    a = ap.parse_args()
    out = REPO / "eval/sample_ids"
    grefcoco(Path(a.store), out, a.grefcoco_splits.split(","))
    if not a.skip_refadv:
        refadv(Path(a.store), out)


if __name__ == "__main__":
    main()
