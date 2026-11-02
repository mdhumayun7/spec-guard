#!/usr/bin/env python3
"""E15: is there a decidable condition under which the program beats the detector?

The router runs the program on the gated set and the no-program baseline
everywhere else. Its gain over the baseline is therefore decided entirely
within the gated set: the program must win there more often than the baseline
does. This searches the pre-registered feature set for such a gate on one half
of the expressions and applies the chosen gate once to the other half.

Expressions are split by ref_id, so no referent appears in both halves. The
features, the gate forms and the selection rule are fixed in
docs/experiments.md, committed before this script was written. Half B is read
only to report.

Usage:
  python scripts/e15_gate_search.py --stack legacy --dataset refcoco --cell c5_ds
"""
import argparse
import csv
import json
import pickle
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from specguard_offline import (E7, FIND, MANIFEST, g1_fires, g2_fires,  # noqa: E402
                               programs_for, strip_fence)

OUT = REPO / "results" / "phase2b_offline"
DATA = Path("/home/mazaveri/hpc-prog/humayun/vipergpt_store/data")
DEPTH = re.compile(r"depth_order|is_behind|is_in_front|compute_depth|\bdepth\b", re.I)
SORTF = re.compile(r"\bsort\b|\bsorted\b|\bfilter\b", re.I)

BOOLS = ["g2_ok", "g1_ok", "is_spatial", "uses_depth", "uses_sort", "kind_patch"]
NUMS = ["n_find", "mean_arg_words", "query_tokens"]


def ref_ids(dataset):
    _, _, man = MANIFEST[dataset]
    with open(REPO / man, newline="") as fh:
        return {int(r[0]): int(r[1]) for r in list(csv.reader(fh, delimiter="\t"))[1:]}


def features(prog, rec):
    src = strip_fence(str(prog.get("program", "")))
    args = [m.group(2) for m in FIND.finditer(src)]
    words = [len(a.split()) for a in args]
    f1, _ = g1_fires(prog.get("program", ""))
    f2, _ = g2_fires(prog.get("program", ""), rec.get("query", ""))
    return {
        "g2_ok": not f2,
        "g1_ok": not f1,
        "is_spatial": bool(rec.get("is_spatial")),
        "uses_depth": bool(DEPTH.search(src)),
        "uses_sort": bool(SORTF.search(src)),
        "kind_patch": rec.get("kind") == "patch",
        "n_find": len(args),
        "mean_arg_words": (sum(words) / len(words)) if words else 0.0,
        "query_tokens": len(str(rec.get("query", "")).split()),
    }


def gates_for(featrows, idx_a):
    """Every gate form the pre-registration allows, built from half A only."""
    gates = []
    for b in BOOLS:
        gates.append((f"{b}", lambda r, b=b: r[b]))
    thresholds = {}
    for nm in NUMS:
        vals = sorted(featrows[i][nm] for i in idx_a)
        qs = sorted({round(np.percentile(vals, p), 4) for p in range(10, 100, 10)})
        thresholds[nm] = qs
        for t in qs:
            gates.append((f"{nm}>={t}", lambda r, nm=nm, t=t: r[nm] >= t))
    for i, b1 in enumerate(BOOLS):
        for b2 in BOOLS[i + 1:]:
            gates.append((f"{b1} & {b2}", lambda r, a=b1, b=b2: r[a] and r[b]))
    for b in BOOLS:
        for nm in NUMS:
            med = round(float(np.median([featrows[i][nm] for i in idx_a])), 4)
            gates.append((f"{b} & {nm}>={med}",
                          lambda r, b=b, nm=nm, t=med: r[b] and r[nm] >= t))
    return gates


