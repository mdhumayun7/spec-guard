#!/usr/bin/env python
"""E30 and E31 analysis (registered; docs/experiments.md). Reads the run shards, checks the control,
scores every system on every row, tests the registered hypotheses and writes results/<exp>/<exp>_results.json.

Metrics, defined before any run:
  sample F1 (E30): predictions and ground-truth boxes matched greedily at IoU >= 0.5 (highest IoU pair
    first, each box used once); F1 = 2TP / (2TP + FP + FN); an empty prediction on a no-target row
    scores 1, any box on a no-target row scores 0. This is the definition of VGE (arXiv 2611.22625,
    Supplementary S3.4), so the numbers are on the same scale as its Table 1.
  exact-set accuracy (E30): every target matched and no extra box (GREC Precision@(F1=1, IoU>=0.5)).
  no-target accuracy (E30): exact-set accuracy on the no-target rows (GREC N-acc).
  Acc@0.5, 0.75, 0.9 (E31): the first answer box has IoU >= threshold with the one target (Ref-Adv).
A row whose run raised, or that is missing, scores as an empty answer (never dropped).
Confidence intervals: paired bootstrap, 2,000 resamples, seed 0, clustered by ref_id (E30) or by row (E31).
Usage: python scripts/e30_e31_analyze.py --exp e30 --split testA    |   --exp e31
"""
import argparse
import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def match(pred, gt, thr=0.5):
    """greedy one-to-one matching, highest IoU first; returns TP, FP, FN"""
    pairs = sorted(((iou(p, g), i, j) for i, p in enumerate(pred) for j, g in enumerate(gt)), reverse=True)
    up, ug, tp = set(), set(), 0
    for v, i, j in pairs:
        if v < thr:
            break
        if i in up or j in ug:
            continue
        up.add(i)
        ug.add(j)
        tp += 1
    return tp, len(pred) - tp, len(gt) - tp


def sample_f1(pred, gt):
    if not gt:
        return 1.0 if not pred else 0.0
    tp, fp, fn = match(pred, gt)
    return 2 * tp / (2 * tp + fp + fn)


def exact(pred, gt):
    if not gt:
        return float(not pred)
    tp, fp, fn = match(pred, gt)
    return float(fp == 0 and fn == 0)


def acc_at(pred, gt, thr):
    return float(bool(pred) and iou(pred[0], gt[0]) >= thr)


def self_test():
    """control (c): the metric on hand-made cases"""
    b = [0, 0, 10, 10]
    assert sample_f1([], []) == 1.0 and sample_f1([b], []) == 0.0
    assert sample_f1([b], [b]) == 1.0 and sample_f1([], [b]) == 0.0
    assert abs(sample_f1([b], [b, [20, 20, 30, 30]]) - 2 / 3) < 1e-9
    assert abs(sample_f1([b, [50, 50, 60, 60]], [b]) - 2 / 3) < 1e-9
    assert sample_f1([[0, 0, 10, 10], [0, 0, 10, 10]], [b]) == 2 / 3       # a duplicate box is a false positive
    assert exact([b], [b]) == 1.0 and exact([b, b], [b]) == 0.0 and exact([], []) == 1.0
    assert acc_at([[0, 0, 10, 10]], [[0, 0, 10, 14]], 0.5) == 1.0 and acc_at([], [b], 0.5) == 0.0
    assert iou([0, 0, 10, 10], [5, 0, 15, 10]) == 50 / 150
    return "passed"


def boot(diff, clusters, n=2000, seed=0):
    """paired cluster bootstrap of the mean of per-row differences; 95% interval"""
    rng = np.random.default_rng(seed)
    keys = sorted(set(clusters))
    idx = {k: [] for k in keys}
    for i, c in enumerate(clusters):
        idx[c].append(i)
    s = np.array([sum(diff[i] for i in idx[k]) for k in keys])
    m = np.array([len(idx[k]) for k in keys])
    draws = rng.integers(0, len(keys), size=(n, len(keys)))
    est = s[draws].sum(1) / m[draws].sum(1)
    return [round(100 * float(np.percentile(est, 2.5)), 2), round(100 * float(np.percentile(est, 97.5)), 2)]


def load(exp, tag):
    recs = {}
    for f in sorted((REPO / f"results/{exp}/runs").glob(f"{tag}_shard*of*.jsonl")):
        if "_smoke" in f.name:
            continue
        for l in open(f):
            x = json.loads(l)
            recs[x["id"]] = x
    return recs


