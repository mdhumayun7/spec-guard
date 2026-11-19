#!/usr/bin/env python
"""E24 analysis (docs/experiments.md, E24 pre-registration, tag e24-registered).

Confirmation of Spec-Guard on RefCOCO and RefCOCO+ testB, never used before (D23, D38).
Spec-Guard = C5 program + whole-image rule + PropTest-style test, with fallback to corrected B0.
Program cells: c5_ds (C5, DeepSeek-Coder-V2-Lite), c1_ds (C1, DeepSeek), c5_q7 (C5, Qwen2.5-Coder-7B).
Checks per cell, same samples: none (program); rule; PropTest; both (= Spec-Guard for c5_ds).

Control C-E24 runs first; if any part fails, no hypothesis is evaluated.
  (a) The analysis core, applied to the E22 inputs (RefCOCO and RefCOCO+ val), reproduces every
      accuracy in results/e22/e22_results.json within 0.01 and every interval exactly.
  (b) Every archived testB record file matches its MANIFEST SHA-256 and has the split's count
      (RefCOCO 5095, RefCOCO+ 4889).
  (c) Records, test outcomes and B0 rows cover the same indices, and the query of every index is
      identical in the records and the B0 rows.
  (d) B0 accuracy recomputed here equals corrected_b0_acc_iou50 in the E14 testB summary.
Stop rule: a cell-split with no test for more than 5 percent of samples is not evaluated.
Primary hypotheses (c5_ds; intervals: 95 percent ref_id cluster bootstrap, 10,000 draws, seed 4):
  H1: both - PropTest > 0 on both splits (lower bound above zero).
  H2: both - program > 0 on both splits.
  H3: RefCOCO+ testB, both - B0 > 0.
  H4: RefCOCO testB, both - B0 < 0 (upper bound below zero).
Secondary hypotheses:
  H5: c5_ds both - c1_ds both > 0 on both splits (specification helps under the full guard).
  H6: c5_q7 both - c5_q7 PropTest > 0 on both splits (H1 with a second generator).
  H7 (E26): among c5_ds samples Spec-Guard accepts (program not routed to B0), program accuracy
      minus program accuracy on all samples > 0 on both splits.
  H8 (E26): RefCOCO+ testB, on the samples Spec-Guard accepts, program - B0 > 0 (paired).
Descriptive: every cell under every check; B0; accepted share; B0 and program on the accepted
samples; routed shares; whole-image pass share; risk-coverage of B0 ranked by detector score.
Output: results/e24/e24_results.json. Usage: python scripts/e24_analyze.py
"""
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

SPLITS = {"refcoco": ("refcoco", 5095), "refcoco+": ("refcocop", 4889)}
CELLS = ("c5_ds", "c1_ds", "c5_q7")
ROUTE = {"program_fail", "no_test", "test_error", "assert_fail"}
TOL = 0.01
DRAWS, SEED = 10000, 4


def groups_of(cl):
    g = {}
    for i, c in enumerate(cl):
        g.setdefault(c, []).append(i)
    return [g[k] for k in g]


def cluster_ci(diff, cl, draws=DRAWS, seed=SEED):
    """Identical to e22_analyze.cluster_ci (control C-E24 (a) checks this)."""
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


def cluster_stat_ci(stat, cl, draws=DRAWS, seed=SEED):
    """Cluster bootstrap of an arbitrary statistic of a list of sample indices."""
    gs = groups_of(cl); rng = random.Random(seed); vals = []
    for _ in range(draws):
        idx = []
        for _ in range(len(gs)):
            idx.extend(gs[rng.randrange(len(gs))])
        v = stat(idx)
        if v is not None:
            vals.append(v)
    vals.sort(); m = len(vals)
    return (round(stat(list(range(len(cl)))), 2), round(vals[int(0.025 * m)], 2), round(vals[int(0.975 * m)], 2))


def core(recs, tex, b0, check_query):
    assert set(recs) == set(tex) == set(b0), (len(recs), len(tex), len(b0))
    v = {k: [] for k in ("P", "T", "R", "BOTH", "B", "cl", "acc_ok", "score")}
    outc, whole_n, whole_pass, qbad = {}, 0, 0, 0
    for i in sorted(recs):
        r, t, b = recs[i], tex[i], b0[i]
        if check_query and r["query"].strip() != b["query"].strip():
            qbad += 1
        x = (r["iou"] or 0.0) >= 0.5
        y = b["top1_pred"] is not None and iou_xyxy(b["top1_pred"], r["gt_xyxy"]) >= 0.5
        rt, rr = t["outcome"] in ROUTE, bool(t["whole_image"])
        outc[t["outcome"]] = outc.get(t["outcome"], 0) + 1
        if t["whole_image"]:
            whole_n += 1; whole_pass += t["outcome"] == "pass"
        v["P"].append(x); v["B"].append(y); v["T"].append(y if rt else x); v["R"].append(y if rr else x)
        v["BOTH"].append(y if (rt or rr) else x); v["cl"].append(b["ref_id"])
        v["acc_ok"].append(not (rt or rr)); v["score"].append(b.get("top1_score") or 0.0)
    v.update(outc=outc, whole_n=whole_n, whole_pass=whole_pass, qbad=qbad, n=len(v["P"]))
    return v


