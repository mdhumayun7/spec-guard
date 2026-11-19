#!/usr/bin/env python3
"""E14: one detector pass per val split, recording what any threshold would give.

For every sample this records the top-scoring detection, its score, and how
many candidates survive each threshold in the grid. Two quantities then follow
offline, without touching the GPU again: the accuracy of the corrected
no-program baseline at any threshold, where the baseline takes the top
detection unconditionally rather than falling back to the whole image, and the
mean candidate-list length per threshold, which is what the threshold has to be
calibrated against for the program conditions.

The detector is constructed with the same cfg the executor builds, through the
same _D stand-in, so its post-processing is the one every archived number was
produced under. Its threshold is set to 0.0 for this pass, since a lower
threshold only adds lower-scoring candidates and never changes the top one.

A control runs before the pass. On the first samples of RefCOCO testA the
top-scoring detection must equal the box the archived E7 B0 run scored,
wherever that run's threshold left any detection standing; where it did not,
the archived run returned the whole image and the two are expected to differ.
Those samples are counted, not treated as mismatches.

Usage:
  python scripts/e14_detector_pass.py --stack legacy --control-n 300
  python scripts/e14_detector_pass.py --stack legacy --control-n 300 --pass
  python scripts/e14_detector_pass.py --stack modern --control-n 300 --pass --splits testB   (E24, D38)
"""
import argparse
import csv
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from specguard.eval.execute_refcoco import _D  # noqa: E402

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data"
E7 = REPO / "results" / "phase2a_e7" / "records"
OUT = REPO / "results" / "phase2a_e14"
IDS = REPO / "eval" / "sample_ids"

GRID = [0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]
E7_THR = {"legacy": 0.2, "modern": 0.3}
SETS = {
    "refcoco":  ("refcoco",  "refs(unc).p", {"val": "val", "test": "testA", "testB": "testB"}),
    "refcocop": ("refcoco+", "refs(unc).p", {"val": "val", "test": "testA", "testB": "testB"}),
    "refcocog": ("refcocog", "refs(umd).p", {"test": "test"}),
}


def load_chw(path):
    """The image exactly as the executor builds it: float32 CHW in 0-255, no
    normalisation and no contiguity call, reproducing execute_refcoco."""
    pil = Image.open(path).convert("RGB")
    W, H = pil.size
    chw = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
    return chw, W, H


def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def from_find(box, H):
    """find() returns (left, lower, right, upper) in bottom-left origin; the
    evaluator reads back (left, H - upper, right, H - lower)."""
    left, lower, right, upper = box
    return [left, H - upper, right, H - lower]


def build_cfg(stack):
    return _D({
        "paths": {"pretrained_models": os.path.join(STORE, "pretrained_models")},
        "detect_thresholds": {"glip": 0.0, "sam3": 0.0},
        "stack": stack,
        "load_models": {"glip": True, "clip": False, "depth": False,
                        "xvlm": False, "blip2": False, "llm_qa": False},
        "crop_larger_margin": False,
        "ratio_box_area_to_image_area": 0.0,
        "device": "cuda:0",
        "max_detections": 0,
        "find_nms_iou": 0,
    })


def build_detector(stack):
    cfg = build_cfg(stack)
    if stack == "modern":
        from specguard.tools.modern.sam3 import SAM3Model
        det = SAM3Model(cfg)
    else:
        from specguard.tools.legacy import glip
        det = glip.GLIPModel(cfg)
    print(f"  detector threshold in wrapper: {det.threshold}", flush=True)
    return det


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


def detect(det, img, query):
    """Per-sample errors are recorded, not raised.

    SAM 3's text encoder caps at 32 tokens, so the longer RefCOCOg
    expressions make it raise. The executor catches such errors per sample and
    scores them as misses, so this pass has to do the same or it would not be
    comparable to the archived runs.
    """
    try:
        boxes = det.find(img, query)
    except Exception as e:
        return None, None, [], 0, f"{type(e).__name__}: {e}"
    scores = list(getattr(det, "last_scores", []) or [])
    if not boxes:
        return None, None, [], 0, None
    return (list(boxes[0]), (float(scores[0]) if scores else None),
            scores, len(boxes), None)


