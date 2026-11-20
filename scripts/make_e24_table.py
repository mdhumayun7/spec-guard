#!/usr/bin/env python
"""E24 tables, generated only from archived JSON (results/e24/e24_results.json).

Table 1: accuracy at IoU 0.5 on RefCOCO testB and RefCOCO+ testB for corrected B0 and, for each usable
program cell (C5 DeepSeek-Coder-V2-Lite, C5 Qwen2.5-Coder-7B), the program alone, the whole-image rule,
the PropTest-style check and Spec-Guard (rule and check), with Spec-Guard minus PropTest and minus B0.
Table 2: the registered hypotheses H1 to H8 with their statistic and verdict.
The C1 DeepSeek cell is not tabulated: it produced no correct program (accuracy 0.00), so every sample
went to B0 and H5 is degenerate (research log 2026-11-21, D19).
Cross-checks before writing: control C-E24 passed; B0 equals the E14 testB summaries; the verdicts
recomputed here from the intervals equal the stored ones.
Outputs: results/tables/phase2b_e24.{md,tex}. Usage: python scripts/make_e24_table.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
TOL = 0.01


def ci(t):
    return f"{t[0]:+.2f} ({t[1]:+.2f}, {t[2]:+.2f})"


def main():
    d = json.load(open(R / "e24/e24_results.json"))
    assert d["control_passed"] is True, "control C-E24 did not pass"
    checks = 1
    rc, rp = d["refcoco"], d["refcoco+"]
    for key, short in (("refcoco", "refcoco"), ("refcoco+", "refcocop")):
        s = json.load(open(R / f"phase2a_e14/e14_modern_{short}_testB_summary.json"))
        assert abs(d[key]["b0"] - s["corrected_b0_acc_iou50"]) <= TOL; checks += 1
    H = d["hypotheses"]
    c5 = lambda r: r["cells"]["c5_ds"]
    q7 = lambda r: r["cells"]["c5_q7"]
    recomputed = {
        "H1_both_above_proptest": c5(rc)["both_minus_proptest"][1] > 0 and c5(rp)["both_minus_proptest"][1] > 0,
        "H2_both_above_program": c5(rc)["both_minus_program"][1] > 0 and c5(rp)["both_minus_program"][1] > 0,
        "H3_refcocop_both_above_b0": c5(rp)["both_minus_b0"][1] > 0,
        "H4_refcoco_both_below_b0": c5(rc)["both_minus_b0"][2] < 0,
        "H5_c5_above_c1_under_both": rc["c5_minus_c1_both"][1] > 0 and rp["c5_minus_c1_both"][1] > 0,
        "H6_q7_both_above_proptest": q7(rc)["both_minus_proptest"][1] > 0 and q7(rp)["both_minus_proptest"][1] > 0,
        "H7_accepted_above_all": rc["selective_c5_ds"]["accepted_minus_all"][1] > 0 and rp["selective_c5_ds"]["accepted_minus_all"][1] > 0,
        "H8_refcocop_accepted_program_above_b0": rp["selective_c5_ds"]["program_minus_b0_accepted"][1] > 0,
    }
    assert recomputed == H, (recomputed, H); checks += 1

    hdr1 = ["Generator", "Condition", "RefCOCO testB", "RefCOCO+ testB",
            "RefCOCO testB, minus B0 (95% CI)", "RefCOCO+ testB, minus B0 (95% CI)"]
    rows1 = [["-", "Corrected B0 (SAM 3 top-1)", f"{rc['b0']:.2f}", f"{rp['b0']:.2f}", "-", "-"]]
    names = {"program": "Program alone", "rule": "Program + whole-image rule",
             "proptest": "Program + PropTest-style check", "both": "Spec-Guard (rule and check)"}
    for cell, gen in (("c5_ds", "DeepSeek-Coder-V2-Lite, C5"), ("c5_q7", "Qwen2.5-Coder-7B, C5")):
        for k in ("program", "rule", "proptest", "both"):
            a, b = rc["cells"][cell]["acc"][k], rp["cells"][cell]["acc"][k]
            if k == "both":
                da, db = ci(rc["cells"][cell]["both_minus_b0"]), ci(rp["cells"][cell]["both_minus_b0"])
            else:
                da = db = "-"
            rows1.append([gen, names[k], f"{a:.2f}", f"{b:.2f}", da, db])

    v = lambda x: "holds" if x else "does not hold"
    hdr2 = ["ID", "Registered statement", "RefCOCO testB", "RefCOCO+ testB", "Verdict"]
    rows2 = [
        ["H1", "Spec-Guard minus PropTest-style check above zero, both splits",
         ci(c5(rc)["both_minus_proptest"]), ci(c5(rp)["both_minus_proptest"]), v(H["H1_both_above_proptest"])],
        ["H2", "Spec-Guard minus program alone above zero, both splits",
         ci(c5(rc)["both_minus_program"]), ci(c5(rp)["both_minus_program"]), v(H["H2_both_above_program"])],
        ["H3", "RefCOCO+: Spec-Guard minus B0 above zero", "-", ci(c5(rp)["both_minus_b0"]), v(H["H3_refcocop_both_above_b0"])],
        ["H4", "RefCOCO: Spec-Guard minus B0 below zero", ci(c5(rc)["both_minus_b0"]), "-", v(H["H4_refcoco_both_below_b0"])],
        ["H5", "C5 minus C1 under the full guard above zero (degenerate: C1 accuracy 0.00)",
         ci(rc["c5_minus_c1_both"]), ci(rp["c5_minus_c1_both"]), v(H["H5_c5_above_c1_under_both"]) + "; not informative"],
        ["H6", "H1 for Qwen2.5-Coder-7B",
         ci(q7(rc)["both_minus_proptest"]), ci(q7(rp)["both_minus_proptest"]), v(H["H6_q7_both_above_proptest"])],
        ["H7", "Accepted programs minus all programs above zero, both splits",
         ci(rc["selective_c5_ds"]["accepted_minus_all"]), ci(rp["selective_c5_ds"]["accepted_minus_all"]), v(H["H7_accepted_above_all"])],
        ["H8", "RefCOCO+: on accepted samples, program minus B0 above zero",
         "-", ci(rp["selective_c5_ds"]["program_minus_b0_accepted"]), v(H["H8_refcocop_accepted_program_above_b0"])],
    ]
    note = ("Accuracy at IoU 0.5 on RefCOCO testB (n = {0}) and RefCOCO+ testB (n = {1}), modern stack after D34; "
            "splits not used before E24 (D38). Differences are paired, 95 percent cluster bootstrap by referent, "
            "10,000 draws, seed 4. Accepted share of Spec-Guard: {2:.2f} and {3:.2f} percent. The C1 DeepSeek cell is "
            "omitted: it produced no correct program, so H5 compares Spec-Guard with B0. Source: results/e24/e24_results.json."
            ).format(f"{rc['n']:,}", f"{rp['n']:,}", rc["selective_c5_ds"]["accepted_pct"], rp["selective_c5_ds"]["accepted_pct"])
    md = ["# E24: Spec-Guard on untouched testB", "", "## Accuracy", "",
          "| " + " | ".join(hdr1) + " |", "|" + "---|" * len(hdr1)] + ["| " + " | ".join(r) + " |" for r in rows1]
    md += ["", "## Registered hypotheses", "", "| " + " | ".join(hdr2) + " |", "|" + "---|" * len(hdr2)]
    md += ["| " + " | ".join(r) + " |" for r in rows2] + ["", note]
    (R / "tables/phase2b_e24.md").write_text("\n".join(md) + "\n")
    esc = lambda s: s.replace("%", "\\%").replace("_", "\\_")
    tex = ["% E24 accuracy", "\\begin{tabular}{llrrrr}", "\\toprule", " & ".join(esc(h) for h in hdr1) + " \\\\", "\\midrule"]
    tex += [" & ".join(esc(c) for c in r) + " \\\\" for r in rows1] + ["\\bottomrule", "\\end{tabular}", ""]
    tex += ["% E24 hypotheses", "\\begin{tabular}{llllr}", "\\toprule", " & ".join(esc(h) for h in hdr2) + " \\\\", "\\midrule"]
    tex += [" & ".join(esc(c) for c in r) + " \\\\" for r in rows2] + ["\\bottomrule", "\\end{tabular}"]
    (R / "tables/phase2b_e24.tex").write_text("\n".join(tex) + "\n")
    print(f"cross-checks passed: {checks}")
    print("\n".join(md))


if __name__ == "__main__":
    main()
