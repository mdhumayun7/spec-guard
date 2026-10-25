"""Build RefCOCOg (UMD) test annotations in REFER format from the verified
jxu124/refcocog parquet (source verified by eval/verify_hf_refs.py).

Writes <out_dir>/refs(umd).p and <out_dir>/instances.json for the UMD test
split only. COCO categories are copied from the local RefCOCO instances.json.
Gates: 5023 refs, 9602 sentences, 2600 images, and every ref box (COCO xywh
from raw_anns) equals the parquet xyxy box. Nothing is written if a gate fails
or the output already exists.

Usage: python eval/build_refcocog.py <refcocog_test.parquet> <refcoco instances.json> <out_dir>
"""
import json
import os
import pickle
import sys

import pandas as pd

src, cats_from, out = sys.argv[1:4]
if os.path.exists(os.path.join(out, "refs(umd).p")):
    sys.exit("refuse: %s already has refs(umd).p" % out)

g = pd.read_parquet(src)
assert set(g.split) == {"test"}, set(g.split)
with open(cats_from) as fh:
    categories = json.load(fh)["categories"]

refs, images, anns = [], {}, {}
box_mismatch = 0
for r in g.itertuples():
    ann = json.loads(r.raw_anns)
    img = json.loads(r.raw_image_info)
    assert ann["id"] == r.ann_id and ann["image_id"] == r.image_id == img["id"], r.ref_id
    x, y, w, h = ann["bbox"]
    if any(abs(p - q) > 1e-3 for p, q in zip([x, y, x + w, y + h], r.bbox)):
        box_mismatch += 1
    anns[ann["id"]] = ann
    images[img["id"]] = img
    refs.append({
        "ref_id": int(r.ref_id), "ann_id": int(r.ann_id), "image_id": int(r.image_id),
        "category_id": int(r.category_id), "split": "test", "file_name": r.file_name,
        "sent_ids": [int(s) for s in r.sent_ids],
        "sentences": [{"raw": s["raw"], "sent": s["sent"], "sent_id": int(s["sent_id"]),
                       "tokens": [str(t) for t in s["tokens"]]} for s in r.sentences],
    })

n_sent = sum(len(r["sentences"]) for r in refs)
gates = {"refs": len(refs) == 5023, "sentences": n_sent == 9602,
         "images": len(images) == 2600, "boxes": box_mismatch == 0}
print("refs", len(refs), "sentences", n_sent, "images", len(images),
      "annotations", len(anns), "box mismatches", box_mismatch)
print("gates", gates)
if not all(gates.values()):
    sys.exit(1)

os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "refs(umd).p"), "wb") as fh:
    pickle.dump(refs, fh, protocol=4)
with open(os.path.join(out, "instances.json"), "w") as fh:
    json.dump({"images": list(images.values()), "annotations": list(anns.values()),
               "categories": categories}, fh)
print("written", out)
