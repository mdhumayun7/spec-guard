#!/usr/bin/env python
"""E20, post hoc: how much of the program-to-B0 gap is the whole-image fallback?

For every modern post-D34 cell in results/e18_e7/records, a prediction equal to the whole image
(within 1 px) is replaced by the corrected B0 prediction of the same sample (E14), and accuracy
at IoU 0.5 is recomputed. Differences use a ref_id cluster bootstrap, 10,000 draws, seed 4.
Post hoc: decided after the E20 automatic codes were seen. Output: results/e20/fallback_counterfactual.json.
"""
import glob, json, os, random, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

STACK = sys.argv[1] if len(sys.argv) > 1 else "modern"   # modern (default) or legacy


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
for f in sorted(glob.glob(str(REPO / f"results/e18_e7/records/e7_{STACK}_d34_*_records.jsonl"))):
    cell = os.path.basename(f)[len(f"e7_{STACK}_d34_"):-len("_records.jsonl")]
    ds = cell.split("_")[-1]
    b0f = REPO / f"results/phase2a_e14/e14_{STACK}_{ds}_test.jsonl"
    if not b0f.exists():
        continue
    recs, b0 = jl(f), {r["index"]: r for r in jl(b0f)}
    if len(recs) != len(b0):
        print("skip (length)", cell); continue
    hit_p, hit_c, hit_b, cl, nwhole = [], [], [], [], 0
    for r in recs:
        b = b0[r["index"]]
        W, H = b["W"], b["H"]
        p = r["pred_xyxy"]
        whole = p is not None and all(abs(u - v) <= 1 for u, v in zip(p, [0, 0, W, H]))
        nwhole += whole
        hp = (r["iou"] or 0.0) >= 0.5
        hb = b["top1_pred"] is not None and iou_xyxy(b["top1_pred"], r["gt_xyxy"]) >= 0.5  # no box = miss, as in E14
        hit_p.append(hp); hit_b.append(hb); hit_c.append(hb if whole else hp); cl.append(b["ref_id"])
    n = len(recs)
    d_cf_p = [int(c) - int(p) for c, p in zip(hit_c, hit_p)]
    d_cf_b = [int(c) - int(b) for c, b in zip(hit_c, hit_b)]
    out[cell] = {"n": n, "whole_image_returns": nwhole, "whole_image_pct": round(100 * nwhole / n, 2),
                 "acc_program": round(100 * sum(hit_p) / n, 2),
                 "acc_counterfactual": round(100 * sum(hit_c) / n, 2),
                 "acc_b0": round(100 * sum(hit_b) / n, 2),
                 "cf_minus_program": cluster_ci(d_cf_p, cl),
                 "cf_minus_b0": cluster_ci(d_cf_b, cl)}
    print(cell, out[cell], flush=True)
json.dump(out, open(REPO / f"results/e20/fallback_counterfactual{'' if STACK == 'modern' else '_' + STACK}.json", "w"), indent=1)
