#!/usr/bin/env python3
"""Re-run named samples of the Qwen3-VL baseline with a clean prompt (D32).

Four RefCOCOg prompts carried CSV quoting from the Phase 1 file-order
manifest, because the baseline read it with split("\t") instead of the csv
module. This script re-runs only those samples, with the manifest parsed by
csv, and writes the replacement records to a separate patch file. The main
records file is not modified here.

Two controls run before the model is loaded, so a drifted copy of the
baseline helpers aborts the job on the CPU rather than producing records:

  1. iou() is re-derived from pred_xyxy and gt_xyxy of existing records and
     must reproduce the stored iou.
  2. parse_box() plus the D31 scaling are re-applied to the stored raw model
     text of existing records and must reproduce the stored pred_xyxy.

Usage:
  python scripts/qwen3vl_rerun_indices.py --dataset refcocog \
      --indices 1907 2343 2949 4659
"""
import argparse
import ast
import csv
import json
import os
import pickle
import re
import sys

from PIL import Image

CKPT = "Qwen/Qwen3-VL-8B-Instruct"
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data"
OUTDIR = "results/phase2a_qwen3vl"
E7DIR = "results/phase2a_e7/records"

SETS = {
    "refcoco":  ("refcoco",  "refs(unc).p", "eval/sample_ids/refcoco_testA_full_fileorder.tsv",  "e7_modern_b0_refcoco"),
    "refcocop": ("refcoco+", "refs(unc).p", "eval/sample_ids/refcocop_testA_full_fileorder.tsv", "e7_modern_b0_refcocop"),
    "refcocog": ("refcocog", "refs(umd).p", "eval/sample_ids/refcocog_test_full_fileorder.tsv",  "e7_modern_b0_refcocog"),
}


def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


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


def control_iou(records):
    checked = bad = 0
    for r in records:
        if r.get("pred_xyxy") is None:
            continue
        got = iou(r["pred_xyxy"], r["gt_xyxy"])
        checked += 1
        if abs(got - r["iou"]) > 1e-9:
            bad += 1
            if bad <= 3:
                print(f"  [iou] index {r['index']}: stored {r['iou']!r} recomputed {got!r}")
    print(f"  control 1: iou re-derived on {checked} records, {bad} mismatches")
    return bad


