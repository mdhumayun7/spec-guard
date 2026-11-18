#!/usr/bin/env python
"""G4 as specified (docs/specguard_spec.md, 2026-11-02; operationalised 2026-11-18) on the E21 val
records: a result that is absent, an error, not a patch, or the whole image (within 1 px) is
replaced by the corrected B0 box. Pre-specified, descriptive. Uses src/specguard/guard/checks.py.
Statistics as in scripts/e21_analyze.py. Output: results/e21/g4full.json.
"""
import json, random, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402
from specguard.guard.checks import g4_fires  # noqa: E402

SPLITS = {"refcoco": ("e21_c5_ds_refcoco_val", "refcoco"), "refcoco+": ("e21_c5_ds_refcocop_val", "refcocop")}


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
for ds, (tag, short) in SPLITS.items():
    rf = REPO / f"results/e21/records/{tag}_records.jsonl"
    if not rf.exists():
        print("missing", rf); continue
    recs = [json.loads(l) for l in open(rf)]
    b0 = {r["index"]: r for r in map(json.loads, open(REPO / f"results/phase2a_e14/e14_modern_{short}_val.jsonl"))}
    hp, hg, hb, cl, reasons = [], [], [], [], {}
    for r in recs:
        b = b0[r["index"]]
        fires, why = g4_fires(r["kind"], r["pred_xyxy"], b["W"], b["H"])
        if fires:
            reasons[why] = reasons.get(why, 0) + 1
        x = (r["iou"] or 0.0) >= 0.5
        y = b["top1_pred"] is not None and iou_xyxy(b["top1_pred"], r["gt_xyxy"]) >= 0.5
        hp.append(x); hb.append(y); hg.append(y if fires else x); cl.append(b["ref_id"])
    n = len(recs)
    out[ds] = {"n": n, "g4_fires_pct": round(100 * sum(reasons.values()) / n, 2), "reasons": reasons,
               "acc_program": round(100 * sum(hp) / n, 2), "acc_g4": round(100 * sum(hg) / n, 2),
               "acc_b0": round(100 * sum(hb) / n, 2),
               "g4_minus_program": cluster_ci([int(a) - int(b) for a, b in zip(hg, hp)], cl),
               "g4_minus_b0": cluster_ci([int(a) - int(b) for a, b in zip(hg, hb)], cl)}
    print(ds, out[ds], flush=True)
json.dump(out, open(REPO / "results/e21/g4full.json", "w"), indent=1)
