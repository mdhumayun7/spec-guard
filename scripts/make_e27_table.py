#!/usr/bin/env python
"""E27 tables, generated only from archived JSON (results/e27/e27_results.json).

Table 1: F1 at IoU 0.5 per system and variant (P0 template, P1 to P4 paraphrases), and the
paraphrase mean. Table 2: one-clause and two-clause F1, P0 and paraphrase. Table 3: registered
hypotheses H1 to H5 and the undirected comparisons, with paired 95 percent intervals over the 192
original samples. Cross-checks before writing: control C-E27 passed; the verdicts recomputed from
the intervals equal the stored ones; S3 on P0 is identical to archived E17 S3.
Outputs: results/tables/phase2b_e27.{md,tex}. Usage: python scripts/make_e27_table.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
SYS = ["C5-G Qwen", "C5-G DeepSeek", "S1 Qwen3-VL-8B", "S3 rule", "S3-N normaliser + rule"]
VARS = ["P0", "P1", "P2", "P3", "P4"]


def ci(x):
    return f"{x['diff']:+.2f} ({x['ci95'][0]:+.2f}, {x['ci95'][1]:+.2f})"


def main():
    d = json.load(open(R / "e27/e27_results.json"))
    assert d["control_passed"] is True, "control C-E27"
    assert d["control"]["b_p0_reproduces"]["S3 rule"]["identical_per_sample"] is True
    c = d["comparisons"]
    rec = {
        "H1_c5g_above_s3_paraphrase": c["C5-G Qwen minus S3, paraphrase"]["ci95"][0] > 0,
        "H2_c5g_keeps_within_10": c["C5-G Qwen paraphrase minus P0"]["diff"] >= -10,
        "H3_c5g_above_s1_paraphrase": c["C5-G Qwen minus S1, paraphrase"]["ci95"][0] > 0,
        "H4_s3_falls_on_paraphrase": c["S3 paraphrase minus P0"]["ci95"][1] < 0,
        "H5_ds_above_s3_paraphrase": c["C5-G DeepSeek minus S3, paraphrase"]["ci95"][0] > 0,
    }
    assert rec == d["hypotheses"], (rec, d["hypotheses"])
    checks = 3
    hdr1 = ["System"] + VARS + ["Paraphrase mean"]
    rows1 = [[s] + [f"{d['f1_by_variant'][s][v]:.2f}" for v in VARS] + [f"{d['f1_paraphrase_mean'][s]:.2f}"] for s in SYS]
    hdr2 = ["System", "One-clause P0", "One-clause paraphrase", "Two-clause P0", "Two-clause paraphrase"]
    rows2 = [[s, f"{d['f1_one_clause'][s]['P0']:.2f}", f"{d['f1_one_clause'][s]['paraphrase']:.2f}",
              f"{d['f1_two_clause'][s]['P0']:.2f}", f"{d['f1_two_clause'][s]['paraphrase']:.2f}"] for s in SYS]
    v = lambda x: "holds" if x else "does not hold"
    H = d["hypotheses"]
    hdr3 = ["ID", "Statement", "Statistic", "Verdict"]
    rows3 = [
        ["H1", "C5-G Qwen minus S3, paraphrase, lower bound above zero", ci(c["C5-G Qwen minus S3, paraphrase"]), v(H["H1_c5g_above_s3_paraphrase"])],
        ["H2", "C5-G Qwen paraphrase minus P0 not below -10", ci(c["C5-G Qwen paraphrase minus P0"]), v(H["H2_c5g_keeps_within_10"])],
        ["H3", "C5-G Qwen minus S1, paraphrase, lower bound above zero", ci(c["C5-G Qwen minus S1, paraphrase"]), v(H["H3_c5g_above_s1_paraphrase"])],
        ["H4", "S3 paraphrase minus P0, upper bound below zero", ci(c["S3 paraphrase minus P0"]), v(H["H4_s3_falls_on_paraphrase"])],
        ["H5", "C5-G DeepSeek minus S3, paraphrase, lower bound above zero", ci(c["C5-G DeepSeek minus S3, paraphrase"]), v(H["H5_ds_above_s3_paraphrase"])],
        ["-", "C5-G Qwen minus S3-N, paraphrase (no direction predicted)", ci(c["C5-G Qwen minus S3-N, paraphrase (no direction predicted)"]), "reported"],
        ["-", "C5-G Qwen minus S3-N, two-clause paraphrase", ci(c["C5-G Qwen minus S3-N, two-clause paraphrase"]), "reported"],
        ["-", "S3-N paraphrase minus P0 (no direction predicted)", ci(c["S3-N paraphrase minus P0 (no direction predicted)"]), "reported"],
        ["-", "S1 paraphrase minus P0 (descriptive)", ci(c["S1 paraphrase minus P0"]), "reported"],
    ]
    note = ("OpenRef test ordinal expressions read by the E17 parser (n = {0} samples, {1} rows); P0 is the template, "
            "P1 to P4 are deterministic paraphrases (scripts/e27_paraphrase.py). Per-sample F1 at IoU 0.5; paraphrase F1 "
            "is the mean over P1 to P4 of each sample; paired bootstrap over samples, 10,000 draws, seed 4. Registered "
            "under e27-registered, amendment 1 before e27-frozen, run once. S3-N status counts: see e27_results.json. "
            "Source: results/e27/e27_results.json.").format(d["n"]["samples"], d["n"]["rows"])
    md = ["# E27: robustness to phrasing on OpenRef ordinals", "", "## F1 by variant", "",
          "| " + " | ".join(hdr1) + " |", "|" + "---|" * len(hdr1)] + ["| " + " | ".join(r) + " |" for r in rows1]
    md += ["", "## One-clause and two-clause", "", "| " + " | ".join(hdr2) + " |", "|" + "---|" * len(hdr2)]
    md += ["| " + " | ".join(r) + " |" for r in rows2]
    md += ["", "## Hypotheses and comparisons", "", "| " + " | ".join(hdr3) + " |", "|" + "---|" * len(hdr3)]
    md += ["| " + " | ".join(r) + " |" for r in rows3] + ["", note]
    (R / "tables/phase2b_e27.md").write_text("\n".join(md) + "\n")
    esc = lambda t: t.replace("%", "\\%").replace("_", "\\_")
    tex = []
    for name, hdr, rows, spec in (("E27 F1 by variant", hdr1, rows1, "lrrrrrr"), ("E27 clauses", hdr2, rows2, "lrrrr"),
                                  ("E27 hypotheses", hdr3, rows3, "llll")):
        tex += [f"% {name}", f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(esc(h) for h in hdr) + " \\\\",
                "\\midrule"] + [" & ".join(esc(x) for x in r) + " \\\\" for r in rows] + ["\\bottomrule", "\\end{tabular}", ""]
    (R / "tables/phase2b_e27.tex").write_text("\n".join(tex))
    print(f"cross-checks passed: {checks}")
    print("\n".join(md))


if __name__ == "__main__":
    main()
