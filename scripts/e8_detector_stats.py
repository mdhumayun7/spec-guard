"""E8: candidate-set statistics for one detector. DETECTOR=glip|sam3."""
import json, os, sys, time
import numpy as np, torch
from PIL import Image
sys.path.insert(0, "src")

DET = os.environ.get("DETECTOR", "glip")
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
SAMPLE = "eval/sample_ids/e8_sample.tsv"
OUT = f"results/phase2a_e8/e8_{DET}.json"

class _D(dict):
    def __getattr__(self, k):
        v = self[k]; return _D(v) if isinstance(v, dict) else v

CFG = _D({
    "paths": {"pretrained_models": STORE + "/pretrained_models"},
    "detect_thresholds": {"glip": 0.2, "sam3": 0.3},
    "crop_larger_margin": False,
    "ratio_box_area_to_image_area": 0.0,
    "device": "cuda:0",
    "max_detections": 0,
    "find_nms_iou": 0.0,
})

def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / ua if ua > 0 else 0.0

def to_topleft(box, H):
    """(left, lower, right, upper) bottom-left -> (x1, y1, x2, y2) top-left."""
    return (box[0], H - box[3], box[2], H - box[1])

if DET == "glip":
    from specguard.tools.legacy.glip import GLIPModel
    det = GLIPModel(CFG); alt = None
else:
    from specguard.tools.modern.sam3 import SAM3Model
    det = SAM3Model(CFG)
    alt = SAM3Model(_D({**CFG, "sam3_box_source": "mask"}))

rows = [l.rstrip("\n").split("\t") for l in open(SAMPLE)][1:]
recs = []
t0 = time.time()
for i, (img_id, ref_id, cat, x1, y1, x2, y2, sent) in enumerate(rows):
    f = f"{STORE}/data/coco/train2014/COCO_train2014_{int(img_id):012d}.jpg"
    pil = Image.open(f).convert("RGB"); W, H = pil.size
    t = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
    gt = (float(x1), float(y1), float(x2), float(y2))

    boxes = det.find(t, cat)
    scores = list(det.last_scores)
    tl = [to_topleft(b, H) for b in boxes]
    ious = [iou(p, gt) for p in tl]
    rec = {"image_id": int(img_id), "ref_id": int(ref_id), "category": cat,
           "n_candidates": len(boxes),
           "max_iou": max(ious) if ious else 0.0,
           "top1_iou": ious[0] if ious else 0.0,
           "rank_of_best": int(np.argmax(ious)) if ious else -1,
           "scores_head": [round(s, 4) for s in scores[:5]]}

    if alt is not None:
        mboxes = alt.find(t, cat)
        mtl = [to_topleft(b, H) for b in mboxes]
        pair = [iou(a, b) for a, b in zip(tl, mtl)]
        rec["mask_n_candidates"] = len(mboxes)
        mious = [iou(p, gt) for p in mtl]
        rec["mask_max_iou"] = max(mious, default=0.0)
        rec["mask_top1_iou"] = mious[0] if mious else 0.0
        rec["box_vs_mask_mean_iou"] = float(np.mean(pair)) if pair else None
        rec["box_vs_mask_identical"] = sum(
            1 for a, b in zip(boxes, mboxes) if tuple(a) == tuple(b))
    recs.append(rec)
    if (i + 1) % 20 == 0:
        print(f"  {i+1}/{len(rows)}  {time.time()-t0:.0f}s", flush=True)

n = [r["n_candidates"] for r in recs]
summary = {
    "detector": DET,
    "checkpoint": getattr(det, "model_name", "GLIP-L"),
    "threshold": CFG["detect_thresholds"][DET],
    "n_images": len(recs),
    "candidates_median": float(np.median(n)),
    "candidates_mean": float(np.mean(n)),
    "candidates_max": int(np.max(n)),
    "ceiling_iou50": 100.0 * float(np.mean([r["max_iou"] >= 0.5 for r in recs])),
    "top1_iou50": 100.0 * float(np.mean([r["top1_iou"] >= 0.5 for r in recs])),
    "elapsed_s": round(time.time() - t0, 1),
}
if alt is not None:
    bm = [r["box_vs_mask_mean_iou"] for r in recs if r.get("box_vs_mask_mean_iou") is not None]
    summary["box_vs_mask_mean_iou"] = float(np.mean(bm)) if bm else None
    summary["mask_ceiling_iou50"] = 100.0 * float(np.mean([r["mask_max_iou"] >= 0.5 for r in recs]))
    summary["mask_top1_iou50"] = 100.0 * float(np.mean([r["mask_top1_iou"] >= 0.5 for r in recs]))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"summary": summary, "records": recs}, open(OUT, "w"), indent=1)
print(json.dumps(summary, indent=1))
print("wrote", OUT)
