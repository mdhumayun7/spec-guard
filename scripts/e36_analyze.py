#!/usr/bin/env python
"""E36 analysis: C6 (no fallback idiom) against C5 on RefCOCO testA, 2026 stack, same rows.

Inputs (per generator g in ds, q7):
  C5: results/e18_e7/records/e7_modern_d34_c5_<g>_refcoco_records.jsonl   (archived, post-fix)
  C6: outputs/runs/*e7_modern_e36_c6_<g>_refcoco/records.jsonl            (this experiment)
  B0: results/phase2a_e14/e14_modern_refcoco_test.jsonl                   (corrected baseline, E14)
Per row: whole-image return (every coordinate within 1 px of the image box), no-patch result
(error or a non-patch kind), program hit at IoU 0.5, and two guarded variants:
  rule  = whole-image returns replaced by B0 (the registered G4 whole-image clause);
  g4    = whole-image or no-patch results replaced by B0 (the full G4 result check).
Paired C6 - C5 differences on identical rows; referent cluster bootstrap, 10,000 draws, seed 4.
Control (before any hypothesis): both record files have 5,657 rows with identical index sets, and the
C6 programs file has 5,657 programs. Output: results/e36/e36_results.json.
"""
import glob
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

N = 5657


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def ci(diff, cl, draws=10000, seed=4):
    g = {}
    for d, c in zip(diff, cl):
        g.setdefault(c, []).append(d)
    keys, rng, ms = list(g), random.Random(seed), []
    for _ in range(draws):
        s = t = 0
        for _ in range(len(keys)):
            x = g[keys[rng.randrange(len(keys))]]
            s += sum(x); t += len(x)
        ms.append(100.0 * s / t)
    ms.sort()
    return [round(100.0 * sum(diff) / len(diff), 2), round(ms[int(0.025 * draws)], 2),
            round(ms[int(0.975 * draws)], 2)]


def per_row(recs, b0):
    out = {}
    for r in recs:
        b = b0[r["index"]]
        W, H, p = b["W"], b["H"], r.get("pred_xyxy")
        whole = r.get("kind") == "patch" and p is not None and all(
            abs(u - v) <= 1 for u, v in zip(p, [0, 0, W, H]))
        nopatch = r.get("kind") != "patch" or p is None
        hp = (r.get("iou") or 0.0) >= 0.5
        hb = b["top1_pred"] is not None and iou_xyxy(b["top1_pred"], r["gt_xyxy"]) >= 0.5
        out[r["index"]] = {"whole": whole, "nopatch": nopatch, "prog": hp,
                           "rule": hb if whole else hp, "g4": hb if (whole or nopatch) else hp,
                           "ref": b["ref_id"]}
    return out


def main():
    b0 = {r["index"]: r for r in jl(REPO / "results/phase2a_e14/e14_modern_refcoco_test.jsonl")}
    res = {"control": {}, "cells": {}}
    gens = sys.argv[1:] or ["ds", "q7"]
    for g in gens:
        c5 = jl(REPO / f"results/e18_e7/records/e7_modern_d34_c5_{g}_refcoco_records.jsonl")
        arch = REPO / f"results/e36/records/e36_c6_{g}_refcoco_records.jsonl"
        f6 = [str(arch)] if arch.exists() else sorted(glob.glob(str(REPO / f"outputs/runs/*e7_modern_e36_c6_{g}_refcoco/records.jsonl")))
        assert f6, f"no C6 records for {g}"
        c6 = jl(f6[-1])
        ok = len(c5) == N and len(c6) == N and {r["index"] for r in c5} == {r["index"] for r in c6}
        res["control"][g] = {"c5_rows": len(c5), "c6_rows": len(c6), "same_index_set": ok, "c6_file": f6[-1]}
        if not ok:
            print("CONTROL FAILED, not evaluated:", g, res["control"][g]); continue
        a, b = per_row(c5, b0), per_row(c6, b0)
        idx = sorted(a)
        cl = [a[i]["ref"] for i in idx]
        cell = {}
        for k in ("whole", "nopatch", "prog", "rule", "g4"):
            cell[k] = {"c5": round(100 * sum(a[i][k] for i in idx) / N, 2),
                       "c6": round(100 * sum(b[i][k] for i in idx) / N, 2),
                       "c6_minus_c5": ci([int(b[i][k]) - int(a[i][k]) for i in idx], cl)}
        gt = {r["index"]: r["gt_xyxy"] for r in c5}
        cell["b0"] = round(100 * sum(1 for i in idx if b0[i]["top1_pred"] is not None
                                     and iou_xyxy(b0[i]["top1_pred"], gt[i]) >= 0.5) / N, 2)
        res["cells"][g] = cell
    h = {}
    for g, c in res["cells"].items():
        h[f"H1_{g}_whole_image_lower"] = c["whole"]["c6_minus_c5"][2] < 0
        h[f"H2_{g}_nopatch_higher"] = c["nopatch"]["c6_minus_c5"][1] > 0
    res["hypotheses"] = h
    out = REPO / "results/e36/e36_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