def control(det, stack, n):
    thr = E7_THR[stack]
    print(f">>> control on RefCOCO testA, first {n} samples, against the archived "
          f"e7_{stack}_b0 run (its threshold {thr})", flush=True)
    e7 = {}
    with open(E7 / f"e7_{stack}_b0_refcoco_records.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            e7[int(r["index"])] = r
    rows = rows_for("refcoco", "refs(unc).p", "testA")[:n]
    bad = whole = 0
    for r in rows:
        ref = e7[r["index"]]
        if r["query"] != ref["query"] or r["gt_xyxy"] != ref["gt_xyxy"]:
            sys.exit(f"[FATAL] row {r['index']} does not match the archived record")
        f = f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg"
        chw, W, H = load_chw(f)
        box, score, scores, ncand, err = detect(det, chw, r["query"])
        want = ref.get("pred_xyxy")
        if want is None:
            continue
        want = [int(v) for v in want]
        if score is None or score < thr:
            whole += 1
            if want != [0, 0, W, H]:
                bad += 1
                if bad <= 5:
                    print(f"  index {r['index']}: top score {score} below {thr} "
                          f"but the archived run did not return the whole image: {want}")
            continue
        got = from_find(box, H)
        if got != want:
            bad += 1
            if bad <= 5:
                print(f"  index {r['index']}: here {got}  archived {want}  score {score}")
    print(f"  {len(rows)} samples, {bad} mismatches, "
          f"{whole} where the archived run fell back to the whole image", flush=True)
    if bad:
        sys.exit("[FATAL] control failed; the pass would not be comparable to E7")
    print("  control passed\n", flush=True)


def run_pass(det, stack, which):
    OUT.mkdir(parents=True, exist_ok=True)
    IDS.mkdir(parents=True, exist_ok=True)
    for ds, (vdir, refs_file, splits) in SETS.items():
        if which not in splits:
            continue
        split = splits[which]
        rows = rows_for(vdir, refs_file, split)

        if which in ("val", "testB"):
            man = IDS / f"{ds}_{which}_full_fileorder.tsv"
            if not man.exists():
                with open(man, "w", newline="") as fh:
                    w = csv.writer(fh, delimiter="\t")
                    w.writerow(["index", "ref_id", "query"])
                    for r in rows:
                        w.writerow([r["index"], r["ref_id"], r["query"]])

        dest = OUT / f"e14_{stack}_{ds}_{which}.jsonl"
        done = set()
        if dest.exists():
            # A job killed mid-write leaves a partial last line, so stop at the
            # first line that does not parse and truncate the file there rather
            # than failing on it.
            good = []
            with open(dest) as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        print(f"    {dest.name}: truncated line, dropping it and "
                              f"everything after", flush=True)
                        break
                    good.append(line)
                    done.add(int(rec["index"]))
            with open(dest, "w") as fh:
                fh.writelines(good)
        todo = [r for r in rows if r["index"] not in done]
        print(f">>> {stack} {ds} {split}: {len(rows)} expressions, {len(done)} done, "
              f"{len(todo)} to run", flush=True)

        with open(dest, "a") as out:
            for k, r in enumerate(todo):
                f = f"{DATA}/coco/train2014/COCO_train2014_{r['image_id']:012d}.jpg"
                chw, W, H = load_chw(f)
                box, score, scores, ncand, err = detect(det, chw, r["query"])
                counts = {f"{t:.2f}": sum(1 for sc in scores if sc >= t) for t in GRID}
                rec = {"index": r["index"], "ref_id": r["ref_id"],
                       "query": r["query"], "gt_xyxy": r["gt_xyxy"],
                       "W": W, "H": H, "n_cand": ncand,
                       "top1_score": score,
                       "top1_pred": from_find(box, H) if box is not None else None,
                       "whole_image_pred": [0, 0, W, H],
                       "counts_at": counts, "error": err}
                out.write(json.dumps(rec) + "\n")
                out.flush()
                if (k + 1) % 500 == 0:
                    print(f"    {k+1}/{len(todo)}", flush=True)

        recs = [json.loads(l) for l in open(dest) if l.strip()]
        if len(recs) != len(rows):
            sys.exit(f"[FATAL] {dest.name} has {len(recs)} of {len(rows)} records")
        summarise(stack, f"{ds}_{which}", recs)


def summarise(stack, ds, recs):
    n = len(recs)
    corrected = 100 * sum(1 for r in recs
                          if r["top1_pred"] and iou(r["top1_pred"], r["gt_xyxy"]) >= 0.5) / n
    rows = []
    for t in GRID:
        key = f"{t:.2f}"
        empty = sum(1 for r in recs if r["counts_at"][key] == 0)
        mean_len = sum(r["counts_at"][key] for r in recs) / n
        hit = 0
        for r in recs:
            if r["counts_at"][key] == 0 or r["top1_pred"] is None:
                pred = r["whole_image_pred"]
            else:
                pred = r["top1_pred"]
            if iou(pred, r["gt_xyxy"]) >= 0.5:
                hit += 1
        rows.append({"threshold": t, "mean_candidates": round(mean_len, 2),
                     "empty_pct": round(100 * empty / n, 2),
                     "old_b0_acc": round(100 * hit / n, 2)})
    rep = {"stack": stack, "dataset": ds, "split": ds.rsplit("_", 1)[-1], "n": n,
           "corrected_b0_acc_iou50": round(corrected, 2),
           "note": ("corrected_b0 takes the top detection unconditionally, so it does "
                    "not depend on the threshold; old_b0_acc keeps the whole-image "
                    "fallback and is shown for comparison"),
           "grid": rows}
    with open(OUT / f"e14_{stack}_{ds}_summary.json", "w") as fh:
        json.dump(rep, fh, indent=2)
    print(f"\n  {stack} {ds}, n={n}")
    print(f"  corrected B0 (top-1 unconditional): {corrected:.2f}")
    print(f"  {'thr':>5s} {'mean cands':>11s} {'empty%':>8s} {'old B0':>8s}")
    for d in rows:
        print(f"  {d['threshold']:5.2f} {d['mean_candidates']:11.2f} "
              f"{d['empty_pct']:7.2f}% {d['old_b0_acc']:8.2f}")
    print(flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", required=True, choices=["legacy", "modern"])
    ap.add_argument("--control-n", type=int, default=300)
    ap.add_argument("--pass", dest="do_pass", action="store_true")
    ap.add_argument("--splits", default="val", choices=["val", "test", "testB"])
    args = ap.parse_args()
    det = build_detector(args.stack)
    control(det, args.stack, args.control_n)
    if args.do_pass:
        run_pass(det, args.stack, args.splits)
    else:
        print("control only; pass --pass to run the val passes")


if __name__ == "__main__":
    main()
