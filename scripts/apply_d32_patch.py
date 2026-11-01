#!/usr/bin/env python3
"""Apply the D32 replacement records to the Qwen3-VL RefCOCOg baseline.

Replaces the four records whose prompt carried CSV quoting with the
re-run records, recomputes the derived numbers in the summary, and leaves
every non-derived field untouched. The pre-patch files are in git at
commit af6c76b, so no backup copy is written.

Usage:
  python scripts/apply_d32_patch.py --dataset refcocog
  python scripts/apply_d32_patch.py --dataset refcocog --write
"""
import argparse
import json

OUT = "results/phase2a_qwen3vl"
DERIVED = {"n", "spatial", "non_spatial", "overall_acc_iou50", "unparsed"}


def acc(rs):
    return round(100 * sum(1 for r in rs if (r.get("iou") or 0) >= 0.5) / len(rs), 2) if rs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    rec_p = f"{OUT}/qwen3vl_{args.dataset}_records.jsonl"
    sum_p = f"{OUT}/qwen3vl_{args.dataset}_summary.json"
    pat_p = f"{OUT}/qwen3vl_{args.dataset}_d32_rerun.jsonl"

    recs = [json.loads(l) for l in open(rec_p)]
    patch = {int(r["index"]): r for r in (json.loads(l) for l in open(pat_p))}
    old_sum = json.load(open(sum_p))

    seen = 0
    for i, r in enumerate(recs):
        idx = int(r["index"])
        if idx in patch:
            recs[i] = patch[idx]
            seen += 1
    if seen != len(patch):
        raise SystemExit(f"ABORT: patch has {len(patch)} records but {seen} matched")

    sp = [r for r in recs if r.get("is_spatial")]
    ns = [r for r in recs if not r.get("is_spatial")]
    new_sum = dict(old_sum)
    new_sum["n"] = len(recs)
    new_sum["spatial"] = {"n": len(sp), "acc_iou50": acc(sp)}
    new_sum["non_spatial"] = {"n": len(ns), "acc_iou50": acc(ns)}
    new_sum["overall_acc_iou50"] = acc(recs)
    new_sum["unparsed"] = sum(1 for r in recs if r.get("error") == "unparsed")
    new_sum["d32_patched_indices"] = sorted(patch)

    print(f"patched {seen} records in {rec_p}\n")
    for k in ("overall_acc_iou50", "unparsed"):
        print(f"  {k:22s} {old_sum[k]} -> {new_sum[k]}"
              f"{'   CHANGED' if old_sum[k] != new_sum[k] else ''}")
    for k in ("spatial", "non_spatial"):
        a, b = old_sum[k]["acc_iou50"], new_sum[k]["acc_iou50"]
        print(f"  {k:22s} {a} -> {b}{'   CHANGED' if a != b else ''}")
    untouched = sorted(set(old_sum) - DERIVED)
    print(f"\n  non-derived fields left as they were: {untouched}")

    if not args.write:
        print("\ndry run: nothing written (pass --write to apply)")
        return

    with open(rec_p, "w") as fh:
        for r in recs:
            fh.write(json.dumps(r) + "\n")
    with open(sum_p, "w") as fh:
        json.dump(new_sum, fh, indent=1)
    print(f"\nwritten {rec_p} and {sum_p}")


if __name__ == "__main__":
    main()
