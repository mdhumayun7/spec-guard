#!/usr/bin/env python3
"""Complementarity between the Qwen3-VL baseline and the program pipeline.

For each program condition, builds the paired 2x2 table against the
Qwen3-VL-8B baseline on the same samples and reports how many samples
the program pipeline grounds correctly that the baseline does not.

Records are joined on the file-order index. Before any count is produced
the two sets are checked sample by sample on query text and ground-truth
box; a single mismatch aborts the run.

The union figure is an ORACLE UPPER BOUND, obtainable only with a perfect
selector between the two systems. It is not an accuracy and must never be
reported as one.

Usage:
  python scripts/complementarity.py --dataset refcoco
  python scripts/complementarity.py --dataset refcoco --stack legacy
"""
import argparse
import json
from math import comb
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
E7 = REPO / "results" / "phase2a_e7" / "records"
QWEN = REPO / "results" / "phase2a_qwen3vl"
OUT = REPO / "results" / "phase2a_complementarity"
IOU_HIT = 0.5


def load(path):
    with open(path) as fh:
        return [json.loads(line) for line in fh]


def mcnemar_exact(b, c):
    """Two-sided exact McNemar on the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    lo, hi = min(b, c), max(b, c)
    tail_lo = sum(comb(n, k) for k in range(0, lo + 1)) / 2 ** n
    tail_hi = sum(comb(n, k) for k in range(hi, n + 1)) / 2 ** n
    return min(1.0, 2 * min(tail_lo, tail_hi))


def check_alignment(a, b, name_a, name_b):
    if len(a) != len(b):
        raise SystemExit(f"ABORT: {name_a} has {len(a)} records, {name_b} has {len(b)}")
    for i, (x, y) in enumerate(zip(a, b)):
        if x["index"] != y["index"]:
            raise SystemExit(f"ABORT: index mismatch at row {i}: "
                             f"{name_a}={x['index']} {name_b}={y['index']}")
        if x["query"] != y["query"]:
            raise SystemExit(f"ABORT: query mismatch at index {x['index']}:\n"
                             f"  {name_a}: {x['query']!r}\n  {name_b}: {y['query']!r}")
        if x["gt_xyxy"] != y["gt_xyxy"]:
            raise SystemExit(f"ABORT: gt_xyxy mismatch at index {x['index']}:\n"
                             f"  {name_a}: {x['gt_xyxy']}\n  {name_b}: {y['gt_xyxy']}")


def hits(records):
    return [(r.get("iou") or 0.0) >= IOU_HIT for r in records]


def table(sys_hit, base_hit, mask=None):
    idx = range(len(sys_hit))
    if mask is not None:
        idx = [i for i in idx if mask[i]]
    both = sum(1 for i in idx if sys_hit[i] and base_hit[i])
    sys_only = sum(1 for i in idx if sys_hit[i] and not base_hit[i])
    base_only = sum(1 for i in idx if base_hit[i] and not sys_hit[i])
    neither = sum(1 for i in idx if not sys_hit[i] and not base_hit[i])
    n = both + sys_only + base_only + neither
    base_wrong = sys_only + neither
    return {
        "n": n,
        "both_correct": both,
        "program_only": sys_only,
        "baseline_only": base_only,
        "neither": neither,
        "program_acc": round(100 * (both + sys_only) / n, 2) if n else None,
        "baseline_acc": round(100 * (both + base_only) / n, 2) if n else None,
        "baseline_wrong": base_wrong,
        "rescued_of_baseline_wrong": sys_only,
        "rescue_rate": round(100 * sys_only / base_wrong, 2) if base_wrong else None,
        "oracle_union_upper_bound": round(100 * (n - neither) / n, 2) if n else None,
        "mcnemar_exact_p": round(mcnemar_exact(sys_only, base_only), 6),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=["refcoco", "refcocop", "refcocog"])
    ap.add_argument("--stack", default="modern", choices=["modern", "legacy"])
    ap.add_argument("--systems", nargs="*", default=None,
                    help="E7 cell names, e.g. b0 c5_ds c5_q7. Default: all present.")
    args = ap.parse_args()

    base = load(QWEN / f"qwen3vl_{args.dataset}_records.jsonl")
    base_hit = hits(base)
    spatial = [bool(r.get("is_spatial")) for r in base]

    prefix = f"e7_{args.stack}_"
    suffix = f"_{args.dataset}_records.jsonl"
    avail = sorted(p.name[len(prefix):-len(suffix)]
                   for p in E7.glob(f"{prefix}*{suffix}"))
    systems = args.systems or avail
    missing = [s for s in systems if s not in avail]
    if missing:
        raise SystemExit(f"ABORT: no records for {missing}; available: {avail}")

    report = {
        "dataset": args.dataset,
        "stack": args.stack,
        "iou_threshold": IOU_HIT,
        "baseline": "Qwen3-VL-8B-Instruct (E9, job 32996)",
        "note": ("oracle_union_upper_bound requires a perfect selector between the "
                 "two systems; it is an upper bound, not an accuracy"),
        "cells": {},
    }

    hdr = (f"{'cell':10s} {'n':>6s} {'prog':>7s} {'qwen':>7s} {'both':>6s} "
           f"{'prog>q':>7s} {'q>prog':>7s} {'none':>6s} {'rescue%':>8s} "
           f"{'union*':>7s} {'McNemar p':>10s}")
    print(f"\n{args.dataset}  stack={args.stack}  (IoU >= {IOU_HIT})")
    print(hdr)
    print("-" * len(hdr))

    for cell in systems:
        recs = load(E7 / f"{prefix}{cell}{suffix}")
        check_alignment(recs, base, f"e7_{args.stack}_{cell}", "qwen3vl")
        sh = hits(recs)
        overall = table(sh, base_hit)
        entry = {
            "overall": overall,
            "spatial": table(sh, base_hit, mask=spatial),
            "non_spatial": table(sh, base_hit, mask=[not s for s in spatial]),
            "program_only_indices": [base[i]["index"] for i in range(len(sh))
                                     if sh[i] and not base_hit[i]],
        }
        report["cells"][cell] = entry
        o = overall
        print(f"{cell:10s} {o['n']:6d} {o['program_acc']:7.2f} {o['baseline_acc']:7.2f} "
              f"{o['both_correct']:6d} {o['program_only']:7d} {o['baseline_only']:7d} "
              f"{o['neither']:6d} {o['rescue_rate']:8.2f} "
              f"{o['oracle_union_upper_bound']:7.2f} {o['mcnemar_exact_p']:10.6f}")

    print("\n* union is an oracle upper bound, not an accuracy")
    print("  prog>q = program correct, baseline wrong (the complementarity count)")
    print("  rescue% = prog>q as a share of all samples the baseline gets wrong")

    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"complementarity_{args.stack}_{args.dataset}.json"
    with open(dest, "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    print(f"\nwritten to {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main()
