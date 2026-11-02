#!/usr/bin/env python3
"""How much room any router has above the no-program baseline.

Spec-Guard routes between the program and the perception module. Its ceiling
is the share of samples where exactly one of the two is correct and it is the
program: those are the only samples a router can win that the baseline does
not already win. This counts them per cell, with no execution.

The union figure is an ORACLE UPPER BOUND, reachable only by a router that
decides every sample correctly. It is not an accuracy and must never be
reported as one.

Usage:
  python scripts/routing_headroom.py --stack legacy
"""
import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
E7 = REPO / "results" / "phase2a_e7" / "records"
OUT = REPO / "results" / "phase2b_offline"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", default="legacy", choices=["legacy", "modern"])
    args = ap.parse_args()

    report = {"stack": args.stack, "note": (
        "oracle_union is the ceiling of a perfect router between the program and "
        "the baseline; it is an upper bound, not an accuracy"), "cells": {}}

    for ds in ("refcoco", "refcocop", "refcocog"):
        pre, suf = f"e7_{args.stack}_", f"_{ds}_records.jsonl"
        b0f = E7 / f"{pre}b0{suf}"
        if not b0f.exists():
            continue
        b0 = {int(r["index"]): (r.get("iou") or 0) >= 0.5
              for r in (json.loads(l) for l in open(b0f))}
        cells = sorted(p.name[len(pre):-len(suf)] for p in E7.glob(f"{pre}*{suf}"))
        print(f"\n{args.stack} {ds}")
        hdr = (f"{'cell':10s} {'n':>6s} {'prog':>7s} {'B0':>7s} {'prog>B0':>8s} "
               f"{'B0>prog':>8s} {'neither':>8s} {'headroom':>9s} {'oracle*':>8s}")
        print(hdr)
        print("-" * len(hdr))
        for cell in cells:
            if cell == "b0":
                continue
            recs = [json.loads(l) for l in open(E7 / f"{pre}{cell}{suf}")]
            n = len(recs)
            pw = bw = both = none = 0
            for r in recs:
                p = (r.get("iou") or 0) >= 0.5
                b = b0[int(r["index"])]
                both += p and b
                pw += p and not b
                bw += b and not p
                none += (not p) and (not b)
            prog = 100 * (both + pw) / n
            base = 100 * (both + bw) / n
            head = 100 * pw / n
            oracle = 100 * (n - none) / n
            report["cells"][f"{ds}/{cell}"] = {
                "n": n, "program_acc": round(prog, 2), "b0_acc": round(base, 2),
                "program_wins_b0_loses": pw, "b0_wins_program_loses": bw,
                "both": both, "neither": none,
                "headroom_pct": round(head, 2),
                "oracle_union_upper_bound": round(oracle, 2)}
            print(f"{cell:10s} {n:6d} {prog:7.2f} {base:7.2f} {pw:8d} {bw:8d} "
                  f"{none:8d} {head:8.2f}% {oracle:8.2f}")
    print("\n* oracle is the ceiling of a perfect router, not an accuracy")
    print("  headroom = share of samples the program wins and the baseline loses;")
    print("  a router cannot beat the baseline by more than this, and only by")
    print("  identifying those samples without seeing the answer.")
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"routing_headroom_{args.stack}.json"
    with open(dest, "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"\nwritten to {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main()
