#!/usr/bin/env python3
"""E10: SAM 3 detection threshold, swept on val in a single pass.

B0 returns matches[0] from a list sorted by detector score, with the area
filter, the candidate cap and NMS all off, so the top-1 detection does not
depend on the threshold. The threshold changes the B0 prediction only where
the highest score falls below it, in which case B0 returns the whole image.
One pass that records the top-1 box and its score therefore evaluates every
threshold offline.

A control runs first, on RefCOCO testA, against the archived E7 B0 records:
the top-1 box recorded here, mapped through the same coordinate round trip
the evaluator uses, must equal the box the E7 run scored, and the empty-set
samples must agree. The sweep does not start unless it passes, because the
whole shortcut rests on that equality.

Usage:
  python scripts/sam3_threshold_sweep.py --control-n 300
  python scripts/sam3_threshold_sweep.py --control-n 300 --sweep
"""
import argparse
import csv
import json
import os
import pickle
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data"
E7 = REPO / "results" / "phase2a_e7" / "records"
OUT = REPO / "results" / "phase2a_e10"
IDS = REPO / "eval" / "sample_ids"

GRID = [0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]
E7_THR = 0.3

SPLITS = {
    "refcoco":  ("refcoco",  "refs(unc).p"),
    "refcocop": ("refcoco+", "refs(unc).p"),
}


def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def to_pred(x1, y1, x2, y2, H):
    """The coordinate round trip of find() plus the evaluator, truncation included.

    find() stores (int(x1), int(H-y2), int(x2), int(H-y1)) in bottom-left
    origin; the evaluator reads back (left, H-upper, right, H-lower).
    """
    left, lower, right, upper = int(x1), int(H - y2), int(x2), int(H - y1)
    return [left, H - upper, right, H - lower]


def rows_for(vdir, refs_file, split):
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


def build_model():
    sys.path.insert(0, str(REPO / "src"))
    from specguard.tools.modern.sam3 import SAM3Model
    cfg = {"detect_thresholds": {"sam3": 0.0}}
    m = SAM3Model(cfg)
    print(f"  threshold in wrapper: {m.threshold}", flush=True)
    return m


def top1(model, pil, query):
    boxes, scores = model._detect(pil, query)
    if len(scores) == 0:
        return None, None, 0
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    i = order[0]
    return [float(v) for v in boxes[i]], float(scores[i]), len(scores)


