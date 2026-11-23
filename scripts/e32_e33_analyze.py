#!/usr/bin/env python
"""E32 (decidable rejection over the VLM) and E33 (VLM prompt allowing an empty answer): analysis.
Registered before any E32 number was computed and before any E33 job (docs/experiments.md).

Answers per row, all read from archived run files:
  router   E28 router (results/e30/runs/e30_<split>_shard*.jsonl, answer_boxes)
  vlm      Qwen3-VL-8B with the S1 prompt (same E30 records, vlm_boxes)
  vlm_e    Qwen3-VL-8B with the S1E prompt (results/e33/runs/e33_<split>_shard*.jsonl), when present
  C        E32 rule, fixed with no parameter: the empty answer if the router's answer is empty, else vlm
  C_e      the same rule with vlm_e (secondary)
An unparsable VLM output gives no box (as in E30); E33 also reports the stricter VGE convention, where
an unparsable output scores 0 on every row ("vlm_e_strict").
Metrics, matching and intervals are those of scripts/e30_e31_analyze.py (imported, unchanged).
Usage: python scripts/e32_e33_analyze.py --split conf     (confirmation; testA and testB are post hoc)
"""
import argparse
import json
from pathlib import Path

import numpy as np
from e30_e31_analyze import boot, exact, load, pct, sample_f1, self_test

REPO = Path(__file__).resolve().parents[1]


def load_e33(split):
    recs = {}
    for f in sorted((REPO / "results/e33/runs").glob(f"e33_{split}_shard*of*.jsonl")):
        if "_smoke" in f.name:
            continue
        for l in open(f):
            x = json.loads(l)
            recs[x["id"]] = x
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["testA", "testB", "conf"])
    a = ap.parse_args()
    role = "confirmation" if a.split == "conf" else "post hoc (the rule was proposed after E30 testA and testB were seen)"
    man = "e32_grefcoco_conf.jsonl" if a.split == "conf" else f"e30_grefcoco_{a.split}.jsonl"
    rows = [json.loads(l) for l in open(REPO / "eval/sample_ids" / man)]
    rr = load("e32", "e32_conf") if a.split == "conf" else load("e30", f"e30_{a.split}")
    ee = load_e33(a.split)
    ctrl = {"metric_self_test": self_test(), "rows": len(rows),
            "e30_missing": sum(1 for r in rows if r["id"] not in rr), "e30_errors": sum(1 for r in rows if (rr.get(r["id"]) or {}).get("error")),
            "e33_present": bool(ee), "e33_missing": sum(1 for r in rows if r["id"] not in ee) if ee else None,
            "e33_errors": sum(1 for r in rows if (ee.get(r["id"]) or {}).get("error")) if ee else None}
    ctrl["passed"] = ctrl["e30_missing"] == 0 and ctrl["e30_errors"] <= 0.01 * len(rows) and \
        (not ee or (ctrl["e33_missing"] == 0 and ctrl["e33_errors"] <= 0.01 * len(rows)))
    print("control:", ctrl)

    def ans(r, s):
        x, e = rr.get(r["id"]) or {}, ee.get(r["id"]) or {}
        router = [] if x.get("error") else (x.get("answer_boxes") or [])
        vlm = [] if x.get("error") else (x.get("vlm_boxes") or [])
        if s == "router":
            return router
        if s == "vlm":
            return vlm
        if s == "C":
            return [] if not router else vlm
        ve = [] if e.get("error") else (e.get("vlm_boxes") or [])
        if s == "vlm_e":
            return ve
        if s == "C_e":
            return [] if not router else ve
    systems = ["router", "vlm", "C"] + (["vlm_e", "C_e"] if ee else [])
    groups = {"all": lambda r: True, "none": lambda r: r["n_targets"] == 0, "present": lambda r: r["n_targets"] > 0,
              "single": lambda r: r["n_targets"] == 1, "multiple": lambda r: r["n_targets"] > 1}
    f1 = {s: [sample_f1(ans(r, s), r["gt"]) for r in rows] for s in systems}
    ex = {s: [exact(ans(r, s), r["gt"]) for r in rows] for s in systems}
    if ee:   # VGE convention: an unparsable output scores 0 on every row
        bad = [not (ee.get(r["id"]) or {}).get("parsed", False) for r in rows]
        f1["vlm_e_strict"] = [0.0 if b else v for b, v in zip(bad, f1["vlm_e"])]
        ex["vlm_e_strict"] = [0.0 if b else v for b, v in zip(bad, ex["vlm_e"])]
        systems.append("vlm_e_strict")
    cl = [r["ref_id"] for r in rows]
    out = {"split": a.split, "role": role, "control": ctrl,
           "scores": {s: {g: {"n": sum(map(fn, rows)), "sample_f1": pct([f1[s][i] for i, r in enumerate(rows) if fn(r)]),
                              "exact_set": pct([ex[s][i] for i, r in enumerate(rows) if fn(r)])} for g, fn in groups.items()}
                      for s in systems},
           "router_empty_rate": {g: pct([float(not ans(r, "router")) for r in rows if fn(r)]) for g, fn in groups.items()}}

    def d(m, x, y, g):
        ids = [i for i, r in enumerate(rows) if groups[g](r)]
        v = [m[x][i] - m[y][i] for i in ids]
        res = {"diff": round(100 * float(np.mean(v)), 2), "ci95": boot(v, [cl[i] for i in ids])}
        res["holds"] = res["ci95"][0] > 0
        return res
    h = {"E32 H1 C above vlm, sample F1, all rows": d(f1, "C", "vlm", "all"),
         "E32 H2 C above router, sample F1, all rows": d(f1, "C", "router", "all"),
         "E32 reported: C minus vlm, sample F1, target-present rows": d(f1, "C", "vlm", "present"),
         "E32 reported: C minus vlm, no-target accuracy": d(ex, "C", "vlm", "none")}
    if ee:
        h.update({"E33 H1 router above vlm_e, no-target accuracy": d(ex, "router", "vlm_e", "none"),
                  "E33 H2 vlm_e above vlm, no-target accuracy": d(ex, "vlm_e", "vlm", "none"),
                  "E33 reported: vlm_e minus vlm, sample F1, target-present rows": d(f1, "vlm_e", "vlm", "present"),
                  "E33 reported: C_e minus vlm_e, sample F1, all rows": d(f1, "C_e", "vlm_e", "all")})
    out["hypotheses"] = h
    p = REPO / f"results/e32/e32_e33_{a.split}_results.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("role", "scores", "router_empty_rate", "hypotheses")}, indent=1))
    print("written", p)


if __name__ == "__main__":
    main()
