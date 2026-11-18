#!/usr/bin/env python
"""E23 analysis (docs/experiments.md, E23 pre-registration, tag e23-registered).

Same five conditions as E22 on the E18 testA samples: program; program + PropTest (to corrected B0
on program_fail, no_test, test_error, assert_fail); program + whole-image rule; program + both;
corrected B0. Control C-E23 runs first; if it fails, no hypothesis is evaluated.
  C-E23: program accuracy equals acc_post (results/e18_e7), B0 equals corrected_b0_acc_iou50
         (results/phase2a_e14 testA summaries), rule accuracy equals acc_counterfactual for c5_ds
         (results/e20/fallback_counterfactual.json), within 0.01; record copies match MANIFEST SHA-256.
  Stop rule: no test extracted for more than 5 percent of a split's samples.
  H1: PropTest - program > 0 on both splits (interval excludes zero).
  H2: RefCOCO testA, rule - PropTest < 0 (interval excludes zero).
  H3: RefCOCO+ testA, both - B0 > 0 (interval excludes zero).
  H4: RefCOCO testA, both - B0 < 0 (interval excludes zero).
Descriptive: PropTest - B0, whole-image pass share, routing shares; E9 Qwen3-VL-8B accuracy on the
same samples for the Section 18 table (no registered test).
Output: results/e23/e23_results.json. Usage: python scripts/e23_analyze.py
"""
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

SPLITS = {"refcoco": "refcoco", "refcoco+": "refcocop"}
ROUTE = {"program_fail", "no_test", "test_error", "assert_fail"}
TOL = 0.01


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


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    man = json.load(open(REPO / "results/e23/records/MANIFEST.json"))
    fc = json.load(open(REPO / "results/e20/fallback_counterfactual.json"))
    out, control = {}, {}
    for ds, short in SPLITS.items():
        rf = REPO / man[short]["copy"]
        tf = REPO / f"results/e22/test_exec_{short}_testA.jsonl"
        if not tf.exists():
            print("missing", tf); continue
        recs = {r["index"]: r for r in map(json.loads, open(rf))}
        tex = {t["index"]: t for t in map(json.loads, open(tf))}
        b0 = {r["index"]: r for r in map(json.loads, open(REPO / f"results/phase2a_e14/e14_modern_{short}_test.jsonl"))}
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
        cmp_ = json.load(open(REPO / f"results/e18_e7/c5_ds_{short}_compare.json"))
        b0s = json.load(open(REPO / f"results/phase2a_e14/e14_modern_{short}_test_summary.json"))
        ctl = {"sha256_matches_manifest": sha(rf) == man[short]["sha256"],
               "program_vs_e18": [acc(P), round(cmp_["acc_post"], 2)],
               "b0_vs_e14": [acc(B), b0s["corrected_b0_acc_iou50"]],
               "rule_vs_e20": [acc(R), fc[f"c5_ds_{short}"]["acc_counterfactual"]]}
        ctl["passed"] = (ctl["sha256_matches_manifest"] and n == man[short]["lines"]
                         and all(abs(a - b) <= TOL for a, b in (ctl["program_vs_e18"], ctl["b0_vs_e14"], ctl["rule_vs_e20"])))
        no_test_pct = round(100 * outc.get("no_test", 0) / n, 2)
        ctl["no_test_pct"] = no_test_pct
        ctl["stop_rule_triggered"] = no_test_pct > 5
        control[ds] = ctl
        q = json.load(open(REPO / f"results/phase2a_qwen3vl/qwen3vl_{short}_summary.json"))
        assert q["n"] == n, (ds, q["n"], n)
        out[ds] = {"n": n, "test_outcomes": outc,
                   "acc": {"program": acc(P), "proptest": acc(T), "rule": acc(R), "both": acc(BOTH), "b0": acc(B),
                           "qwen3vl_8b_e9": q["overall_acc_iou50"]},
                   "proptest_minus_program": d(T, P), "rule_minus_proptest": d(R, T),
                   "both_minus_b0": d(BOTH, B), "proptest_minus_b0": d(T, B),
                   "routed_to_b0_pct": {"proptest": round(100 * sum(o in ROUTE for o in [tex[i]["outcome"] for i in sorted(recs)]) / n, 2),
                                        "rule": round(100 * whole_n / n, 2)},
                   "whole_image_returns": whole_n,
                   "whole_image_pass_pct": round(100 * whole_pass / whole_n, 2) if whole_n else None}
        print(ds, "control", ctl, flush=True)
        print(ds, out[ds], flush=True)
    out["control"] = control
    ok = len(control) == 2 and all(c["passed"] and not c["stop_rule_triggered"] for c in control.values())
    out["control_passed"] = ok
    if ok:
        rc, rp = out["refcoco"], out["refcoco+"]
        out["H1_proptest_raises_both"] = rc["proptest_minus_program"][1] > 0 and rp["proptest_minus_program"][1] > 0
        out["H2_refcoco_rule_below_proptest"] = rc["rule_minus_proptest"][2] < 0
        out["H3_refcocop_both_above_b0"] = rp["both_minus_b0"][1] > 0
        out["H4_refcoco_both_below_b0"] = rc["both_minus_b0"][2] < 0
    else:
        print("CONTROL C-E23 FAILED or stop rule triggered: hypotheses not evaluated")
    json.dump(out, open(REPO / "results/e23/e23_results.json", "w"), indent=1)
    print({k: v for k, v in out.items() if k.startswith("H") or k == "control_passed"})


if __name__ == "__main__":
    main()
