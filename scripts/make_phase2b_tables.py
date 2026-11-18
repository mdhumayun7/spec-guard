#!/usr/bin/env python
"""Phase 2B tables built from archived JSON only (no typed numbers).

Cross-checks, each stopping the script on failure:
  main      program and corrected-B0 accuracy agree between results/e18_e7 compare files and
            results/e20 fallback counterfactual files (within 0.01)
  fallback  program and B0 accuracy agree between results/e18_specguard and results/e20
  openref   S1 and C5-O ordinal F1 agree between the score files and results/e19/paired
Outputs (results/tables/): phase2b_main, phase2b_fallback, phase2b_openref (.md and .tex).
Usage: python scripts/make_phase2b_tables.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
OUT = R / "tables"
DSN = {"refcoco": "RefCOCO testA", "refcocop": "RefCOCO+ testA", "refcocog": "RefCOCOg test"}
GEN = {"ds": "DeepSeek-Coder-V2-Lite", "q7": "Qwen2.5-Coder-7B", "yi": "Yi-Coder-9B"}


def J(p):
    return json.load(open(p))


def ci(t):
    return f"{t[0]:+.2f} ({t[1]:+.2f}, {t[2]:+.2f})"


def write(name, title, header, rows, notes):
    md = [f"# {title}", "", "| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    md += [""] + [f"- {n}" for n in notes]
    (OUT / f"{name}.md").write_text("\n".join(md) + "\n")
    esc = lambda s: s.replace("%", "\\%").replace("_", "\\_").replace("&", "\\&")
    tex = ["\\begin{tabular}{" + "l" * len(header) + "}", "\\hline",
           " & ".join(esc(h) for h in header) + " \\\\", "\\hline"]
    tex += [" & ".join(esc(c) for c in r) + " \\\\" for r in rows]
    tex += ["\\hline", "\\end{tabular}"]
    (OUT / f"{name}.tex").write_text("\n".join(tex) + "\n")
    print(f"{name}: {len(rows)} rows")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fc = {"modern": J(R / "e20/fallback_counterfactual.json"),
          "legacy": J(R / "e20/fallback_counterfactual_legacy.json")}
    vlm = {ds: J(R / f"phase2a_qwen3vl/qwen3vl_{ds}_summary.json")["overall_acc_iou50"] for ds in DSN}
    checks = 0

    # main: C5 cells, both stacks
    rows = []
    for stack in ("modern", "legacy"):
        for ds in DSN:
            for g in GEN:
                cell = f"c5_{g}_{ds}"
                f = R / "e18_e7" / (f"{cell}_compare.json" if stack == "modern" else f"legacy_{cell}_compare.json")
                if not f.exists() or cell not in fc[stack]:
                    continue
                c, x = J(f), fc[stack][cell]
                assert abs(c["acc_post"] - x["acc_program"]) < 0.01, (stack, cell, "program")
                assert abs(c["acc_corrected_b0"] - x["acc_b0"]) < 0.01, (stack, cell, "b0")
                checks += 2
                rows.append([stack, DSN[ds], GEN[g], f"{c['acc_post']:.2f}", ci(c["post_minus_b0"]),
                             f"{x['whole_image_pct']:.2f}", f"{x['acc_counterfactual']:.2f}",
                             ci(x["cf_minus_b0"]), f"{c['acc_corrected_b0']:.2f}", f"{vlm[ds]:.2f}"])
    write("phase2b_main", "C5 programs against their own detector and Qwen3-VL-8B (accuracy at IoU 0.5, %)",
          ["Stack", "Split", "Generator", "Program", "Program - B0 (95% CI)", "Whole-image returns (%)",
           "Program + G4 whole-image", "+G4 - B0 (95% CI)", "Corrected B0", "Qwen3-VL-8B"],
          rows, ["Program: post-D34 execution (E18). Corrected B0: detector's top detection for the full query (E14, D33).",
                 "G4 whole-image clause (Spec-Guard specification of 2026-11-02): a whole-image return is replaced by the corrected B0 box. "
                 "Computed on test after the E20 trace; the confirmatory test is E21 on val.",
                 "Intervals: ref_id cluster bootstrap, 10,000 draws, seed 4. Qwen3-VL-8B: E9, one run per split.",
                 "Sources: results/e18_e7/*compare.json, results/e20/fallback_counterfactual*.json, results/phase2a_qwen3vl/*_summary.json.",
                 "Not shown: legacy C5-DeepSeek RefCOCO+ has no compare file (held cell in E18: the archived 43.26 did not reproduce; the "
                 "post-D34 value 47.05 reproduced twice, and no D34 effect is reported for it). Modern Yi-Coder-9B was run on RefCOCO only."])

    # fallback rates, modern
    rows = []
    for ds in DSN:
        sg = J(R / f"e18_specguard/specguard_g1g2_modern_{ds}.json")["cells"]
        for k in ("c2", "c3", "c4", "c5"):
            for g in GEN:
                key, cell = f"{k}_{g}", f"{k}_{g}_{ds}"
                if key not in sg or cell not in fc["modern"]:
                    continue
                s, x = sg[key], fc["modern"][cell]
                assert abs(s["program_acc"] - x["acc_program"]) < 0.01, (cell, "program")
                assert abs(s["b0_acc"] - x["acc_b0"]) < 0.01, (cell, "b0")
                checks += 2
                rows.append([DSN[ds], k.upper(), GEN[g], f"{s['program_acc']:.2f}", f"{s['g1_fire_pct']:.2f}",
                             f"{s['g2_fire_pct']:.2f}", f"{x['whole_image_pct']:.2f}", f"{s['acc_with_both']:.2f}",
                             f"{x['acc_counterfactual']:.2f}", f"{s['b0_acc']:.2f}"])
    write("phase2b_fallback", "Spec-Guard fire rates and accuracy, modern stack after D34 (%)",
          ["Split", "Prompt", "Generator", "Program only", "G1 fires", "G2 fires", "G4 whole-image fires",
           "With G1+G2", "With G4 whole-image", "Corrected B0"],
          rows, ["Program only is the accuracy without any check (roadmap: report it so gains are not only fallback).",
                 "A firing check routes the sample to the corrected B0 box. G1, G2: results/e18_specguard; G4: results/e20.",
                 "G3 is specified but not implemented."])

    # OpenRef test, F1 at IoU 0.5
    systems = [
        ("S1 Qwen3-VL-8B direct", "e17/s1_qwen3vl/test_score.json"),
        ("S2 SAM 3, all boxes >= tau", "e17/s2_b0_all/test_score.json"),
        ("S2 SAM 3, top-1", "e17/s2_b0_top1/test_score.json"),
        ("S3 fixed rule over SAM 3", "e17/s3_rule/test_score.json"),
        ("S4 Qwen2.5-Coder-7B, C5-L", "e17/s4_programs/test_7B_depth_desc_c5l_greedy_exec_tau0.40_d34_score.json"),
        ("S4 Qwen2.5-Coder-7B, C5-O (E19)", "e19/test/test_7B_depth_desc_c5o_greedy_score.json"),
        ("S4 DeepSeek-Coder-V2-Lite, C5-L, stripped (post hoc)",
         "e17/s4_programs/test_DeepSeek-Coder-V2-Lite_depth_desc_c5l_greedy_dedoctest_exec_tau0.40_d34_score.json"),
        ("S4 DeepSeek-Coder-V2-Lite, C5-O, stripped (post hoc)",
         "e19/test/test_DeepSeek-Coder-V2-Lite_depth_desc_c5o_greedy_dedoctest_score.json"),
    ]
    rows, f1 = [], {}
    for name, p in systems:
        d = J(R / p)["categories"]
        cells = []
        for cat in ("ordinal", "multi", "single"):
            if cat not in d:
                cells.append("not run"); continue
            v = d[cat]
            lo, hi = json.loads(v["ci95"]) if isinstance(v["ci95"], str) else v["ci95"]
            cells.append(f"{v['f1']:.2f} ({lo:.2f}, {hi:.2f})")
            f1[(name, cat)] = v["f1"]
        rows.append([name] + cells)
    pr = J(R / "e19/paired/7B_vs_S1_ordinal.json")
    assert abs(pr["f1_b"] - f1[("S1 Qwen3-VL-8B direct", "ordinal")]) < 1e-6, "S1 ordinal"
    assert abs(pr["f1_a"] - f1[("S4 Qwen2.5-Coder-7B, C5-O (E19)", "ordinal")]) < 1e-6, "C5-O ordinal"
    checks += 2
    write("phase2b_openref", "OpenRef test, F1 at IoU 0.5 (95% CI), one-to-one greedy matching",
          ["System", "Ordinal (n=195)", "Multi-target (n=983)", "Single (n=503)"],
          rows, ["S2 and S3 use tau 0.4; S3 alpha 0.3, NMS 0.5 (selected on dev, results/e17/selection.json).",
                 "S4 programs run on the modern stack after D34. DeepSeek rows are post hoc (doctest markers stripped, E17 amendment 3).",
                 "Sources: results/e17, results/e19."])
    print(f"cross-checks passed: {checks}")


if __name__ == "__main__":
    main()