def acc(x):
    return round(100 * sum(x) / len(x), 2)


def dci(a, c, cl):
    return cluster_ci([int(u) - int(w) for u, w in zip(a, c)], cl)


def load(path):
    return {r["index"]: r for r in map(json.loads, open(path))}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def control_a():
    ref = json.load(open(REPO / "results/e22/e22_results.json"))
    res = {}
    for ds, (short, _) in SPLITS.items():
        tag = "e21_c5_ds_%s_val" % short
        v = core(load(REPO / f"results/e21/records/{tag}_records.jsonl"),
                 load(REPO / f"results/e22/test_exec_{short}_val.jsonl"),
                 load(REPO / f"results/phase2a_e14/e14_modern_{short}_val.jsonl"), False)
        got = {"program": acc(v["P"]), "proptest": acc(v["T"]), "e21_rule": acc(v["R"]),
               "both": acc(v["BOTH"]), "b0": acc(v["B"])}
        cis = {"proptest_minus_program": list(dci(v["T"], v["P"], v["cl"])),
               "rule_minus_proptest": list(dci(v["R"], v["T"], v["cl"])),
               "both_minus_b0": list(dci(v["BOTH"], v["B"], v["cl"])),
               "proptest_minus_b0": list(dci(v["T"], v["B"], v["cl"]))}
        ok = (all(abs(got[k] - ref[ds]["acc"][k]) <= TOL for k in got)
              and all(cis[k] == ref[ds][k] for k in cis))
        res[ds] = {"acc": got, "ci": cis, "passed": ok}
    return res


def selective(v):
    P, ok = v["P"], v["acc_ok"]

    def stat(idx):
        acc_idx = [i for i in idx if ok[i]]
        if not acc_idx:
            return None
        return 100.0 * sum(P[i] for i in acc_idx) / len(acc_idx) - 100.0 * sum(P[i] for i in idx) / len(idx)
    n_ok = sum(ok)
    sel = [P[i] for i in range(v["n"]) if ok[i]]
    b0_sel = [v["B"][i] for i in range(v["n"]) if ok[i]]
    cl_sel = [v["cl"][i] for i in range(v["n"]) if ok[i]]
    return {"accepted_pct": round(100 * n_ok / v["n"], 2),
            "program_acc_accepted": acc(sel) if sel else None,
            "b0_acc_accepted": acc(b0_sel) if b0_sel else None,
            "accepted_minus_all": cluster_stat_ci(stat, v["cl"]),
            "program_minus_b0_accepted": dci(sel, b0_sel, cl_sel) if sel else None}


