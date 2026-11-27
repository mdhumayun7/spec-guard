#!/usr/bin/env python
"""A3 (post hoc, descriptive): two reviewer questions answered from archived records only.

A3.1 Selectivity against reference selectors, same rows as Table IV of the paper (A2):
     - the detector baseline B0 scored on exactly the rows the guard accepts;
     - an agreement selector that accepts a row when the program box and the B0 box overlap at IoU >= 0.5
       (decidable, no model call), with its coverage, the program's accuracy on it and B0's accuracy on it;
     - a random selector at any coverage has an expected accuracy equal to the program's overall accuracy,
       which is reported as the reference line.
A3.2 Absent referents on gRefCOCO without crediting crashes: the router's no-target accuracy recomputed after
     removing rows on which the program raised (the harness scores those as an empty answer).

No model is loaded and nothing is re-executed. Writes results/analysis/a3_selectivity_absence.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "deploy"))
from a1_a2_analysis import jl, load_runs  # noqa: E402
from e30_e31_analyze import acc_at, boot, iou  # noqa: E402


def pct(v):
    return round(100 * float(np.mean(v)), 2) if len(v) else None


def paired(a, b, cl):
    d = [float(x) - float(y) for x, y in zip(a, b)]
    return {"diff": round(100 * float(np.mean(d)), 2), "ci95": boot(d, cl), "n": len(d)}


def select_refcoco():
    from refcoco import ROUTE, RefcocoReplay
    from pipeline import load_config
    rc = RefcocoReplay(load_config().get("store"))
    out = {}
    for split in ("refcoco_testB", "refcocop_testB"):
        d = rc.load(split)
        for cell in ("c5_ds", "c5_q7"):
            sg = next(e for e in d["systems"] if e["id"] == f"{cell}_specguard")
            prog, b0, acc, agree, cl = [], [], [], [], []
            for i in sorted(d["rows"]):
                a, gt = rc.answer(sg, i), d["rows"][i]["gt"]
                b0.append(bool(a["b0_box"]) and iou(a["b0_box"], gt) >= 0.5)
                prog.append((a["program_iou"] or 0) >= 0.5)
                acc.append(not (bool(a["whole_image"]) or a["test_outcome"] in ROUTE))
                pb = a.get("program_box")
                agree.append(bool(pb) and bool(a["b0_box"]) and iou(pb, a["b0_box"]) >= 0.5)
                cl.append(d["rows"][i].get("ref_id", i))
            out[f"{split}/{cell}"] = entry(prog, b0, acc, agree, cl)
    return out


def select_refadv():
    rows = jl(REPO / "eval/sample_ids/e31_refadv_s.jsonl")
    rr = load_runs(REPO, "e31", "e31")
    prog, b0, acc, agree, cl = [], [], [], [], []
    for r in rows:
        x, gt = rr[r["id"]], r["gt"]
        if x.get("error"):
            prog.append(False); b0.append(False); acc.append(False); agree.append(False)
            cl.append(r["id"]); continue
        sg = x.get("spec_guard") or {}
        w = bool((sg.get("Whole-image rule (G4, E21)") or {}).get("fires"))
        t = bool((sg.get("Property test (E22)") or {}).get("fires"))
        pb, bb = x.get("program_box"), x.get("b0_box")
        prog.append(acc_at([pb] if pb else [], gt, 0.5) == 1.0)
        b0.append(acc_at([bb] if bb else [], gt, 0.5) == 1.0)
        acc.append(not (w or t))
        agree.append(bool(pb) and bool(bb) and iou(pb, bb) >= 0.5)
        cl.append(r["id"])
    return {"refadv_s/c5_ds": entry(prog, b0, acc, agree, cl)}


def entry(prog, b0, acc, agree, cl):
    n = len(prog)
    ia = [j for j in range(n) if acc[j]]
    ig = [j for j in range(n) if agree[j]]
    return {
        "n": n,
        "program_all": pct(prog), "b0_all": pct(b0),
        "random_selector_expected_acc": pct(prog),
        "guard": {"coverage": pct(acc), "program_on_accepted": pct([prog[j] for j in ia]),
                  "b0_on_accepted": pct([b0[j] for j in ia]),
                  "program_minus_b0_on_accepted": paired([prog[j] for j in ia], [b0[j] for j in ia],
                                                         [cl[j] for j in ia])},
        "agreement_selector": {"coverage": pct(agree), "program_on_accepted": pct([prog[j] for j in ig]),
                               "b0_on_accepted": pct([b0[j] for j in ig])},
    }


def absence():
    out = {}
    for split in ("testA", "testB", "conf"):
        man = "e32_grefcoco_conf.jsonl" if split == "conf" else f"e30_grefcoco_{split}.jsonl"
        rows = jl(REPO / "eval/sample_ids" / man)
        rr = load_runs(REPO, "e32", "e32_conf") if split == "conf" else load_runs(REPO, "e30", f"e30_{split}")
        nt = [r for r in rows if r["n_targets"] == 0]
        ok_all, ok_clean, errs = [], [], 0
        for r in nt:
            x = rr[r["id"]]
            err = bool(x.get("error")) or bool((x.get("execution") or {}).get("error"))
            empty = err or not (x.get("answer_boxes") or [])
            ok_all.append(empty)
            if err:
                errs += 1
            else:
                ok_clean.append(empty)
        out[split] = {"no_target_rows": len(nt), "rows_with_error": errs,
                      "no_target_acc_as_scored": pct(ok_all),
                      "no_target_acc_errors_excluded": pct(ok_clean),
                      "correct_rejections_that_are_errors_pct": round(100 * errs / max(1, sum(ok_all)), 2)}
    return out


def main():
    res = {"note": "A3, post hoc and descriptive; archived records only",
           "A3.1": {**select_refcoco(), **select_refadv()}, "A3.2": absence()}
    p = REPO / "results/analysis/a3_selectivity_absence.json"
    p.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