def control_parse(records, sizes):
    checked = bad = 0
    for r in records:
        if r.get("pred_xyxy") is None or not r.get("raw"):
            continue
        W, H = sizes[r["index"]]
        b = parse_box(r["raw"])
        if b is None:
            bad += 1
            print(f"  [parse] index {r['index']}: stored a box but raw no longer parses")
            continue
        p = [b[0] / 1000 * W, b[1] / 1000 * H, b[2] / 1000 * W, b[3] / 1000 * H]
        checked += 1
        if max(abs(p[i] - r["pred_xyxy"][i]) for i in range(4)) > 1e-6:
            bad += 1
            if bad <= 3:
                print(f"  [parse] index {r['index']}: stored {r['pred_xyxy']} recomputed {p}")
    print(f"  control 2: parse_box + D31 re-applied on {checked} records, {bad} mismatches")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=sorted(SETS))
    ap.add_argument("--indices", required=True, type=int, nargs="+")
    ap.add_argument("--control-sample", type=int, default=400,
                    help="how many existing records to run the controls on")
    args = ap.parse_args()

    vdir, refs_file, manifest, e7tag = SETS[args.dataset]
    want = sorted(set(args.indices))

    refs = pickle.load(open(f"{DATA}/refcoco/{vdir}/{refs_file}", "rb"))
    inst = json.load(open(f"{DATA}/refcoco/{vdir}/instances.json"))
    ann = {a["id"]: a for a in inst["annotations"]}
    byref = {r["ref_id"]: r for r in refs}

    with open(manifest, newline="") as fh:
        rows = list(csv.reader(fh, delimiter="\t"))[1:]
    rows = {int(r[0]): (int(r[1]), r[2]) for r in rows}

    e7 = {}
    with open(f"{E7DIR}/{e7tag}_records.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            e7[int(r["index"])] = r

    old_path = f"{OUTDIR}/qwen3vl_{args.dataset}_records.jsonl"
    old = [json.loads(l) for l in open(old_path)]
    oldby = {int(r["index"]): r for r in old}

    missing = [i for i in want if i not in oldby]
    if missing:
        sys.exit(f"[FATAL] indices absent from {old_path}: {missing}")

    print(f">>> controls on {args.dataset} ({len(old)} existing records)", flush=True)
    sub = [r for r in old[:args.control_sample]]
    sizes = {}
    for r in sub + [oldby[i] for i in want]:
        ref = byref[rows[int(r["index"])][0]]
        f = f"{DATA}/coco/train2014/COCO_train2014_{ref['image_id']:012d}.jpg"
        with Image.open(f) as im:
            sizes[int(r["index"])] = im.size
    bad = control_iou(sub) + control_parse(sub, sizes)
    if bad:
        sys.exit("[FATAL] controls failed; the helper copies differ from the baseline")
    print("  controls passed\n", flush=True)

    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    print("loading", CKPT, flush=True)
    proc = AutoProcessor.from_pretrained(CKPT)
    model = AutoModelForImageTextToText.from_pretrained(
        CKPT, dtype=torch.bfloat16, device_map="cuda:0").eval()

    out = []
    for idx in want:
        ref_id, query = rows[idx]
        r = byref[ref_id]; a = ann[r["ann_id"]]
        x, y, w, h = a["bbox"]
        gt = [x, y, x + w, y + h]
        g2 = e7[idx]["gt_xyxy"]
        if max(abs(gt[i] - g2[i]) for i in range(4)) > 1e-6:
            sys.exit(f"[FATAL] gt mismatch at index {idx}: derived {gt} vs E7 {g2}")
        if query != e7[idx]["query"]:
            sys.exit(f"[FATAL] query still differs at index {idx}:\n"
                     f"  manifest: {query!r}\n  e7      : {e7[idx]['query']!r}")

        f = f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg"
        pil = Image.open(f).convert("RGB"); W, H = pil.size
        msgs = [{"role": "user", "content": [
            {"type": "image", "image": pil},
            {"type": "text", "text": f"Locate {query}. Report bbox coordinates in JSON format."}]}]
        inputs = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                          return_dict=True, return_tensors="pt").to("cuda:0")
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=96, do_sample=False)
        txt = proc.decode(gen[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)

        b = parse_box(txt)
        if b is None:
            rec = {"index": idx, "query": query, "is_spatial": e7[idx]["is_spatial"],
                   "kind": "error", "error": "unparsed", "pred_xyxy": None,
                   "gt_xyxy": gt, "iou": 0.0, "raw": txt[:300]}
        else:
            p = [b[0] / 1000 * W, b[1] / 1000 * H, b[2] / 1000 * W, b[3] / 1000 * H]
            rec = {"index": idx, "query": query, "is_spatial": e7[idx]["is_spatial"],
                   "kind": "patch", "error": None, "pred_xyxy": p,
                   "gt_xyxy": gt, "iou": iou(p, gt), "raw": txt[:300]}
        o = oldby[idx]
        print(f"index {idx}")
        print(f"  old query: {o['query']!r}")
        print(f"  new query: {query!r}")
        print(f"  old iou {o['iou']:.4f} -> new iou {rec['iou']:.4f}"
              f"   (hit {o['iou'] >= 0.5} -> {rec['iou'] >= 0.5})", flush=True)
        out.append(rec)

    dest = f"{OUTDIR}/qwen3vl_{args.dataset}_d32_rerun.jsonl"
    with open(dest, "w") as fh:
        for r in out:
            fh.write(json.dumps(r) + "\n")
    print(f"\nwritten {len(out)} replacement records to {dest}")
    print("the main records file is unchanged; apply the patch in a separate step")


if __name__ == "__main__":
    main()
