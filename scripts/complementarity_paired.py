#!/usr/bin/env python3
"""Paired cluster bootstrap of the difference between two cells' complementarity.

Two separately computed intervals that overlap say nothing about their
difference. This resamples ref_id clusters once per draw and computes both
cells on the same resample, so the difference is paired and its interval is
the one to read.

Usage:
  python scripts/complementarity_paired.py --dataset refcoco --a c5_ds --b b0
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
    i = np.array(idx)
    o = np.argsort(i)
    return i[o], np.array(hit, dtype=bool)[o]


def rates(p, b):
    n = len(p)
    bw = int((~b).sum())
    return (100.0 * int((p & ~b).sum()) / bw if bw else np.nan,
            100.0 * (int((p | b).sum()) - int(b.sum())) / n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=sorted(MANIFEST))
    ap.add_argument("--stack", default="modern")
    ap.add_argument("--a", required=True, help="cell under test, e.g. c5_ds")
    ap.add_argument("--b", required=True, help="reference cell, e.g. b0")
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--records-dir", default=str(E7),
                    help="directory of e7_<stack>_<cell>_<dataset>_records.jsonl (E18: results/e18_e7/records)")
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()

    with open(REPO / MANIFEST[args.dataset], newline="") as fh:
        rows = list(csv.reader(fh, delimiter="\t"))[1:]
    refof = {int(r[0]): int(r[1]) for r in rows}

    bidx, bhit = load_hits(QWEN / f"qwen3vl_{args.dataset}_records.jsonl")
    pre, suf = f"e7_{args.stack}_", f"_{args.dataset}_records.jsonl"
    rdir = Path(args.records_dir)
    ai, ah = load_hits(rdir / f"{pre}{args.a}{suf}")
    bi, bh = load_hits(rdir / f"{pre}{args.b}{suf}")
    if not (np.array_equal(ai, bidx) and np.array_equal(bi, bidx)):
        raise SystemExit("ABORT: index sets differ")

    groups = np.array([refof[i] for i in bidx])
    uniq = np.unique(groups)
    members = [np.flatnonzero(groups == g) for g in uniq]

    ra, ua = rates(ah, bhit)
    rb, ub = rates(bh, bhit)
    rng = np.random.default_rng(args.seed)
    dr = np.empty(args.n_boot)
    du = np.empty(args.n_boot)
    for t in range(args.n_boot):
        pick = rng.integers(0, len(members), len(members))
        sel = np.concatenate([members[i] for i in pick])
        base = bhit[sel]
        x1, y1 = rates(ah[sel], base)
        x2, y2 = rates(bh[sel], base)
        dr[t], du[t] = x1 - x2, y1 - y2

    rep = {"dataset": args.dataset, "stack": args.stack, "a": args.a, "b": args.b,
           "n_boot": args.n_boot, "seed": args.seed, "cluster_unit": "ref_id",
           "n_clusters": int(len(uniq))}
    print(f"{args.dataset}  {args.a} minus {args.b}   "
          f"{len(uniq)} clusters, {args.n_boot} draws, seed {args.seed}\n")
    for name, pa, pb, d in (("rescue_rate", ra, rb, dr), ("union_gain", ua, ub, du)):
        d = d[~np.isnan(d)]
        lo, hi = np.percentile(d, [2.5, 97.5])
        excl = lo > 0 or hi < 0
        rep[name] = {"a": round(float(pa), 2), "b": round(float(pb), 2),
                     "diff": round(float(pa - pb), 2),
                     "ci95": [round(float(lo), 2), round(float(hi), 2)],
                     "excludes_zero": bool(excl)}
        print(f"  {name:12s} {args.a}={pa:6.2f}  {args.b}={pb:6.2f}  "
              f"diff={pa-pb:+6.2f}  95% CI ({lo:+.2f}, {hi:+.2f})  "
              f"{'significant' if excl else 'not significant'}")

    out = Path(args.out_dir)
    if not out.is_absolute():
        out = REPO / out
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"paired_{args.stack}_{args.dataset}_{args.a}_vs_{args.b}.json"
    with open(dest, "w") as fh:
        json.dump(rep, fh, indent=2, sort_keys=True)
    print(f"\nwritten to {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main()