def control(model, n):
    print(f">>> control on RefCOCO testA, first {n} samples, against the E7 B0 records",
          flush=True)
    e7 = {}
    with open(E7 / "e7_modern_b0_refcoco_records.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            e7[int(r["index"])] = r
    rows = rows_for("refcoco", "refs(unc).p", "testA")[:n]
    bad = empty_here = empty_there = 0
    for r in rows:
        ref = e7[r["index"]]
        if r["query"] != ref["query"] or r["gt_xyxy"] != ref["gt_xyxy"]:
            sys.exit(f"[FATAL] row {r['index']} does not match the E7 record; "
                     f"the enumeration order differs from the manifest")
        f = f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg"
        pil = Image.open(f).convert("RGB"); W, H = pil.size
        box, score, ncand = top1(model, pil, r["query"])
        if box is None or score < E7_THR:
            empty_here += 1
            got = [0, 0, W, H]
        else:
            got = to_pred(box[0], box[1], box[2], box[3], H)
        want = ref["pred_xyxy"]
        if want is None:
            empty_there += 1
            continue
        if got != [int(v) for v in want]:
            bad += 1
            if bad <= 5:
                print(f"  mismatch index {r['index']}: here {got}  e7 {want}"
                      f"  score {score}")
    print(f"  {len(rows)} samples, {bad} mismatches, "
          f"{empty_here} empty here, {empty_there} empty in E7", flush=True)
    if bad:
        sys.exit("[FATAL] control failed; the single-pass shortcut is not valid")
    print("  control passed\n", flush=True)


def sweep(model):
    OUT.mkdir(parents=True, exist_ok=True)
    IDS.mkdir(parents=True, exist_ok=True)
    for ds, (vdir, refs_file) in SPLITS.items():
        rows = rows_for(vdir, refs_file, "val")
        man = IDS / f"{ds}_val_full_fileorder.tsv"
        with open(man, "w", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["index", "ref_id", "query"])
            for r in rows:
                w.writerow([r["index"], r["ref_id"], r["query"]])

        dest = OUT / f"e10_{ds}_val_top1.jsonl"
        done = set()
        if dest.exists():
            with open(dest) as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        done.add(int(json.loads(line)["index"]))
        todo = [r for r in rows if r["index"] not in done]
        print(f">>> {ds} val: {len(rows)} expressions, {len(done)} already done, "
              f"{len(todo)} to run, manifest {man.name}", flush=True)

        with open(dest, "a") as out:
            for k, r in enumerate(todo):
                f = f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg"
                pil = Image.open(f).convert("RGB"); W, H = pil.size
                box, score, ncand = top1(model, pil, r["query"])
                rec = {"index": r["index"], "ref_id": r["ref_id"],
                       "query": r["query"], "gt_xyxy": r["gt_xyxy"],
                       "W": W, "H": H, "n_cand": ncand,
                       "top1_xyxy": box, "top1_score": score,
                       "top1_pred": to_pred(box[0], box[1], box[2], box[3], H)
                                    if box is not None else None,
                       "whole_image_pred": [0, 0, W, H]}
                out.write(json.dumps(rec) + "\n")
                out.flush()
                if (k + 1) % 500 == 0:
                    print(f"    {k+1}/{len(todo)}", flush=True)

        recs = [json.loads(l) for l in open(dest) if l.strip()]
        if len(recs) != len(rows):
            sys.exit(f"[FATAL] {dest.name} has {len(recs)} records, expected {len(rows)}")

        table = []
        for t in GRID:
            hit = empty = 0
            for r in recs:
                if r["top1_score"] is None or r["top1_score"] < t:
                    empty += 1
                    pred = r["whole_image_pred"]
                else:
                    pred = r["top1_pred"]
                if iou(pred, r["gt_xyxy"]) >= 0.5:
                    hit += 1
            table.append({"threshold": t, "n": len(recs),
                          "acc_iou50": round(100 * hit / len(recs), 2),
                          "empty_set": empty,
                          "empty_set_pct": round(100 * empty / len(recs), 2)})
        best = max(table, key=lambda d: (d["acc_iou50"], -d["threshold"]))
        spread = round(max(d["acc_iou50"] for d in table)
                       - min(d["acc_iou50"] for d in table), 2)
        rep = {"dataset": ds, "split": "val", "n": len(recs), "grid": GRID,
               "table": table, "best_threshold": best["threshold"],
               "best_acc_iou50": best["acc_iou50"], "spread": spread,
               "e7_threshold": E7_THR,
               "h1_falsified": bool(spread >= 0.5)}
        with open(OUT / f"e10_{ds}_val_sweep.json", "w") as fh:
            json.dump(rep, fh, indent=2)

        print(f"\n  {'thr':>5s} {'acc':>7s} {'empty':>7s} {'empty%':>8s}")
        for d in table:
            mark = "  <- best" if d["threshold"] == best["threshold"] else ""
            star = "  (E7)" if d["threshold"] == E7_THR else ""
            print(f"  {d['threshold']:5.2f} {d['acc_iou50']:7.2f} "
                  f"{d['empty_set']:7d} {d['empty_set_pct']:7.2f}%{star}{mark}")
        print(f"  spread {spread}  H1 {'FALSIFIED' if spread >= 0.5 else 'holds'}\n",
              flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control-n", type=int, default=300)
    ap.add_argument("--sweep", action="store_true")
    args = ap.parse_args()
    model = build_model()
    control(model, args.control_n)
    if args.sweep:
        sweep(model)
    else:
        print("control only; pass --sweep to run the val sweep")


if __name__ == "__main__":
    main()