def gain(idx, mask, pw, bw, n_total):
    """Router gain in accuracy points: program on the gated set, baseline off it."""
    g = sum(1 for i in idx if mask[i] and pw[i]) - sum(1 for i in idx if mask[i] and bw[i])
    return 100.0 * g / n_total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", default="legacy", choices=["legacy", "modern"])
    ap.add_argument("--dataset", required=True, choices=sorted(MANIFEST))
    ap.add_argument("--cell", required=True)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=4)
    args = ap.parse_args()

    pre, suf = f"e7_{args.stack}_", f"_{args.dataset}_records.jsonl"
    recs = [json.loads(l) for l in open(E7 / f"{pre}{args.cell}{suf}")]
    b0 = {int(r["index"]): r for r in
          (json.loads(l) for l in open(E7 / f"{pre}b0{suf}"))}
    pf = programs_for(args.cell, args.dataset)
    if pf is None:
        sys.exit(f"[FATAL] no program file for {args.cell} {args.dataset}")
    progs = [json.loads(l) for l in open(pf)]
    if len(progs) != len(recs):
        sys.exit(f"[FATAL] {len(progs)} programs against {len(recs)} records")

    rid = ref_ids(args.dataset)
    featrows, pw, bw, groups = {}, {}, {}, {}
    for p, r in zip(progs, recs):
        i = int(r["index"])
        ph = (r.get("iou") or 0) >= 0.5
        bh = (b0[i].get("iou") or 0) >= 0.5
        featrows[i] = features(p, r)
        pw[i] = ph and not bh
        bw[i] = bh and not ph
        groups[i] = rid[i]

    idx = sorted(featrows)
    uniq = sorted({groups[i] for i in idx})
    rng = np.random.default_rng(args.seed)
    perm = rng.permutation(len(uniq))
    half = set(uniq[k] for k in perm[: len(uniq) // 2])
    idx_a = [i for i in idx if groups[i] in half]
    idx_b = [i for i in idx if groups[i] not in half]

    base_b = 100.0 * sum(1 for i in idx_b
                         if (b0[i].get("iou") or 0) >= 0.5) / len(idx_b)
    print(f"{args.stack} {args.dataset} {args.cell}: {len(idx)} samples, "
          f"{len(uniq)} referents, half A {len(idx_a)}, half B {len(idx_b)}")
    print(f"baseline accuracy on half B: {base_b:.2f}\n")

    gates = gates_for(featrows, idx_a)
    print(f"evaluating {len(gates)} gates on half A")
    scored = []
    for name, fn in gates:
        mask = {i: bool(fn(featrows[i])) for i in idx}
        win = sum(1 for i in idx_a if mask[i] and pw[i])
        lose = sum(1 for i in idx_a if mask[i] and bw[i])
        if win <= lose:
            continue
        scored.append((gain(idx_a, mask, pw, bw, len(idx_a)), name, fn, win, lose,
                       sum(1 for i in idx_a if mask[i])))
    scored.sort(reverse=True, key=lambda t: t[0])
    print(f"{len(scored)} gates satisfy the win-over-loss condition on half A\n")
    print(f"  {'gain A':>7s} {'gated':>7s} {'win':>6s} {'lose':>6s}  gate")
    for g, name, _, win, lose, ng in scored[:8]:
        print(f"  {g:7.2f} {ng:7d} {win:6d} {lose:6d}  {name}")
    if not scored:
        print("\nH1 FALSIFIED on half A already: no gate wins more than it loses")
        OUT.mkdir(parents=True, exist_ok=True)
        dest = OUT / f"e15_gate_{args.stack}_{args.dataset}_{args.cell}.json"
        with open(dest, "w") as fh:
            json.dump({"stack": args.stack, "dataset": args.dataset,
                       "cell": args.cell, "n": len(idx), "referents": len(uniq),
                       "n_half_a": len(idx_a), "n_half_b": len(idx_b),
                       "gates_evaluated": len(gates), "gates_passing_on_a": 0,
                       "chosen_gate": None,
                       "half_b": {"baseline_acc": round(base_b, 2)},
                       "h1_holds": False,
                       "h1_falsified_on": "half A: no gate wins more than it loses",
                       "seed": args.seed}, fh, indent=2)
        print(f"written to {dest.relative_to(REPO)}")
        return

    gA, name, fn, winA, loseA, ngA = scored[0]
    mask = {i: bool(fn(featrows[i])) for i in idx}
    gB = gain(idx_b, mask, pw, bw, len(idx_b))
    winB = sum(1 for i in idx_b if mask[i] and pw[i])
    loseB = sum(1 for i in idx_b if mask[i] and bw[i])

    members = {}
    for i in idx_b:
        members.setdefault(groups[i], []).append(i)
    keys = list(members)
    rng2 = np.random.default_rng(args.seed)
    draws = np.empty(args.n_boot)
    for t in range(args.n_boot):
        pick = rng2.integers(0, len(keys), len(keys))
        sel = [i for k in pick for i in members[keys[k]]]
        draws[t] = gain(sel, mask, pw, bw, len(sel))
    lo, hi = np.percentile(draws, [2.5, 97.5])
    excl = lo > 0 or hi < 0

    print(f"\nchosen gate: {name}")
    print(f"  half A: gain {gA:+.2f}, gated {ngA}, win {winA}, lose {loseA}")
    print(f"  half B: gain {gB:+.2f}, gated {sum(1 for i in idx_b if mask[i])}, "
          f"win {winB}, lose {loseB}")
    print(f"  half B 95% CI ({lo:+.2f}, {hi:+.2f})  "
          f"{'excludes zero' if excl else 'includes zero'}")
    print(f"  router accuracy on half B: {base_b + gB:.2f} against "
          f"baseline {base_b:.2f}")
    print(f"\nH1 {'holds' if (gB > 0 and excl) else 'FALSIFIED'} for this cell")

    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"e15_gate_{args.stack}_{args.dataset}_{args.cell}.json"
    with open(dest, "w") as fh:
        json.dump({"stack": args.stack, "dataset": args.dataset, "cell": args.cell,
                   "n": len(idx), "referents": len(uniq),
                   "n_half_a": len(idx_a), "n_half_b": len(idx_b),
                   "gates_evaluated": len(gates),
                   "gates_passing_on_a": len(scored),
                   "chosen_gate": name,
                   "half_a": {"gain": round(gA, 2), "gated": ngA,
                              "win": winA, "lose": loseA},
                   "half_b": {"gain": round(gB, 2),
                              "gated": sum(1 for i in idx_b if mask[i]),
                              "win": winB, "lose": loseB,
                              "ci95": [round(float(lo), 2), round(float(hi), 2)],
                              "excludes_zero": bool(excl),
                              "baseline_acc": round(base_b, 2),
                              "router_acc": round(base_b + gB, 2)},
                   "top_gates_on_a": [{"gate": n2, "gain": round(g2, 2),
                                       "gated": ng2, "win": w2, "lose": l2}
                                      for g2, n2, _, w2, l2, ng2 in scored[:8]],
                   "h1_holds": bool(gB > 0 and excl),
                   "seed": args.seed, "n_boot": args.n_boot}, fh, indent=2)
    print(f"written to {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main()
