#!/usr/bin/env python3
"""Cluster bootstrap confidence intervals for the complementarity figures.

Expressions are not independent: two to four of them refer to the same
object, so the resampling unit is the ref_id, not the sample. ref_id comes
from the Phase 1 file-order manifest, joined to the records on index.

Three quantities are resampled:

  rescue_rate  of the samples the baseline gets wrong, the share the
               pipeline gets right
  union_gain   the oracle union accuracy minus the baseline accuracy, in
               accuracy points, attainable only with a perfect selector
  paired_delta the pipeline's accuracy minus the baseline's, in points

Significance follows the project convention: a cluster bootstrap interval
that excludes zero. For rescue_rate zero is not a meaningful null, so the
interval is reported as a precision statement only.

Usage:
  python scripts/complementarity_ci.py --dataset refcoco
  python scripts/complementarity_ci.py --dataset refcocog --systems b0 c5_ds
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
E7 = REPO / "results" / "phase2a_e7" / "records"
QWEN = REPO / "results" / "phase2a_qwen3vl"
OUT = REPO / "results" / "phase2a_complementarity"
IOU_HIT = 0.5

MANIFEST = {
    "refcoco":  "eval/sample_ids/refcoco_testA_full_fileorder.tsv",
    "refcocop": "eval/sample_ids/refcocop_testA_full_fileorder.tsv",
    "refcocog": "eval/sample_ids/refcocog_test_full_fileorder.tsv",
}


def load_hits(path):
    idx, hit = [], []
    with open(path) as fh:
        for line in fh:
            r = json.loads(line)
            idx.append(int(r["index"]))
            hit.append((r.get("iou") or 0.0) >= IOU_HIT)
    return np.array(idx), np.array(hit, dtype=bool)


def point_and_ci(prog, base, groups, n_boot, seed):
    """prog, base: bool arrays. groups: array of cluster index per sample."""
    uniq = np.unique(groups)
    members = [np.flatnonzero(groups == g) for g in uniq]

    def stats(p, b):
        n = len(p)
        bw = int((~b).sum())
        po = int((p & ~b).sum())
        union = int((p | b).sum())
        return {
            "rescue_rate": 100.0 * po / bw if bw else np.nan,
            "union_gain": 100.0 * (union - b.sum()) / n,
            "paired_delta": 100.0 * (p.sum() - b.sum()) / n,
        }

    point = stats(prog, base)
    rng = np.random.default_rng(seed)
    draws = {k: np.empty(n_boot) for k in point}
    for t in range(n_boot):
        pick = rng.integers(0, len(members), len(members))
        sel = np.concatenate([members[i] for i in pick])
        s = stats(prog[sel], base[sel])
        for k in draws:
            draws[k][t] = s[k]
    out = {}
    for k, v in point.items():
        d = draws[k][~np.isnan(draws[k])]
        lo, hi = np.percentile(d, [2.5, 97.5])
        out[k] = {"point": round(float(v), 2),
                  "ci95": [round(float(lo), 2), round(float(hi), 2)],
                  "boot_n": int(d.size)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=sorted(MANIFEST))
    ap.add_argument("--stack", default="modern", choices=["modern", "legacy"])
    ap.add_argument("--systems", nargs="*", default=None)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=4)
    args = ap.parse_args()

    with open(REPO / MANIFEST[args.dataset], newline="") as fh:
        rows = list(csv.reader(fh, delimiter="\t"))[1:]
    refof = {int(r[0]): int(r[1]) for r in rows}

    bidx, bhit = load_hits(QWEN / f"qwen3vl_{args.dataset}_records.jsonl")
    order = np.argsort(bidx)
    bidx, bhit = bidx[order], bhit[order]
    groups = np.array([refof[i] for i in bidx])
    print(f"{args.dataset}: {len(bidx)} samples in {len(np.unique(groups))} ref_id clusters, "
          f"{args.n_boot} bootstrap draws, seed {args.seed}")

    prefix, suffix = f"e7_{args.stack}_", f"_{args.dataset}_records.jsonl"
    avail = sorted(p.name[len(prefix):-len(suffix)] for p in E7.glob(f"{prefix}*{suffix}"))
    systems = args.systems or avail

    report = {"dataset": args.dataset, "stack": args.stack, "n_boot": args.n_boot,
              "seed": args.seed, "cluster_unit": "ref_id",
              "n_clusters": int(len(np.unique(groups))), "cells": {}}

    hdr = (f"\n{'cell':10s} {'rescue%':>8s} {'95% CI':>18s} "
           f"{'union gain':>11s} {'95% CI':>18s} {'excl 0':>7s}")
    print(hdr)
    print("-" * (len(hdr) - 1))
    for cell in systems:
        pidx, phit = load_hits(E7 / f"{prefix}{cell}{suffix}")
        o = np.argsort(pidx)
        if not np.array_equal(pidx[o], bidx):
            raise SystemExit(f"ABORT: index sets differ for {cell}")
        res = point_and_ci(phit[o], bhit, groups, args.n_boot, args.seed)
        report["cells"][cell] = res
        r, u = res["rescue_rate"], res["union_gain"]
        excl = "yes" if (u["ci95"][0] > 0 or u["ci95"][1] < 0) else "no"
        print(f"{cell:10s} {r['point']:8.2f} "
              f"{'(%.2f, %.2f)' % tuple(r['ci95']):>18s} "
              f"{u['point']:11.2f} {'(%.2f, %.2f)' % tuple(u['ci95']):>18s} {excl:>7s}")

    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"complementarity_ci_{args.stack}_{args.dataset}.json"
    with open(dest, "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    print(f"\nwritten to {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main()
