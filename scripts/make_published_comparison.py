#!/usr/bin/env python
"""Published 2026 figures against this work, in three blocks (descriptive; never ranked as same-run).

  1. Harness check: our same-run Qwen3-VL-8B against the figure another paper reports for the same model on
     the same benchmark split. Agreement supports that our evaluation harness measures what theirs measures.
  2. Rows where this work is above the best published figure in deploy/published_2026.json.
  3. Rows where this work is below it.
Published figures come from other runs (other prompts, sometimes other samples); the gap is indicative only.

  python scripts/make_published_comparison.py
      -> results/tables/published_comparison.md and results/analysis/published_comparison.json
Every number is read from an archived result file or from deploy/published_2026.json; none is typed here.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def load(rel):
    return json.load(open(REPO / rel))


def main():
    pub = load("deploy/published_2026.json")
    e23, e28 = load("results/e23/e23_results.json"), load("results/e28/e28_results.json")
    q = {s: load(f"results/phase2a_qwen3vl/qwen3vl_{s}_summary.json") for s in ("refcoco", "refcocop")}
    gA = load("results/e32/e32_e33_testA_results.json")["scores"]
    e31 = load("results/e31/e31_results.json")["scores"]
    a3 = load("results/analysis/a3_selectivity_absence.json")
    t = e28["f1_template"]
    assert e28["control_passed"]

    def find(group, name):
        return next(r for r in pub[group] if r["system"] == name)

    harness = []
    for lab, ours, group, name, key in (
            ("RefCOCO testA, Acc@0.5", q["refcoco"]["overall_acc_iou50"], "refcoco_testA", "Qwen3-VL-8B-Instruct", "refcoco"),
            ("RefCOCO+ testA, Acc@0.5", q["refcocop"]["overall_acc_iou50"], "refcoco_testA", "Qwen3-VL-8B-Instruct", "refcoco_plus"),
            ("OpenRef ordinal", t["S1 Qwen3-VL-8B"]["ordinal"], "openref", "Qwen3-VL-8B", "ordinal"),
            ("OpenRef multi-target", t["S1 Qwen3-VL-8B"]["multi"], "openref", "Qwen3-VL-8B", "multi"),
            ("OpenRef single-target", t["S1 Qwen3-VL-8B"]["single"], "openref", "Qwen3-VL-8B", "single")):
        p = find(group, name)
        harness.append({"benchmark": lab, "ours_same_model": ours, "published": p[key],
                        "diff": round(ours - p[key], 2), "source": p["source"]})

    def best(group, key, pred=lambda r: True):
        rows = [r for r in pub[group] if r.get(key) is not None and pred(r)]
        return max(rows, key=lambda r: r[key])

    chk = lambda r: "checker" in r["system"]
    rows = []
    for lab, ours, sys_, group, key, pred, note in (
            ("OpenRef ordinal (template rows)", t["Router"]["ordinal"], "decidable router", "openref", "ordinal",
             lambda r: True, "router registered in E28; published best is a 32B model without a checker"),
            ("OpenRef ordinal, best with a checker", t["Router"]["ordinal"], "decidable router", "openref", "ordinal",
             chk, "published checker: MCC (OpenRef Table 4)"),
            ("OpenRef multi-target, best without a checker", t["Router"]["multi"], "decidable router", "openref", "multi",
             lambda r: not chk(r), ""),
            ("OpenRef multi-target, best with a checker", t["Router"]["multi"], "decidable router", "openref", "multi",
             chk, ""),
            ("OpenRef single-target", t["Router"]["single"], "decidable router", "openref", "single", lambda r: True, ""),
            ("RefCOCO testA, Acc@0.5", e23["refcoco"]["acc"]["both"], "Spec-Guard (C5 DeepSeek)", "refcoco_testA",
             "refcoco", lambda r: "VIRO" in r["system"], "VIRO: program-based, 72B writer, target-present accuracy"),
            ("RefCOCO testA, Acc@0.5, end-to-end VLM", e23["refcoco"]["acc"]["both"], "Spec-Guard (C5 DeepSeek)",
             "refcoco_testA", "refcoco", lambda r: "VIRO" not in r["system"], ""),
            ("gRefCOCO testA, sample F1", gA["router"]["all"]["sample_f1"], "decidable router", "grefcoco_testA",
             "sample_f1", lambda r: True, "published best is trained; ours is zero-shot"),
            ("gRefCOCO testA, sample F1, zero-shot only", gA["router"]["all"]["sample_f1"], "decidable router",
             "grefcoco_testA", "sample_f1", lambda r: "zero-shot" in r["system"], ""),
            ("Ref-Adv-s, Acc@0.5", e31["specguard"]["all"]["acc@0.5"], "Spec-Guard (C5 DeepSeek)", "refadv_s", "acc50",
             lambda r: True, "")):
        p = best(group, key, pred)
        rows.append({"benchmark": lab, "this_work": ours, "system": sys_, "published_best": p[key],
                     "published_system": p["system"], "diff": round(ours - p[key], 2), "source": p["source"], "note": note})

    res = {"note": "descriptive; published figures are other runs and are never ranked as same-run",
           "harness_check": harness, "rows": rows,
           "no_target_caveat": {s: a3["A3.2"][s] for s in ("testA", "testB", "conf")}}
    (REPO / "results/analysis/published_comparison.json").write_text(json.dumps(res, indent=1))

    md = ["# Published 2026 figures against this work", "",
          "Generated by scripts/make_published_comparison.py; do not edit by hand. Published figures are other runs",
          "(other prompts, sometimes other samples) and are indicative only; they are never ranked as same-run.", "",
          "## 1. Harness check: same model, our run against the published run", "",
          "| Benchmark | Qwen3-VL-8B, our run | Published | Ours - published | Source |", "|---|---|---|---|---|"]
    md += [f"| {h['benchmark']} | {h['ours_same_model']:.2f} | {h['published']:.1f} | {h['diff']:+.2f} | {h['source']} |"
           for h in harness]
    for title, cond in (("2. Rows where this work is above the best published figure", lambda d: d > 0),
                        ("3. Rows where this work is below the best published figure", lambda d: d <= 0)):
        md += ["", f"## {title}", "",
               "| Benchmark | This work | System | Published best | Published system | Difference | Note |",
               "|---|---|---|---|---|---|---|"]
        md += [f"| {r['benchmark']} | {r['this_work']:.2f} | {r['system']} | {r['published_best']:.1f} | "
               f"{r['published_system']} | {r['diff']:+.2f} | {r['note']} |" for r in rows if cond(r["diff"])]
    n_pub_nacc = sum(1 for g in ("grefcoco_val", "grefcoco_testA", "grefcoco_testB")
                     for r in pub.get(g, []) if r.get("n_acc") is not None)
    md += ["", f"Published no-target figures are now recorded in deploy/published_2026.json ({n_pub_nacc} rows over "
           "gRefCOCO val, testA and testB, GREC Pr and N-acc, source per row). They are other runs: they are reported",
           "in their own column and are never ranked against a same-run value, so the router's no-target accuracy",
           "is still compared same-run only (Qwen3-VL-8B). Recomputed without crediting crashes (A3.2): " +
           "; ".join(f"{s} {v['no_target_acc_errors_excluded']:.2f} (as scored {v['no_target_acc_as_scored']:.2f})"
                     for s, v in res["no_target_caveat"].items()) + "."]
    (REPO / "results/tables/published_comparison.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
