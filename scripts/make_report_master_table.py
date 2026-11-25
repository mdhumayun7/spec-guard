#!/usr/bin/env python
"""Master comparison table for the dissertation report: the systems of this work against every baseline run on
the same rows, on every benchmark, with published 2026 figures in a separate column that is never ranked.

  python scripts/make_report_master_table.py
      -> results/tables/report_master_comparison.md and .tex

Every number is read from an archived result file; the published column is read from deploy/published_2026.json.
The best same-run value of each row is set in bold; the published column is excluded from that choice, because
its figures come from other runs on other models.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/tables"


def load(rel):
    return json.load(open(REPO / rel))


def main():
    e23, e24, e22 = load("results/e23/e23_results.json"), load("results/e24/e24_results.json"), load("results/e22/e22_results.json")
    cf = load("results/e20/fallback_counterfactual.json")
    q = {s: load(f"results/phase2a_qwen3vl/qwen3vl_{s}_summary.json") for s in ("refcoco", "refcocop", "refcocog")}
    e28, e17top = load("results/e28/e28_results.json"), load("results/e17/s2_b0_top1/test_score.json")["categories"]
    gA, gB = load("results/e32/e32_e33_testA_results.json")["scores"], load("results/e30/e30_testB_results.json")["scores"]
    gC = load("results/e32/e32_e33_conf_results.json")["scores"]
    e31 = load("results/e31/e31_results.json")["scores"]
    pub = load("deploy/published_2026.json")
    assert e24["control_passed"] and e28["control_passed"]

    def mx(rows, key):
        vals = [(r[key], r["system"]) for r in rows if r.get(key) is not None]
        return max(vals) if vals else None

    # columns: ours, program, b0, proptest, rule, s1, s1e, published
    R = []  # (group, benchmark, metric, values[7], published (value, system) or None, note)
    a, p = e23["refcoco"]["acc"], e23["refcoco+"]["acc"]
    R.append(("Single referent; this work = Spec-Guard (C5 DeepSeek, rule and property test)", None))
    R.append(("RefCOCO testA", "Acc@0.5", [a["both"], a["program"], a["b0"], a["proptest"], None, q["refcoco"]["overall_acc_iou50"], None],
              mx(pub["refcoco_testA"], "refcoco"), "a"))
    R.append(("RefCOCO+ testA", "Acc@0.5", [p["both"], p["program"], p["b0"], p["proptest"], None, q["refcocop"]["overall_acc_iou50"], None],
              mx(pub["refcoco_testA"], "refcoco_plus"), "a"))
    g = cf["c5_ds_refcocog"]
    R.append(("RefCOCOg test", "Acc@0.5", [g["acc_counterfactual"], g["acc_program"], g["acc_b0"], None, None, q["refcocog"]["overall_acc_iou50"], None],
              None, "b"))
    for sp, lab in (("refcoco", "RefCOCO testB"), ("refcoco+", "RefCOCO+ testB")):
        c = e24[sp]["cells"]["c5_ds"]["acc"]
        R.append((lab, "Acc@0.5", [c["both"], c["program"], e24[sp]["b0"], c["proptest"], None, None, None], None, "c"))
    for sp, lab in (("refcoco", "RefCOCO val"), ("refcoco+", "RefCOCO+ val")):
        c = e22[sp]["acc"]
        R.append((lab, "Acc@0.5", [c["both"], c["program"], c["b0"], c["proptest"], None, None, None], None, "d"))

    R.append(("Compositional (OpenRef test); this work = decidable router", None))
    t, pp = e28["f1_template"], e28["f1_paraphrase"]
    R.append(("ordinal (template)", "F1", [t["Router"]["ordinal"], t["C5-G Qwen"]["ordinal"], e17top["ordinal"]["f1"], None,
              t["S3 rule"]["ordinal"], t["S1 Qwen3-VL-8B"]["ordinal"], None], mx(pub["openref"], "ordinal"), "e"))
    R.append(("ordinal (P1--P4)", "F1", [pp["Router"], pp["C5-G Qwen"], None, None, pp["S3-N"], pp["S1 Qwen3-VL-8B"], None], None, "f"))
    R.append(("multi-target", "F1", [t["Router"]["multi"], t["C5-G Qwen"]["multi"], e17top["multi"]["f1"], None, None,
              t["S1 Qwen3-VL-8B"]["multi"], None], mx(pub["openref"], "multi"), "e"))
    R.append(("single-target", "F1", [t["Router"]["single"], t["C5-G Qwen"]["single"], e17top["single"]["f1"], None, None,
              t["S1 Qwen3-VL-8B"]["single"], None], mx(pub["openref"], "single"), "e"))
    R.append(("all template rows", "F1", [t["Router"]["all"], t["C5-G Qwen"]["all"], None, None, None,
              t["S1 Qwen3-VL-8B"]["all"], None], None, ""))

    R.append(("Generalised (gRefCOCO); this work = decidable router", None))
    vge = mx(pub["grefcoco_testA"], "sample_f1")
    R.append(("testA", "sample F1", [gA["router"]["all"]["sample_f1"], None, None, None, None, gA["vlm"]["all"]["sample_f1"],
              gA["vlm_e"]["all"]["sample_f1"]], vge, "g"))
    R.append(("testA", "no-target", [gA["router"]["none"]["sample_f1"], None, None, None, None, gA["vlm"]["none"]["sample_f1"],
              gA["vlm_e"]["none"]["sample_f1"]], None, ""))
    R.append(("testA", "exact, multi.", [gA["router"]["multiple"]["exact_set"], None, None, None, None,
              gA["vlm"]["multiple"]["exact_set"], gA["vlm_e"]["multiple"]["exact_set"]], None, ""))
    R.append(("testB", "sample F1", [gB["router"]["all"]["sample_f1"], None, None, None, None, gB["qwen3vl"]["all"]["sample_f1"], None], None, ""))
    R.append(("testB", "no-target", [gB["router"]["none"]["sample_f1"], None, None, None, None, gB["qwen3vl"]["none"]["sample_f1"], None], None, ""))
    R.append(("confirmation", "sample F1", [gC["router"]["all"]["sample_f1"], None, None, None, None, gC["vlm"]["all"]["sample_f1"],
              gC["vlm_e"]["all"]["sample_f1"]], None, "h"))
    R.append(("confirmation", "no-target", [gC["router"]["none"]["sample_f1"], None, None, None, None, gC["vlm"]["none"]["sample_f1"],
              gC["vlm_e"]["none"]["sample_f1"]], None, "h"))

    R.append(("Adversarial (Ref-Adv-s, 1,142 cases); this work = Spec-Guard", None))
    R.append(("all cases", "Acc@0.5", [e31["specguard"]["all"]["acc@0.5"], e31["program"]["all"]["acc@0.5"], e31["b0"]["all"]["acc@0.5"],
              None, None, e31["qwen3vl"]["all"]["acc@0.5"], None], mx(pub["refadv_s"], "acc50"), ""))

    notes = {
        "a": "rule found on this split (E20); the row is a replication (E23), not a confirmation",
        "b": "no Spec-Guard run on RefCOCOg; the value is the program with the whole-image rule, post hoc (E20)",
        "c": "split held back and used once; registered (E24)",
        "d": "unseen validation split, fresh programs (E21, E22)",
        "e": "B0 column: the detector's top box for the whole expression (E17 S2 top-1)",
        "f": "rule column: normaliser followed by the fixed rule (S3-N, E27)",
        "g": "published: VGE, trained (arXiv 2611.22625)",
        "h": "untouched confirmation sample of 4,000 gRefCOCO train expressions (E32, E33)",
    }
    cols = ["This work", "Program", "B0", "PropTest-style", "Fixed rule", "Qwen3-VL-8B S1", "Qwen3-VL-8B S1E"]

    def fmt(v):
        return "--" if v is None else f"{v:.2f}"

    md = ["# Master comparison: this work against every same-run baseline, all benchmarks",
          "", "Generated by scripts/make_report_master_table.py from archived results; do not edit by hand.",
          "Bold: best same-run value of the row. The published column is not same-run and is never ranked.", "",
          "| Benchmark | Metric | " + " | ".join(cols) + " | Published 2026 (not same-run) | Note |",
          "|---|---|" + "---|" * (len(cols) + 2)]
    tex = [r"% Generated by scripts/make_report_master_table.py from archived results; do not edit by hand.",
           r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{2.75cm}>{\raggedright\arraybackslash}p{1.5cm}rrrrrrrr@{}}",
           r"\toprule",
           r"\textbf{Benchmark} & \textbf{Metric} & \textbf{This} & \textbf{Program} & \textbf{B0} & \textbf{Prop-} & \textbf{Fixed} & \textbf{Qwen3-} & \textbf{Qwen3-} & \textbf{Pub-} \\",
           r" & & \textbf{work} & & & \textbf{Test} & \textbf{rule} & \textbf{VL S1} & \textbf{VL S1E} & \textbf{lished}$^{\ast}$ \\",
           r"\midrule"]
    first = True
    for r in R:
        if r[1] is None:
            md.append(f"| **{r[0]}** |" + " |" * (len(cols) + 3))
            if not first:
                tex.append(r"\addlinespace")
            tex.append(r"\multicolumn{10}{@{}l}{\emph{" + r[0].replace("&", r"\&") + r"}} \\")
            first = False
            continue
        bench, metric, vals, pubv, note = r
        present = [v for v in vals if v is not None]
        best = max(present)
        cells_md = [(f"**{fmt(v)}**" if v is not None and v == best else fmt(v)) for v in vals]
        cells_tex = [(r"\textbf{" + fmt(v) + "}" if v is not None and v == best else fmt(v)) for v in vals]
        pub_md = "--" if pubv is None else f"{pubv[0]:.1f} ({pubv[1]})"
        pub_tex = "--" if pubv is None else r"\emph{" + f"{pubv[0]:.1f}" + "}"
        mark = f"$^{{{note}}}$" if note else ""
        md.append(f"| {bench} | {metric} | " + " | ".join(cells_md) + f" | {pub_md} | {notes.get(note, '')} |")
        tex.append(f"{bench}{mark} & {metric} & " + " & ".join(cells_tex) + f" & {pub_tex} \\\\")
    tex += [r"\bottomrule", r"\end{tabular}"]
    md += ["", "Notes: " + "; ".join(f"({k}) {v}" for k, v in notes.items()) + "."]
    pubsys = []
    for key in ("refcoco_testA", "openref", "grefcoco_testA", "refadv_s"):
        for r in pub[key]:
            pubsys.append(f"{r['system']}: {r['source']}")
    md += ["", "Published rows read from deploy/published_2026.json:"] + [f"- {s}" for s in pubsys]
    (OUT / "report_master_comparison.md").write_text("\n".join(md) + "\n")
    (OUT / "report_master_comparison.tex").write_text("\n".join(tex) + "\n")
    print("written results/tables/report_master_comparison.{md,tex}")


if __name__ == "__main__":
    main()