def pct(v):
    return round(100 * float(np.mean(v)), 2) if len(v) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", choices=["e30", "e31"], required=True)
    ap.add_argument("--split", default="testA")
    a = ap.parse_args()
    tag = f"e30_{a.split}" if a.exp == "e30" else "e31"
    man = REPO / ("eval/sample_ids/" + (f"e30_grefcoco_{a.split}.jsonl" if a.exp == "e30" else "e31_refadv_s.jsonl"))
    rows = [json.loads(l) for l in open(man)]
    recs = load(a.exp, tag)
    ctrl = {"metric_self_test": self_test(), "rows": len(rows), "records": len(recs),
            "missing": sum(1 for r in rows if r["id"] not in recs),
            "errors": sum(1 for r in rows if (recs.get(r["id"]) or {}).get("error")),
            "extra_records": len(set(recs) - {r["id"] for r in rows})}
    ctrl["passed"] = ctrl["missing"] == 0 and ctrl["extra_records"] == 0 and ctrl["errors"] <= 0.01 * len(rows)
    print("control:", ctrl)

    def pred(r, sysname):
        x = recs.get(r["id"]) or {}
        if x.get("error"):
            return []
        if sysname == "vlm":
            return x.get("vlm_boxes") or []
        if sysname == "program":
            return [x["program_box"]] if x.get("program_box") else []
        if sysname == "b0":
            return [x["b0_box"]] if x.get("b0_box") else []
        return x.get("answer_boxes") or []

    out = {"experiment": a.exp, "split": a.split if a.exp == "e30" else "ref-adv-s", "control": ctrl}
    if a.exp == "e30":
        systems = {"router": "router", "qwen3vl": "vlm"}
        cl = [r["ref_id"] for r in rows]
        groups = {"all": lambda r: True, "none": lambda r: r["n_targets"] == 0,
                  "single": lambda r: r["n_targets"] == 1, "multiple": lambda r: r["n_targets"] > 1}
        f1 = {s: [sample_f1(pred(r, k), r["gt"]) for r in rows] for s, k in systems.items()}
        ex = {s: [exact(pred(r, k), r["gt"]) for r in rows] for s, k in systems.items()}
        out["scores"] = {s: {g: {"n": sum(map(fn, rows)), "sample_f1": pct([f1[s][i] for i, r in enumerate(rows) if fn(r)]),
                                 "exact_set": pct([ex[s][i] for i, r in enumerate(rows) if fn(r)])}
                             for g, fn in groups.items()} for s in systems}

        def diff(metric, g):
            ids = [i for i, r in enumerate(rows) if groups[g](r)]
            d = [metric["router"][i] - metric["qwen3vl"][i] for i in ids]
            return {"diff": round(100 * float(np.mean(d)), 2), "ci95": boot(d, [cl[i] for i in ids])}
        h = {"H1 router above Qwen3-VL-8B on no-target accuracy": diff(ex, "none"),
             "H2 router above Qwen3-VL-8B on multiple-target sample F1": diff(f1, "multiple"),
             "H3 router above Qwen3-VL-8B on sample F1, all rows": diff(f1, "all"),
             "reported: single-target sample F1, router minus Qwen3-VL-8B": diff(f1, "single")}
        for k, v in h.items():
            if k.startswith("H"):
                v["holds"] = v["ci95"][0] > 0
        out["hypotheses"] = h
    else:
        systems = {"specguard": "specguard", "program": "program", "b0": "b0", "qwen3vl": "vlm"}
        cl = [r["id"] for r in rows]
        groups = {"all": lambda r: True, "negation": lambda r: r["negation"], "no_negation": lambda r: not r["negation"],
                  "distractors_2_3": lambda r: 2 <= r["distractors"] <= 3, "distractors_4_6": lambda r: 4 <= r["distractors"] <= 6,
                  "distractors_7plus": lambda r: r["distractors"] >= 7, "coco": lambda r: r["source"].startswith("coco"),
                  "openimages": lambda r: r["source"] == "openimages"}
        acc = {s: {t: [acc_at(pred(r, k), r["gt"], t) for r in rows] for t in (0.5, 0.75, 0.9)} for s, k in systems.items()}
        out["scores"] = {s: {g: {"n": sum(map(fn, rows)), **{f"acc@{t}": pct([acc[s][t][i] for i, r in enumerate(rows) if fn(r)])
                                                            for t in (0.5, 0.75, 0.9)}} for g, fn in groups.items()} for s in systems}
        routed = [bool((recs.get(r["id"]) or {}).get("routed")) for r in rows]
        out["fallback_rate"] = pct(routed)

        def diff(x, y):
            d = [acc[x][0.5][i] - acc[y][0.5][i] for i in range(len(rows))]
            return {"diff": round(100 * float(np.mean(d)), 2), "ci95": boot(d, cl)}
        h = {"H1 Spec-Guard above its program alone": diff("specguard", "program"),
             "H2 Qwen3-VL-8B above Spec-Guard": diff("qwen3vl", "specguard"),
             "reported: Spec-Guard minus B0": diff("specguard", "b0")}
        for k, v in h.items():
            if k.startswith("H"):
                v["holds"] = v["ci95"][0] > 0
        out["hypotheses"] = h
    p = REPO / f"results/{a.exp}/{tag}_results.json"
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("scores", "hypotheses")}, indent=1))
    print("written", p)


if __name__ == "__main__":
    main()
