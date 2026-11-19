#!/usr/bin/env python
"""Section 18 comparison table (T7): 2026 systems on the same samples, generated only from archived JSON.

Rows on RefCOCO testA and RefCOCO+ testA: Qwen3-VL-8B end to end (E9), corrected B0 (E14), C5-DeepSeek
programs (E18), and the programs with the whole-image rule (E20), the PropTest-style check and both (E23).
Cross-checks before writing: E23 program, B0 and rule accuracy equal the E18, E14 and E20 files; the
Qwen3-VL accuracy and n equal the E9 summaries; E23 control passed. Differences against B0 are paired
95 percent cluster-bootstrap intervals by referent; none is available for Qwen3-VL (no paired test).
Outputs: results/tables/phase2b_t7.{md,tex}. Usage: python scripts/make_t7_table.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
TOL = 0.01


def J(p):
    return json.load(open(R / p))


def ci(t):
    return f"{t[0]:+.2f} ({t[1]:+.2f}, {t[2]:+.2f})"


def main():
    e23 = J("e23/e23_results.json")
    fc = J("e20/fallback_counterfactual.json")
    assert e23["control_passed"] is True, "E23 control did not pass"
    splits = [("refcoco", "refcoco", "RefCOCO testA"), ("refcoco+", "refcocop", "RefCOCO+ testA")]
    rows = {k: [] for k in ("vlm", "b0", "prog", "rule", "test", "both")}
    checks = 0
    for key, short, _ in splits:
        a = e23[key]["acc"]
        cmp_ = J(f"e18_e7/c5_ds_{short}_compare.json")
        b0s = J(f"phase2a_e14/e14_modern_{short}_test_summary.json")
        q = J(f"phase2a_qwen3vl/qwen3vl_{short}_summary.json")
        f = fc[f"c5_ds_{short}"]
        assert abs(a["program"] - cmp_["acc_post"]) <= TOL; checks += 1
        assert abs(a["b0"] - b0s["corrected_b0_acc_iou50"]) <= TOL; checks += 1
        assert abs(a["rule"] - f["acc_counterfactual"]) <= TOL; checks += 1
        assert a["qwen3vl_8b_e9"] == q["overall_acc_iou50"] and q["n"] == e23[key]["n"]; checks += 1
        rows["vlm"].append((a["qwen3vl_8b_e9"], None))
        rows["b0"].append((a["b0"], None))
        rows["prog"].append((a["program"], cmp_["post_minus_b0"]))
        rows["rule"].append((a["rule"], f["cf_minus_b0"]))
        rows["test"].append((a["proptest"], e23[key]["proptest_minus_b0"]))
        rows["both"].append((a["both"], e23[key]["both_minus_b0"]))
    labels = {"vlm": "Qwen3-VL-8B, end to end (E9)", "b0": "Corrected B0: SAM 3 top-1 (E14)",
              "prog": "C5-DeepSeek programs (E18)", "rule": "Programs + whole-image rule (G4; E20)",
              "test": "Programs + PropTest-style check (E23)", "both": "Programs + rule and check (E23)"}
    hdr = ["System"] + [f"{n} acc" for _, _, n in splits] + [f"{n} minus B0 (95% CI)" for _, _, n in splits]
    out = []
    for k in ("vlm", "b0", "prog", "rule", "test", "both"):
        accs = [f"{v[0]:.2f}" for v in rows[k]]
        difs = ["-" if v[1] is None else ci([round(x, 2) for x in v[1]]) for v in rows[k]]
        out.append([labels[k]] + accs + difs)
    note = ("Accuracy at IoU 0.5 on the same samples (RefCOCO testA n = {0}, RefCOCO+ testA n = {1}), modern stack "
            "after D34. Differences are paired, 95 percent cluster bootstrap by referent, 10,000 draws. No paired "
            "interval is computed for Qwen3-VL-8B. The whole-image rule was found on these splits (E20); E23 states "
            "this limitation in its registration. Sources: results/e23/e23_results.json, results/e18_e7, "
            "results/e20/fallback_counterfactual.json, results/phase2a_e14, results/phase2a_qwen3vl."
            ).format(f"{e23['refcoco']['n']:,}", f"{e23['refcoco+']['n']:,}")
    md = ["# Comparison with 2026 systems on the same samples (T7)", "", "| " + " | ".join(hdr) + " |",
          "|" + "---|" * len(hdr)] + ["| " + " | ".join(r) + " |" for r in out] + ["", note]
    (R / "tables/phase2b_t7.md").write_text("\n".join(md) + "\n")
    esc = lambda s: s.replace("%", "\\%").replace("_", "\\_")
    tex = ["\\begin{tabular}{lrrrr}", "\\toprule", " & ".join(esc(h) for h in hdr) + " \\\\", "\\midrule"]
    tex += [" & ".join(esc(c) for c in r) + " \\\\" for r in out] + ["\\bottomrule", "\\end{tabular}"]
    (R / "tables/phase2b_t7.tex").write_text("\n".join(tex) + "\n")
    print(f"cross-checks passed: {checks}")
    print("\n".join(md))


if __name__ == "__main__":
    main()
