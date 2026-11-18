#!/usr/bin/env python
"""E22 analysis (docs/experiments.md, E22 pre-registration).

Per split, five conditions on the same samples: program; program + PropTest (a sample goes to the
corrected B0 box when the program failed or its test did not pass: program_fail, no_test,
test_error, assert_fail); program + E21 rule (whole image to B0); program + both; corrected B0.
H1: PropTest - program > 0 on both splits (interval excludes zero).
H2: more than 50 percent of whole-image returns pass their property test.
H3: E21 rule - PropTest > 0 on both splits (interval excludes zero).
Inputs: results/e21/records, results/e22/test_exec_<split>_val.jsonl, E14 val B0.
Output: results/e22/e22_results.json.
"""
import json, random, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

SPLITS = {"refcoco": ("e21_c5_ds_refcoco_val", "refcoco", "refcoco_val"),
          "refcoco+": ("e21_c5_ds_refcocop_val", "refcocop", "refcocop_val")}
ROUTE = {"program_fail", "no_test", "test_error", "assert_fail"}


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
for ds, (tag, short, name) in SPLITS.items():
    rf, tf = REPO / f"results/e21/records/{tag}_records.jsonl", REPO / f"results/e22/test_exec_{name}.jsonl"
    if not rf.exists() or not tf.exists():
        print("missing", rf if not rf.exists() else tf); continue
    recs = {r["index"]: r for r in map(json.loads, open(rf))}
    tex = {t["index"]: t for t in map(json.loads, open(tf))}
    b0 = {r["index"]: r for r in map(json.loads, open(REPO / f"results/phase2a_e14/e14_modern_{short}_val.jsonl"))}
    assert set(recs) == set(tex) == set(b0), (ds, len(recs), len(tex), len(b0))
    P, T, R, BOTH, B, cl, outc = [], [], [], [], [], [], {}
    whole_n = whole_pass = 0
    for i in sorted(recs):
        r, t, b = recs[i], tex[i], b0[i]
        x = (r["iou"] or 0.0) >= 0.5
        y = b["top1_pred"] is not None and iou_xyxy(b["top1_pred"], r["gt_xyxy"]) >= 0.5
        routed_t = t["outcome"] in ROUTE
        routed_r = bool(t["whole_image"])
        outc[t["outcome"]] = outc.get(t["outcome"], 0) + 1
        if t["whole_image"]:
            whole_n += 1; whole_pass += t["outcome"] == "pass"
        P.append(x); B.append(y); T.append(y if routed_t else x); R.append(y if routed_r else x)
        BOTH.append(y if (routed_t or routed_r) else x); cl.append(b["ref_id"])
    n = len(P); acc = lambda v: round(100 * sum(v) / n, 2)
    d = lambda a, c: cluster_ci([int(u) - int(v) for u, v in zip(a, c)], cl)
    out[ds] = {"n": n, "test_outcomes": outc,
               "acc": {"program": acc(P), "proptest": acc(T), "e21_rule": acc(R), "both": acc(BOTH), "b0": acc(B)},
               "proptest_minus_program": d(T, P), "rule_minus_proptest": d(R, T),
               "both_minus_b0": d(BOTH, B), "proptest_minus_b0": d(T, B),
               "whole_image_returns": whole_n,
               "whole_image_pass_pct": round(100 * whole_pass / whole_n, 2) if whole_n else None}
    print(ds, out[ds], flush=True)
if "refcoco" in out and "refcoco+" in out:
    out["H1_proptest_raises_both"] = all(out[s]["proptest_minus_program"][1] > 0 for s in ("refcoco", "refcoco+"))
    out["H2_whole_image_mostly_pass"] = all((out[s]["whole_image_pass_pct"] or 0) > 50 for s in ("refcoco", "refcoco+"))
    out["H3_rule_beats_proptest_both"] = all(out[s]["rule_minus_proptest"][1] > 0 for s in ("refcoco", "refcoco+"))
json.dump(out, open(REPO / "results/e22/e22_results.json", "w"), indent=1)
print({k: v for k, v in out.items() if k.startswith("H")})