def b0_risk_coverage(v):
    order = sorted(range(v["n"]), key=lambda i: -v["score"][i])
    hits, curve, aurc = 0, [], 0.0
    for k, i in enumerate(order, 1):
        hits += v["B"][i]
        aurc += 1 - hits / k
        if k % max(1, v["n"] // 20) == 0 or k == v["n"]:
            curve.append([round(100 * k / v["n"], 1), round(100 * hits / k, 2)])
    return {"curve_coverage_acc": curve, "aurc": round(aurc / v["n"], 4)}


def main():
    out = {"control": {"a_e22_reproduced": control_a()}}
    man = json.load(open(REPO / "results/e24/records/MANIFEST.json"))
    ctl_ok = all(x["passed"] for x in out["control"]["a_e22_reproduced"].values())
    data, evaluable = {}, {}
    for ds, (short, n_exp) in SPLITS.items():
        b0 = load(REPO / f"results/phase2a_e14/e14_modern_{short}_testB.jsonl")
        b0s = json.load(open(REPO / f"results/phase2a_e14/e14_modern_{short}_testB_summary.json"))
        for cell in CELLS:
            tag = f"e24_{cell}_{short}_testB"
            rf = REPO / man[tag]["copy"]
            tf = REPO / f"results/e24/test_exec_{tag}.jsonl"
            v = core(load(rf), load(tf), b0, True)
            c = {"sha256_matches_manifest": sha(rf) == man[tag]["sha256"],
                 "n": [v["n"], n_exp], "query_mismatches": v["qbad"],
                 "b0_vs_e14": [acc(v["B"]), b0s["corrected_b0_acc_iou50"]],
                 "no_test_pct": round(100 * v["outc"].get("no_test", 0) / v["n"], 2)}
            c["passed"] = (c["sha256_matches_manifest"] and v["n"] == n_exp and v["qbad"] == 0
                           and abs(c["b0_vs_e14"][0] - c["b0_vs_e14"][1]) <= TOL)
            c["stop_rule_triggered"] = c["no_test_pct"] > 5
            ctl_ok = ctl_ok and c["passed"]
            out["control"][tag] = c
            data[(cell, ds)] = v
            evaluable[(cell, ds)] = not c["stop_rule_triggered"]
            print(tag, "control", c, flush=True)
    out["control_passed"] = ctl_ok
    if not ctl_ok:
        print("CONTROL C-E24 FAILED: no hypothesis evaluated")
        json.dump(out, open(REPO / "results/e24/e24_results.json", "w"), indent=1)
        return 1

    for ds in SPLITS:
        cl = data[("c5_ds", ds)]["cl"]
        res = {"n": data[("c5_ds", ds)]["n"], "b0": acc(data[("c5_ds", ds)]["B"]), "cells": {}}
        for cell in CELLS:
            v = data[(cell, ds)]
            assert v["cl"] == cl and v["B"] == data[("c5_ds", ds)]["B"]
            res["cells"][cell] = {
                "evaluable": evaluable[(cell, ds)], "test_outcomes": v["outc"],
                "acc": {"program": acc(v["P"]), "rule": acc(v["R"]), "proptest": acc(v["T"]), "both": acc(v["BOTH"])},
                "both_minus_proptest": dci(v["BOTH"], v["T"], cl),
                "both_minus_program": dci(v["BOTH"], v["P"], cl),
                "both_minus_b0": dci(v["BOTH"], v["B"], cl),
                "proptest_minus_program": dci(v["T"], v["P"], cl),
                "rule_minus_program": dci(v["R"], v["P"], cl),
                "whole_image_returns": v["whole_n"],
                "whole_image_pass_pct": round(100 * v["whole_pass"] / v["whole_n"], 2) if v["whole_n"] else None}
            res["cells"][cell]["routed_to_b0_pct"] = {
                "proptest": round(100 * sum(v["outc"].get(o, 0) for o in ROUTE) / v["n"], 2),
                "rule": round(100 * v["whole_n"] / v["n"], 2),
                "both": round(100 * (v["n"] - sum(v["acc_ok"])) / v["n"], 2)}
        res["c5_minus_c1_both"] = dci(data[("c5_ds", ds)]["BOTH"], data[("c1_ds", ds)]["BOTH"], cl)
        res["selective_c5_ds"] = selective(data[("c5_ds", ds)])
        res["b0_risk_coverage"] = b0_risk_coverage(data[("c5_ds", ds)])
        out[ds] = res
        print(ds, json.dumps(res)[:2000], flush=True)

    rc, rp = out["refcoco"]["cells"], out["refcoco+"]["cells"]
    ev = lambda cell: evaluable[(cell, "refcoco")] and evaluable[(cell, "refcoco+")]
    H = {}
    if ev("c5_ds"):
        H["H1_both_above_proptest"] = rc["c5_ds"]["both_minus_proptest"][1] > 0 and rp["c5_ds"]["both_minus_proptest"][1] > 0
        H["H2_both_above_program"] = rc["c5_ds"]["both_minus_program"][1] > 0 and rp["c5_ds"]["both_minus_program"][1] > 0
        H["H3_refcocop_both_above_b0"] = rp["c5_ds"]["both_minus_b0"][1] > 0
        H["H4_refcoco_both_below_b0"] = rc["c5_ds"]["both_minus_b0"][2] < 0
        H["H7_accepted_above_all"] = (out["refcoco"]["selective_c5_ds"]["accepted_minus_all"][1] > 0
                                      and out["refcoco+"]["selective_c5_ds"]["accepted_minus_all"][1] > 0)
        H["H8_refcocop_accepted_program_above_b0"] = out["refcoco+"]["selective_c5_ds"]["program_minus_b0_accepted"][1] > 0
    if ev("c5_ds") and ev("c1_ds"):
        H["H5_c5_above_c1_under_both"] = out["refcoco"]["c5_minus_c1_both"][1] > 0 and out["refcoco+"]["c5_minus_c1_both"][1] > 0
    if ev("c5_q7"):
        H["H6_q7_both_above_proptest"] = rc["c5_q7"]["both_minus_proptest"][1] > 0 and rp["c5_q7"]["both_minus_proptest"][1] > 0
    out["hypotheses"] = H
    json.dump(out, open(REPO / "results/e24/e24_results.json", "w"), indent=1)
    print(H)
    return 0


if __name__ == "__main__":
    sys.exit(main())
