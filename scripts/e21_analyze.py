#!/usr/bin/env python
"""E21 analysis (docs/experiments.md, E21 pre-registration). Run after the val executions.

Rule, as registered: a program prediction equal to the whole image (every coordinate within
1 px) is replaced by the corrected B0 prediction of the same sample (E14 val records). Accuracy at
IoU 0.5; differences by ref_id cluster bootstrap, 10,000 draws, seed 4 (same procedure as
scripts/e20_fallback_counterfactual.py). Records are archived to results/e21/records/.
"""
import glob, json, os, random, shutil, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

SPLITS = {"refcoco": ("e21_c5_ds_refcoco_val", "refcoco", 10834),
          "refcoco+": ("e21_c5_ds_refcocop_val", "refcocop", 10758)}


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def cluster_ci(diff, cl, draws=10000, seed=4):
    groups = {}
    for d, c in zip(diff, cl):
        groups.setdefault(c, []).append(d)
    keys = list(groups); rng = random.Random(seed); n = len(diff); ms = []
    for _ in range(draws):
        s = t = 0
        for _ in range(len(keys)):
            g = groups[keys[rng.randrange(len(keys))]]; s += sum(g); t += len(g)
        ms.append(100.0 * s / t)
    ms.sort()
    return round(100.0 * sum(diff) / n, 2), round(ms[int(0.025 * draws)], 2), round(ms[int(0.975 * draws)], 2)


out = {}
(REPO / "results/e21/records").mkdir(parents=True, exist_ok=True)
for ds, (tag, short, want) in SPLITS.items():
    runs = sorted(glob.glob(str(REPO / f"outputs/runs/*__m2_e7_modern_{tag}/records.jsonl")))
    if not runs:
        print("missing run for", tag); continue
    recs = jl(runs[-1])
    b0 = {r["index"]: r for r in jl(REPO / f"results/phase2a_e14/e14_modern_{short}_val.jsonl")}
    assert len(recs) == want == len(b0), (tag, len(recs), want, len(b0))
    for r in recs:
        assert r["query"] == b0[r["index"]]["query"], ("query mismatch", r["index"])
    shutil.copy(runs[-1], REPO / f"results/e21/records/{tag}_records.jsonl")
    hp, hc, hb, cl, nwhole = [], [], [], [], 0
    for r in recs:
        b = b0[r["index"]]; W, H = b["W"], b["H"]; p = r["pred_xyxy"]
        whole = p is not None and all(abs(u - v) <= 1 for u, v in zip(p, [0, 0, W, H]))
        nwhole += whole
        x = (r["iou"] or 0.0) >= 0.5
        y = b["top1_pred"] is not None and iou_xyxy(b["top1_pred"], r["gt_xyxy"]) >= 0.5
        hp.append(x); hb.append(y); hc.append(y if whole else x); cl.append(b["ref_id"])
    n = len(recs)
    rp = cluster_ci([int(c) - int(p) for c, p in zip(hc, hp)], cl)
    rb = cluster_ci([int(c) - int(b) for c, b in zip(hc, hb)], cl)
    out[ds] = {"run": runs[-1], "n": n, "whole_image_returns": nwhole,
               "whole_image_pct": round(100 * nwhole / n, 2),
               "acc_program": round(100 * sum(hp) / n, 2), "acc_routed": round(100 * sum(hc) / n, 2),
               "acc_b0": round(100 * sum(hb) / n, 2),
               "routed_minus_program": rp, "routed_minus_b0": rb}
    print(ds, out[ds], flush=True)

if "refcoco" in out and "refcoco+" in out:
    out["H1_rule_raises_both"] = all(out[d]["routed_minus_program"][1] > 0 for d in ("refcoco", "refcoco+"))
    out["H2_refcocop_routed_above_b0"] = out["refcoco+"]["routed_minus_b0"][1] > 0
    out["H3_refcoco_routed_below_b0"] = out["refcoco"]["routed_minus_b0"][2] < 0
json.dump(out, open(REPO / "results/e21/e21_results.json", "w"), indent=1)
print({k: v for k, v in out.items() if k.startswith("H")})
