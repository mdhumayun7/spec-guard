#!/usr/bin/env python
"""E32 manifests (docs/experiments.md, E32 development protocol; written before any E32 run).

dev: 2,000 expressions from gRefCOCO train, seed 4, stratified like testA and testB pooled
     (520 no-target, 655 single-target, 825 multiple-target), one sentence per reference, so no two
     rows share a reference. The systems are training-free, so train is a valid development set;
     its images do not overlap testA, testB or val (checked here).
val: every expression of gRefCOCO val (14,229), the confirmation split; untouched until E32 is
     registered. Built now so that its counts are fixed before any result is seen.
Usage: python scripts/e32_manifests.py --store /home/mazaveri/hpc-prog/humayun/vipergpt_store
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QUOTA = {"none": 520, "single": 655, "multiple": 825}


def kind(n):
    return "none" if n == 0 else "single" if n == 1 else "multiple"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    store = Path(a.store)
    d = store / "data/grefcoco"
    refs = json.load(open(d / "grefs(unc).json"))
    inst = json.load(open(d / "instances.json"))
    anns = {x["id"]: x for x in inst["annotations"]}
    imgs = {x["id"]: x for x in inst["images"]}
    coco = store / "data/coco/train2014"

    def row(r, s, split):
        ids = [x for x in (r["ann_id"] if isinstance(r["ann_id"], list) else [r["ann_id"]]) if x not in (-1, None)]
        gt = [] if r["no_target"] else [[anns[x]["bbox"][0], anns[x]["bbox"][1], anns[x]["bbox"][0] + anns[x]["bbox"][2],
                                          anns[x]["bbox"][1] + anns[x]["bbox"][3]] for x in ids]
        im = imgs[r["image_id"]]
        return {"id": f"grefcoco_{split}_{r['ref_id']}_{s['sent_id']}", "ref_id": r["ref_id"], "sent_id": s["sent_id"],
                "image": str(coco / r["file_name"]), "width": im["width"], "height": im["height"],
                "expression": s["sent"], "gt": gt, "n_targets": len(gt)}

    held = {r["image_id"] for r in refs if r["split"] in ("testA", "testB", "val")}
    train = [r for r in refs if r["split"] == "train"]
    assert not ({r["image_id"] for r in train} & held), "train images overlap a held-out split"
    rng = random.Random(4)
    by = {k: [] for k in QUOTA}
    for r in train:
        if r["sentences"]:
            g = row(r, rng.choice(r["sentences"]), "train")
            by[kind(g["n_targets"])].append(g)
    dev = []
    for k, n in QUOTA.items():
        dev += rng.sample(sorted(by[k], key=lambda x: x["id"]), n)
    dev.sort(key=lambda x: x["id"])
    val = [row(r, s, "val") for r in refs if r["split"] == "val" for s in r["sentences"]]
    out = REPO / "eval/sample_ids"
    for name, rows in (("e32_grefcoco_dev.jsonl", dev), ("e32_grefcoco_val.jsonl", val)):
        missing = sum(1 for x in {r["image"] for r in rows} if not Path(x).exists())
        with open(out / name, "w") as f:
            for x in rows:
                f.write(json.dumps(x) + "\n")
        print(name, len(rows), dict(Counter(kind(x["n_targets"]) for x in rows)), "images missing", missing,
              "references", len({x["ref_id"] for x in rows}))


if __name__ == "__main__":
    main()
