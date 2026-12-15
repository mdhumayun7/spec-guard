"""E40 link 1 (registered c9f9e9c, amendment 2): SAM 3 through the sam3 package on RefCOCO testA.
Corrected-B0 definition of E14 on this side too: every detection kept (confidence threshold 0), the
highest-scoring box taken. Rows are built exactly as rows_for() in scripts/e14_detector_pass.py and are checked
row by row against the archived E14 records before the model is loaded. A CUDA out-of-memory error stops the
run (infrastructure failure); any other per-row exception is recorded and scored as a miss, as in E14.
Usage: python scripts/e40_link1_sam3pkg.py [--limit N]   (N > 0 writes a separate _smoke file)"""
import argparse, glob, json, os, pickle, time

import torch
from PIL import Image

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data"
E14 = "results/phase2a_e14/e14_modern_refcoco_test.jsonl"
OUTD = "results/e40"


def rows_for(vdir, refs_file, split):  # verbatim from scripts/e14_detector_pass.py
    refs = pickle.load(open(f"{DATA}/refcoco/{vdir}/{refs_file}", "rb"))
    inst = json.load(open(f"{DATA}/refcoco/{vdir}/instances.json"))
    ann = {a["id"]: a for a in inst["annotations"]}
    out = []
    for r in sorted((r for r in refs if r["split"] == split), key=lambda r: r["ref_id"]):
        a = ann[r["ann_id"]]
        x, y, w, h = a["bbox"]
        for s in r["sentences"]:
            out.append({"ref_id": r["ref_id"], "image_id": r["image_id"],
                        "query": s["sent"], "gt_xyxy": [x, y, x + w, y + h]})
    for i, r in enumerate(out):
        r["index"] = i
    return out


def iou(a, b):  # verbatim from scripts/e14_detector_pass.py
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=0)
args = ap.parse_args()

# 1. Rows must equal the archived E14 rows before anything else runs.
rows = rows_for("refcoco", "refs(unc).p", "testA")
e14 = [json.loads(l) for l in open(E14)]
assert len(rows) == len(e14) == 5657, (len(rows), len(e14))
for r, e in zip(rows, e14):
    assert r["index"] == e["index"] and r["ref_id"] == e["ref_id"] and r["query"] == e["query"], r["index"]
    assert all(abs(x - y) < 1e-6 for x, y in zip(r["gt_xyxy"], e["gt_xyxy"])), r["index"]
print("ROWS_MATCH_E14 5657", flush=True)

# 2. Load the model offline and record every top-level state-dict load.
reports = []
_orig = torch.nn.Module.load_state_dict


def _recording_load(self, state_dict, strict=True, *a, **kw):
    res = _orig(self, state_dict, strict, *a, **kw)
    reports.append({"module": type(self).__name__, "n_keys": len(state_dict),
                    "missing": list(res.missing_keys), "unexpected": list(res.unexpected_keys)})
    return res


torch.nn.Module.load_state_dict = _recording_load
from sam3.model_builder import build_sam3_image_model  # noqa: E402
from sam3.model.sam3_image_processor import Sam3Processor  # noqa: E402

ck = glob.glob(os.path.expanduser("~/hf_cache/hub/models--facebook--sam3/snapshots/*/sam3.pt"))
assert len(ck) == 1, ck
t0 = time.time()
model = build_sam3_image_model(checkpoint_path=ck[0], load_from_HF=False)
torch.nn.Module.load_state_dict = _orig
load_s = round(time.time() - t0, 1)
big = [r for r in reports if r["n_keys"] > 100]
print("LOAD", json.dumps([{"module": r["module"], "n_keys": r["n_keys"], "missing": len(r["missing"]),
                           "unexpected": len(r["unexpected"]), "missing_first": r["missing"][:5],
                           "unexpected_first": r["unexpected"][:5]} for r in big]), flush=True)
ALLOW = "backbone.vision_backbone.sam2_convs."  # E40 amendment 3
bad = [r for r in big if r["missing"] or len(r["unexpected"]) not in (0, 22)
       or any(not k.startswith(ALLOW) for k in r["unexpected"])]
if not big or bad:
    raise SystemExit("[STOP] checkpoint load control failed: missing or unexpected keys (see LOAD line)")
print("LOAD_CONTROL_OK", ck[0], "load_s", load_s, flush=True)

# E40 amendment 4: the settings of the sam3 image notebooks (TF32 on, bfloat16 autocast); job 34881 failed every
# row with a BFloat16/Float dtype mismatch without them.
torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
proc = Sam3Processor(model, confidence_threshold=0.0)
assert proc.confidence_threshold == 0.0

# 3. Run, resumable, one record per row.
os.makedirs(OUTD, exist_ok=True)
out = f"{OUTD}/link1_sam3pkg_records{'_smoke' if args.limit else ''}.jsonl"
done = set()
if os.path.exists(out):
    done = {json.loads(l)["index"] for l in open(out) if l.strip()}
todo = rows[: args.limit] if args.limit else rows
torch.cuda.reset_peak_memory_stats()
t1 = time.time()
with open(out, "a") as f, torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
    for r in todo:
        if r["index"] in done:
            continue
        rec = {"index": r["index"], "ref_id": r["ref_id"], "pred_xyxy": None, "score": None, "n_det": 0, "error": None}
        try:
            img = Image.open(f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg").convert("RGB")
            st = proc.set_image(img)
            st = proc.set_text_prompt(r["query"], st)
            sc, bx = st["scores"], st["boxes"]
            rec["n_det"] = int(sc.numel())
            if sc.numel():
                j = int(torch.argmax(sc))
                rec["pred_xyxy"] = [float(v) for v in bx[j].tolist()]
                rec["score"] = float(sc[j])
        except Exception as e:  # noqa: BLE001
            if "out of memory" in str(e).lower():
                raise
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
        f.write(json.dumps(rec) + "\n")
        f.flush()

recs = {json.loads(l)["index"]: json.loads(l) for l in open(out) if l.strip()}
idx = [r["index"] for r in todo if r["index"] in recs]
gt = {r["index"]: r["gt_xyxy"] for r in rows}
hit = lambda p, i: p is not None and iou(p, gt[i]) >= 0.5  # noqa: E731
acc_pkg = 100 * sum(hit(recs[i]["pred_xyxy"], i) for i in idx) / len(idx)
acc_arc = 100 * sum(hit(e14[i]["top1_pred"], i) for i in idx) / len(idx)
print(json.dumps({"out": out, "rows": len(idx), "of": len(todo), "errors": sum(bool(recs[i]["error"]) for i in idx),
                  "no_detection": sum(recs[i]["pred_xyxy"] is None for i in idx),
                  "acc_sam3pkg_descriptive": round(acc_pkg, 2), "acc_e14_same_rows": round(acc_arc, 2),
                  "run_s": round(time.time() - t1, 1), "peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2)}),
      flush=True)
print("E40_LINK1_RUN_DONE")
