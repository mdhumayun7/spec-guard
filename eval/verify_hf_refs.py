"""Provenance check for the jxu124 RefCOCO / RefCOCOg annotation parquet files.

1. jxu124/refcoco split 'test' must equal the local RefCOCO UNC testA
   (refs(unc).p): same ref_ids, same sentences, same boxes (jxu124 stores xyxy; local COCO xywh is converted).
2. jxu124/refcocog split 'test' (UMD) must match the published UMD test
   statistics (5023 refs, 9602 sentences, 2600 images), and every image must
   exist in the local COCO train2014 folder.

Usage: python eval/verify_hf_refs.py <refcoco_test.parquet> <refcocog_test.parquet>
       <local refcoco dir> <coco train2014 dir>
"""
import json
import os
import pickle
import sys

import pandas as pd

hf_a = pd.read_parquet(sys.argv[1])
hf_g = pd.read_parquet(sys.argv[2])
refdir, imgdir = sys.argv[3], sys.argv[4]

with open(os.path.join(refdir, "refs(unc).p"), "rb") as fh:
    local = {r["ref_id"]: r for r in pickle.load(fh) if r["split"] == "testA"}
with open(os.path.join(refdir, "instances.json")) as fh:
    box = {x["id"]: [x["bbox"][0], x["bbox"][1], x["bbox"][0] + x["bbox"][2], x["bbox"][1] + x["bbox"][3]] for x in json.load(fh)["annotations"]}
hf = {int(r.ref_id): r for r in hf_a.itertuples()}

same_ids = set(local) == set(hf)
common = [k for k in local if k in hf]
sent_mismatch = sum([s["sent"] for s in local[k]["sentences"]]
                    != [s["sent"] for s in hf[k].sentences] for k in common)
box_mismatch = sum(any(abs(p - q) > 1e-3 for p, q in zip(box[local[k]["ann_id"]], hf[k].bbox))
                   for k in common)
n_sent_a = sum(len(local[k]["sentences"]) for k in local)
print("refcoco testA: local refs", len(local), "hf refs", len(hf), "same ids", same_ids,
      "local sentences", n_sent_a, "sentence mismatches", sent_mismatch,
      "box mismatches", box_mismatch)

n_refs = len(hf_g)
n_sent = int(sum(len(s) for s in hf_g.sentences))
n_img = int(hf_g.image_id.nunique())
splits = sorted(set(hf_g.split))
missing = sum(not os.path.exists(os.path.join(imgdir, "COCO_train2014_%012d.jpg" % i))
              for i in hf_g.image_id.unique())
print("refcocog test: refs", n_refs, "sentences", n_sent, "images", n_img,
      "split values", splits, "missing images", missing)

gates = {
    "refcoco_testA_identical": same_ids and sent_mismatch == 0 and box_mismatch == 0
                               and n_sent_a == 5657,
    "refcocog_umd_counts": (n_refs, n_sent, n_img) == (5023, 9602, 2600),
    "refcocog_images_present": missing == 0,
}
print("gates", gates)
sys.exit(0 if all(gates.values()) else 1)
