#!/usr/bin/env python3
"""E11: compare two executions of the same cell, sample by sample.

The two runs share programs, stack, node and shard count, so any difference
between them is execution variance and nothing else. The aggregate difference
is the number the paper needs; the per-sample breakdown is what decides
whether the mechanism is the one already identified.

Usage:
  python scripts/e11_compare.py
"""
import glob
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results" / "phase2a_e11"
IOU_HIT = 0.5


def load(tag):
    dirs = sorted(glob.glob(str(REPO / "outputs" / "runs" / f"*{tag}")))
    if not dirs:
        sys.exit(f"[FATAL] no run directory for {tag}")
    d = Path(dirs[-1])
    recs = [json.loads(l) for l in open(d / "records.jsonl")]
    return d.name, recs


def acc(recs):
    return 100.0 * sum(1 for r in recs if (r.get("iou") or 0) >= IOU_HIT) / len(recs)


def main():
    d1, a = load("e11_execvar_rep1")
    d2, b = load("e11_execvar_rep2")
    print(f"rep1 {d1}  n={len(a)}")
    print(f"rep2 {d2}  n={len(b)}")
    if len(a) != len(b):
        sys.exit("[FATAL] record counts differ")

    by_b = {int(r["index"]): r for r in b}
    diffs = []
    for r in a:
        s = by_b[int(r["index"])]
        if r["query"] != s["query"] or r["gt_xyxy"] != s["gt_xyxy"]:
            sys.exit(f"[FATAL] sample {r['index']} is not the same sample in both runs")
        box_diff = r.get("pred_xyxy") != s.get("pred_xyxy")
        err_diff = (r.get("error") or None) != (s.get("error") or None)
        if box_diff or err_diff:
            diffs.append((r, s, box_diff, err_diff))

    a1, a2 = acc(a), acc(b)
    print(f"\naccuracy  rep1 {a1:.4f}   rep2 {a2:.4f}   |diff| {abs(a1-a2):.4f}")
    print(f"samples differing in any way: {len(diffs)} of {len(a)}")

    timeout = flip = other = 0
    for r, s, box_diff, err_diff in diffs:
        e1 = (r.get("error") or "")
        e2 = (s.get("error") or "")
        if "timeout" in e1.lower() or "timeout" in e2.lower():
            timeout += 1
        elif box_diff and not err_diff and not e1 and not e2:
            flip += 1
        else:
            other += 1
    print(f"  attributable to a timeout        : {timeout}")
    print(f"  candidate-selection flip         : {flip}")
    print(f"  neither of the two mechanisms    : {other}")

    print(f"\nfirst differing samples:")
    for r, s, box_diff, err_diff in diffs[:20]:
        h1 = (r.get('iou') or 0) >= IOU_HIT
        h2 = (s.get('iou') or 0) >= IOU_HIT
        print(f"  index {r['index']}  hit {h1} -> {h2}")
        print(f"    iou  {r.get('iou')} -> {s.get('iou')}")
        print(f"    box  {r.get('pred_xyxy')} -> {s.get('pred_xyxy')}")
        if err_diff:
            print(f"    err  {r.get('error')!r} -> {s.get('error')!r}")

    rep = {"rep1_dir": d1, "rep2_dir": d2, "n": len(a),
           "acc_rep1": round(a1, 4), "acc_rep2": round(a2, 4),
           "abs_acc_diff": round(abs(a1 - a2), 4),
           "n_differing": len(diffs),
           "attributed": {"timeout": timeout, "selection_flip": flip, "other": other},
           "h1_falsified": bool(abs(a1 - a2) > 0.05),
           "h2_falsified": bool(other > 0),
           "differing_indices": [int(r["index"]) for r, _, _, _ in diffs]}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "e11_execution_variance.json", "w") as fh:
        json.dump(rep, fh, indent=2)
    print(f"\nH1 (diff <= 0.05): {'FALSIFIED' if rep['h1_falsified'] else 'holds'}")
    print(f"H2 (only two mechanisms): {'FALSIFIED' if rep['h2_falsified'] else 'holds'}")
    print(f"written to {(OUT / 'e11_execution_variance.json').relative_to(REPO)}")


if __name__ == "__main__":
    main()
