"""Qwen3-VL-8B end-to-end grounding baseline on full splits.

Index alignment is not re-derived. Each sample comes from the Phase 1 file-order
manifest (index, ref_id, query); the ground-truth box is rebuilt from the REFER
annotation for that ref_id and must equal the box the E7 B0 run scored against,
or the script aborts. is_spatial is taken from the E7 records so that subsets
match exactly. Output has the same shape as execute_refcoco, plus the raw model
text, so the 0-1000 scaling of D31 can be revisited offline without the GPU.
"""
import csv
import ast, glob, json, os, re, sys, time, pickle
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

CKPT = "Qwen/Qwen3-VL-8B-Instruct"
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data"
OUTDIR = "results/phase2a_qwen3vl"

SETS = [
    ("refcoco",  "refcoco",  "refs(unc).p", "eval/sample_ids/refcoco_testA_full_fileorder.tsv",  "e7_modern_b0_refcoco"),
    ("refcoco+", "refcoco+", "refs(unc).p", "eval/sample_ids/refcocop_testA_full_fileorder.tsv", "e7_modern_b0_refcocop"),
    ("refcocog", "refcocog", "refs(umd).p", "eval/sample_ids/refcocog_test_full_fileorder.tsv",  "e7_modern_b0_refcocog"),
]

def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2-ix1) * max(0.0, iy2-iy1)
    ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter/ua if ua > 0 else 0.0

def parse_box(txt):
    t = re.sub(r"```(?:json)?", "", txt).replace("```", "").strip()
    obj = None
    for loader in (json.loads, ast.literal_eval):
        try:
            obj = loader(t); break
        except Exception:
            pass
    if obj is None:
        m = re.search(r"\[\s*\d+(?:\.\d+)?(?:\s*,\s*\d+(?:\.\d+)?){3}\s*\]", t)
        return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m.group())] if m else None
    if isinstance(obj, dict):
        obj = [obj]
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        for k in ("bbox_2d", "bbox", "box", "bbox_xyxy"):
            if k in obj[0]:
                return [float(v) for v in obj[0][k]]
        return None
    if isinstance(obj, list) and len(obj) == 4 and all(isinstance(v, (int, float)) for v in obj):
        return [float(v) for v in obj]
    return None

print("loading", CKPT, flush=True)
proc = AutoProcessor.from_pretrained(CKPT)
model = AutoModelForImageTextToText.from_pretrained(
    CKPT, dtype=torch.bfloat16, device_map="cuda:0").eval()
os.makedirs(OUTDIR, exist_ok=True)

for ds, vdir, refs_file, manifest, e7tag in SETS:
    out_rec = f"{OUTDIR}/qwen3vl_{ds.replace('+','p')}_records.jsonl"
    out_sum = f"{OUTDIR}/qwen3vl_{ds.replace('+','p')}_summary.json"
    if os.path.exists(out_sum):
        print(f">>> SKIP {ds} (already scored)", flush=True); continue

    refs = pickle.load(open(f"{DATA}/refcoco/{vdir}/{refs_file}", "rb"))
    inst = json.load(open(f"{DATA}/refcoco/{vdir}/instances.json"))
    ann = {a["id"]: a for a in inst["annotations"]}
    byref = {r["ref_id"]: r for r in refs}

    with open(manifest, newline="") as mfh:
        rows = list(csv.reader(mfh, delimiter="\t"))[1:]
    e7f = sorted(glob.glob(f"outputs/runs/*{e7tag}/records.jsonl"))[-1]
    e7 = {int(json.loads(l)["index"]): json.loads(l) for l in open(e7f)}
    print(f"\n>>> {ds}: {len(rows)} rows, gate against {e7f}", flush=True)

    recs, t0 = [], time.time()
    for k, (idx, ref_id, query) in enumerate(rows):
        idx, ref_id = int(idx), int(ref_id)
        r = byref[ref_id]; a = ann[r["ann_id"]]
        x, y, w, h = a["bbox"]
        gt = [x, y, x + w, y + h]
        ref = e7[idx]
        g2 = ref["gt_xyxy"]
        if max(abs(gt[i] - g2[i]) for i in range(4)) > 1e-6:
            sys.exit(f"[FATAL] gt mismatch at index {idx}: derived {gt} vs E7 {g2}")

        f = f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg"
        pil = Image.open(f).convert("RGB"); W, H = pil.size
        msgs = [{"role": "user", "content": [
            {"type": "image", "image": pil},
            {"type": "text", "text": f"Locate {query}. Report bbox coordinates in JSON format."}]}]
        inputs = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                          return_dict=True, return_tensors="pt").to("cuda:0")
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=96, do_sample=False)
        txt = proc.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)

        b = parse_box(txt)
        if b is None:
            rec = {"index": idx, "query": query, "is_spatial": ref["is_spatial"],
                   "kind": "error", "error": "unparsed", "pred_xyxy": None,
                   "gt_xyxy": gt, "iou": 0.0, "raw": txt[:300]}
        else:
            p = [b[0]/1000*W, b[1]/1000*H, b[2]/1000*W, b[3]/1000*H]   # D31
            rec = {"index": idx, "query": query, "is_spatial": ref["is_spatial"],
                   "kind": "patch", "error": None, "pred_xyxy": p,
                   "gt_xyxy": gt, "iou": iou(p, gt), "raw": txt[:300]}
        recs.append(rec)
        if (k + 1) % 500 == 0:
            acc = 100.0*sum(1 for q in recs if q["iou"] >= 0.5)/len(recs)
            print(f"    {k+1}/{len(rows)}  acc so far {acc:.2f}  {time.time()-t0:.0f}s", flush=True)

    with open(out_rec, "w") as fh:
        for q in recs:
            fh.write(json.dumps(q) + "\n")
    sp = [q for q in recs if q["is_spatial"]]
    ns = [q for q in recs if not q["is_spatial"]]
    acc = lambda L: round(100.0*sum(1 for q in L if q["iou"] >= 0.5)/len(L), 2) if L else 0.0
    summary = {"tag": f"qwen3vl_{ds}", "n": len(recs),
               "spatial": {"n": len(sp), "acc_iou50": acc(sp)},
               "non_spatial": {"n": len(ns), "acc_iou50": acc(ns)},
               "overall_acc_iou50": acc(recs),
               "unparsed": sum(1 for q in recs if q["kind"] == "error"),
               "checkpoint": CKPT, "scaling": "normalised 0-1000 (D31)",
               "elapsed_s": round(time.time()-t0, 1)}
    json.dump(summary, open(out_sum, "w"), indent=1)
    print(json.dumps(summary, indent=1), flush=True)
