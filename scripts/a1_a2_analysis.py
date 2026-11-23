#!/usr/bin/env python
"""Post hoc analyses A1 and A2 (23 November 2026; descriptive, read-only; no hypothesis is tested here).

Every number comes from archived run records; nothing is rerun. All splits used here have already been
seen, so every threshold reported below is in-sample unless it is marked as calibrated on one split and
evaluated on another. These analyses decide whether E34 is worth registering; they are not results of
E34 and are never reported as such.

A1  gRefCOCO (E30 testA and testB, E32 confirmation sample; E33 S1E answers where they exist)
    A1.1 the router's empty answers: on target-present rows (false rejections) against no-target rows
         (true rejections), broken down by route, execution outcome and the G1/G2 checks
    A1.2 absence detection by signals that need no new model: router empty, VLM empty, and the
         disagreement between the router's and the VLM's boxes (1 - best IoU); AUROC for no-target rows
    A1.3 the rule "empty if disagreement >= t, else the VLM's answer": sample F1 across t, in-sample, and
         with t calibrated on one split so that at most 5% of target-present rows are emptied, evaluated
         on another split
A2  Spec-Guard components (E24 RefCOCO and RefCOCO+ testB, three cells; E31 Ref-Adv-s): program alone,
    whole-image rule only, property test only, both (Spec-Guard), each with its acceptance rate
    (coverage) and the accuracy of the accepted programs (risk-coverage points)
Usage: python scripts/a1_a2_analysis.py --records <folder holding results/e30..e33 and eval/sample_ids>
Writes results/analysis/a1_a2.json
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from e30_e31_analyze import acc_at, boot, iou, sample_f1  # noqa: E402


def jl(p):
    return [json.loads(l) for l in open(p)] if Path(p).exists() else []


def load_runs(root, exp, tag):
    out = {}
    for f in sorted((root / f"results/{exp}/runs").glob(f"{tag}_shard*of*.jsonl")):
        if "_smoke" not in f.name:
            for x in jl(f):
                out[x["id"]] = x
    return out


def auroc(pos, neg):
    """probability that a random positive scores above a random negative (ties count one half)"""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    order = allv.argsort(kind="mergesort")
    ranks = np.empty(len(allv))
    sv = allv[order]
    i = 0
    while i < len(sv):                       # average ranks over ties
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    rp = ranks[:len(pos)].sum()
    return round(float((rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))), 4)


def best_iou(a, b):
    return max((iou(x, y) for x in a for y in b), default=0.0)


def a1_split(root, split):
    man = "e32_grefcoco_conf.jsonl" if split == "conf" else f"e30_grefcoco_{split}.jsonl"
    rows = jl(root / "eval/sample_ids" / man)
    rr = load_runs(root, "e32", "e32_conf") if split == "conf" else load_runs(root, "e30", f"e30_{split}")
    ee = load_runs(root, "e33", f"e33_{split}")
    assert len(rr) == len(rows), (split, len(rr), len(rows))
    out = {"n": len(rows), "s1e_available": bool(ee)}
    R = [(rr[r["id"]].get("answer_boxes") or []) if not rr[r["id"]].get("error") else [] for r in rows]
    V = [(rr[r["id"]].get("vlm_boxes") or []) for r in rows]
    E = [(ee[r["id"]].get("vlm_boxes") or []) for r in rows] if ee else None
    pres = [r["n_targets"] > 0 for r in rows]

    # A1.1 router empties
    def feats(i):
        x = rr[rows[i]["id"]]
        sg = x.get("spec_guard") or {}
        ex = x.get("execution") or {}
        return {"route": x.get("route"), "exec_kind": ex.get("kind"), "exec_error": bool(ex.get("error")),
                "n_items_0": ex.get("n_items") == 0, "dropped": bool(ex.get("n_dropped")),
                "G1_fires": bool((sg.get("G1 output contract") or {}).get("fires")),
                "G2_fires": bool((sg.get("G2 query preservation in find()") or {}).get("fires"))}
    groups = {"false_rejection (target present, router empty)": [i for i in range(len(rows)) if pres[i] and not R[i]],
              "true_rejection (no target, router empty)": [i for i in range(len(rows)) if not pres[i] and not R[i]],
              "router answered, target present": [i for i in range(len(rows)) if pres[i] and R[i]]}
    a11 = {}
    for g, ids in groups.items():
        fs = [feats(i) for i in ids]
        a11[g] = {"n": len(ids)}
        for k in ("route", "exec_kind"):
            a11[g][k] = {str(v): round(100 * c / max(1, len(ids)), 2) for v, c in Counter(f[k] for f in fs).most_common()}
        for k in ("exec_error", "n_items_0", "dropped", "G1_fires", "G2_fires"):
            a11[g][k + "_pct"] = round(100 * sum(f[k] for f in fs) / max(1, len(ids)), 2)
    out["A1.1"] = a11

    # A1.2 absence detection (positive class: no target)
    vl = E if E is not None else V
    vname = "S1E" if E is not None else "S1"
    dis = [1 - best_iou(R[i], vl[i]) for i in range(len(rows))]
    sig = {"router empty": [float(not b) for b in R], f"{vname} empty": [float(not b) for b in vl],
           f"router empty and {vname} empty": [float(not R[i] and not vl[i]) for i in range(len(rows))],
           f"router empty or {vname} empty": [float(not R[i] or not vl[i]) for i in range(len(rows))],
           f"disagreement router vs {vname} (1 - best IoU)": dis}
    a12 = {}
    for k, s in sig.items():
        pos = [s[i] for i in range(len(rows)) if not pres[i]]
        neg = [s[i] for i in range(len(rows)) if pres[i]]
        a12[k] = {"auroc_no_target": auroc(pos, neg)}
        if set(s) <= {0.0, 1.0}:
            a12[k]["flags_no_target_pct"] = round(100 * float(np.mean(pos)), 2)
            a12[k]["flags_target_present_pct"] = round(100 * float(np.mean(neg)), 2)
    out["A1.2"] = {"vlm": vname, "signals": a12}

    # A1.3 rule: empty if disagreement >= t else the VLM answer
    def rule_f1(t):
        return [sample_f1([] if dis[i] >= t else vl[i], rows[i]["gt"]) for i in range(len(rows))]
    base = [sample_f1(vl[i], rows[i]["gt"]) for i in range(len(rows))]
    grid = [round(x, 2) for x in np.arange(0.05, 1.0001, 0.05)]
    curve = []
    for t in grid:
        f = rule_f1(t)
        emp_pres = 100 * float(np.mean([dis[i] >= t for i in range(len(rows)) if pres[i]]))
        emp_none = 100 * float(np.mean([dis[i] >= t for i in range(len(rows)) if not pres[i]]))
        curve.append({"t": t, "f1": round(100 * float(np.mean(f)), 2), "emptied_target_present_pct": round(emp_pres, 2),
                      "emptied_no_target_pct": round(emp_none, 2)})
    # A1.4 a refined decidable signal suggested by A1.1: an empty answer counts as "absent" only when the
    # program ran without error, returned a list and passed G1 ("clean empty"); also the router with a
    # fallback to the VLM when its program raised or broke the output contract. Both in-sample, post hoc.
    def clean_empty(i):
        x = rr[rows[i]["id"]]
        ex, sg = x.get("execution") or {}, x.get("spec_guard") or {}
        return (not R[i]) and not ex.get("error") and ex.get("kind") == "list" and not (sg.get("G1 output contract") or {}).get("fires")

    def broken(i):
        x = rr[rows[i]["id"]]
        ex, sg = x.get("execution") or {}, x.get("spec_guard") or {}
        return bool(ex.get("error")) or bool((sg.get("G1 output contract") or {}).get("fires"))
    ce = [clean_empty(i) for i in range(len(rows))]
    out["A1.4"] = {"clean_empty_flags_no_target_pct": round(100 * float(np.mean([ce[i] for i in range(len(rows)) if not pres[i]])), 2),
                   "clean_empty_flags_target_present_pct": round(100 * float(np.mean([ce[i] for i in range(len(rows)) if pres[i]])), 2),
                   "rule_empty_if_clean_empty_else_vlm_f1": round(100 * float(np.mean([sample_f1([] if ce[i] else vl[i], rows[i]["gt"]) for i in range(len(rows))])), 2),
                   "router_with_vlm_fallback_when_broken_f1": round(100 * float(np.mean([sample_f1(vl[i] if broken(i) else R[i], rows[i]["gt"]) for i in range(len(rows))])), 2),
                   "router_f1": round(100 * float(np.mean([sample_f1(R[i], rows[i]["gt"]) for i in range(len(rows))])), 2),
                   "vlm_f1": round(100 * float(np.mean([sample_f1(vl[i], rows[i]["gt"]) for i in range(len(rows))])), 2)}
    out["A1.3"] = {"vlm_alone_f1": round(100 * float(np.mean(base)), 2), "curve_in_sample": curve,
                   "best_in_sample": max(curve, key=lambda c: c["f1"]), "_dis": dis, "_pres": pres, "_rows": rows, "_vl": vl}
    return out


def calibrate(src, alpha=5.0):
    """smallest grid threshold whose emptied share of target-present rows is at most alpha (in percent)"""
    ok = [c for c in src["A1.3"]["curve_in_sample"] if c["emptied_target_present_pct"] <= alpha]
    return min((c["t"] for c in ok), default=None)


def evaluate(dst, t):
    d, pres, rows, vl = dst["A1.3"]["_dis"], dst["A1.3"]["_pres"], dst["A1.3"]["_rows"], dst["A1.3"]["_vl"]
    f = [sample_f1([] if d[i] >= t else vl[i], rows[i]["gt"]) for i in range(len(rows))]
    b = [sample_f1(vl[i], rows[i]["gt"]) for i in range(len(rows))]
    diff = [f[i] - b[i] for i in range(len(rows))]
    return {"t": t, "f1": round(100 * float(np.mean(f)), 2), "vlm_alone_f1": round(100 * float(np.mean(b)), 2),
            "diff": round(100 * float(np.mean(diff)), 2), "ci95": boot(diff, [r["ref_id"] for r in rows]),
            "emptied_target_present_pct": round(100 * float(np.mean([d[i] >= t for i in range(len(rows)) if pres[i]])), 2),
            "emptied_no_target_pct": round(100 * float(np.mean([d[i] >= t for i in range(len(rows)) if not pres[i]])), 2)}


def a2(root):
    from refcoco import ROUTE, RefcocoReplay
    from pipeline import load_config
    rc = RefcocoReplay(load_config().get("store"))
    out = {}
    for split in ("refcoco_testB", "refcocop_testB"):
        d = rc.load(split)
        for cell in ("c5_ds", "c1_ds", "c5_q7"):
            sg = next(e for e in d["systems"] if e["id"] == f"{cell}_specguard")
            ids = sorted(d["rows"])
            res = {k: [] for k in ("program", "whole_image_only", "test_only", "both", "b0")}
            acc_w, acc_t, acc_b = [], [], []
            for i in ids:
                a, gt = rc.answer(sg, i), d["rows"][i]["gt"]
                b0 = iou(a["b0_box"], gt) >= 0.5 if a["b0_box"] else False
                prog = (a["program_iou"] or 0) >= 0.5
                w = bool(a["whole_image"])
                t = a["test_outcome"] in ROUTE
                res["program"].append(prog)
                res["whole_image_only"].append(b0 if w else prog)
                res["test_only"].append(b0 if t else prog)
                res["both"].append(b0 if (w or t) else prog)
                res["b0"].append(b0)
                acc_w.append(not w); acc_t.append(not t); acc_b.append(not (w or t))
            n = len(ids)
            cl = [d["rows"][i].get("ref_id", i) for i in ids]
            entry = {"n": n, "accuracy": {k: round(100 * sum(v) / n, 2) for k, v in res.items()}}
            for name, acc in (("whole_image_only", acc_w), ("test_only", acc_t), ("both", acc_b)):
                kept = [res["program"][j] for j in range(n) if acc[j]]
                entry[f"{name}_coverage_pct"] = round(100 * sum(acc) / n, 2)
                entry[f"{name}_accepted_program_acc"] = round(100 * sum(kept) / max(1, len(kept)), 2)
            dd = [float(res["both"][j]) - float(res["program"][j]) for j in range(n)]
            entry["both_minus_program"] = {"diff": round(100 * float(np.mean(dd)), 2), "ci95": boot(dd, cl)}
            out[f"{split}/{cell}"] = entry
    rows = jl(root / "eval/sample_ids/e31_refadv_s.jsonl")
    rr = load_runs(root, "e31", "e31")
    res = {k: [] for k in ("program", "whole_image_only", "test_only", "both", "b0")}
    acc_w, acc_t, acc_b = [], [], []
    for r in rows:
        x, gt = rr[r["id"]], r["gt"]
        if x.get("error"):
            for k in res:
                res[k].append(False)
            acc_w.append(False); acc_t.append(False); acc_b.append(False)
            continue
        sg = x.get("spec_guard") or {}
        w = bool((sg.get("Whole-image rule (G4, E21)") or {}).get("fires"))
        t = bool((sg.get("Property test (E22)") or {}).get("fires"))
        prog = acc_at([x["program_box"]] if x.get("program_box") else [], gt, 0.5) == 1.0
        b0 = acc_at([x["b0_box"]] if x.get("b0_box") else [], gt, 0.5) == 1.0
        res["program"].append(prog); res["whole_image_only"].append(b0 if w else prog)
        res["test_only"].append(b0 if t else prog); res["both"].append(b0 if (w or t) else prog); res["b0"].append(b0)
        acc_w.append(not w); acc_t.append(not t); acc_b.append(not (w or t))
    n = len(rows)
    entry = {"n": n, "accuracy": {k: round(100 * sum(v) / n, 2) for k, v in res.items()},
             "check": "both must equal the registered Spec-Guard Acc@0.5 of E31 (32.31)"}
    for name, acc in (("whole_image_only", acc_w), ("test_only", acc_t), ("both", acc_b)):
        kept = [res["program"][j] for j in range(n) if acc[j]]
        entry[f"{name}_coverage_pct"] = round(100 * sum(acc) / n, 2)
        entry[f"{name}_accepted_program_acc"] = round(100 * sum(kept) / max(1, len(kept)), 2)
    out["refadv_s/c5_ds"] = entry
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", default=str(REPO))
    a = ap.parse_args()
    root = Path(a.records)
    sys.path.insert(0, str(REPO / "deploy"))
    res = {"A1": {s: a1_split(root, s) for s in ("testA", "testB", "conf")}}
    cal = {}
    for src, dst in (("testA", "conf"), ("conf", "testA")):          # both splits have S1E answers
        t = calibrate(res["A1"][src])
        cal[f"calibrated on {src}, evaluated on {dst}"] = evaluate(res["A1"][dst], t) if t is not None else None
    res["A1.3_cross_split"] = cal
    for s in res["A1"].values():
        for k in ("_dis", "_pres", "_rows", "_vl"):
            s["A1.3"].pop(k)
    res["A2"] = a2(root)
    p = REPO / "results/analysis/a1_a2.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
