#!/usr/bin/env python
"""E25 tables, generated only from archived JSON.

Sources: results/e25/e25_results.json (registered analysis, scripts/e25_analyze.py) and
results/e25/d39_stratification.json (post hoc, descriptive, D39, scripts/e25_stratify.py).
Table 1: F1 at IoU 0.5 on OpenRef test for C5-G against C5-O, S1 (Qwen3-VL-8B) and S3 (rule), with
paired differences and 95 percent intervals, for both generators.
Table 2: the registered hypotheses H1 to H6 with their statistic and verdict.
Table 3 (D39, descriptive): two-clause F1 by grid regularity and template type.
Cross-checks before writing: control C-E25 passed; the C5-O numbers equal the archived E19 values;
the verdicts recomputed from the intervals equal the stored ones; D39 covers 151 samples and its
"all" stratum equals the registered two-clause F1.
Outputs: results/tables/phase2b_e25.{md,tex}. Usage: python scripts/make_e25_table.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
TOL = 0.01


def ci(x):
    return f"{x['diff']:+.2f} ({x['ci95'][0]:+.2f}, {x['ci95'][1]:+.2f})"


def main():
    d = json.load(open(R / "e25/e25_results.json"))
    s = json.load(open(R / "e25/d39_stratification.json"))
    assert d["control_passed"] is True and all(v["passed"] for v in d["control"].values()), "control C-E25"
    checks = 1
    q, ds = d["7B"], d["DS"]
    assert abs(q["c5o_f1"]["ordinal"] - 19.49) < TOL and abs(q["c5o_f1"]["two_clause"] - 4.64) < TOL; checks += 1
    rec = {
        "H1_two_clause_above_c5o": q["two_clause_minus_c5o"]["ci95"][0] > 0,
        "H2_two_clause_above_20": q["f1"]["two_clause"] > 20,
        "H3_ordinal_above_s1": q["ordinal_minus_s1"]["ci95"][0] > 0,
        "H4_multi_single_not_below_minus_2": q["multi_minus_c5o"]["diff"] >= -2 and q["single_minus_c5o"]["diff"] >= -2,
        "H5_ordinal_below_s3": q["ordinal_minus_s3"]["ci95"][1] < 0,
        "H6_ds_two_clause_above_c5o": ds["two_clause_minus_c5o"]["ci95"][0] > 0,
    }
    assert rec == d["hypotheses"], (rec, d["hypotheses"]); checks += 1
    assert s["n"] == 151 and abs(s["by_stratum"]["all"]["C5-G Qwen"]["f1"] - q["f1"]["two_clause"]) < TOL; checks += 1

    n = d["n"]
    hdr1 = ["Measure", "n", "Qwen2.5-Coder-7B", "DeepSeek-Coder-V2-Lite (stripped)"]
    rows1 = []
    for lab, k in (("Ordinal F1, C5-G", "ordinal"), ("Two-clause ordinal F1, C5-G", "two_clause"),
                   ("One-clause ordinal F1, C5-G", "one_clause"), ("Multi-target F1, C5-G", "multi"),
                   ("Single-target F1, C5-G", "single")):
        rows1.append([lab, str(n[k]), f"{q['f1'][k]:.2f} (C5-O {q['c5o_f1'][k]:.2f})",
                      f"{ds['f1'][k]:.2f} (C5-O {ds['c5o_f1'][k]:.2f})"])
    for lab, k, nn in (("Two-clause, C5-G minus C5-O", "two_clause_minus_c5o", "two_clause"),
                       ("Ordinal, C5-G minus C5-O", "ordinal_minus_c5o", "ordinal"),
                       ("Ordinal, C5-G minus S1 (Qwen3-VL-8B)", "ordinal_minus_s1", "ordinal"),
                       ("Ordinal, C5-G minus S3 (rule)", "ordinal_minus_s3", "ordinal"),
                       ("Multi-target, C5-G minus C5-O", "multi_minus_c5o", "multi"),
                       ("Single-target, C5-G minus C5-O", "single_minus_c5o", "single")):
        rows1.append([lab, str(n[nn]), ci(q[k]), ci(ds[k])])
    rows1.append(["Share of the C5-O to S3 ordinal gap closed", "-",
                  f"{q['share_of_c5o_to_s3_gap_closed']:.2f}", f"{ds['share_of_c5o_to_s3_gap_closed']:.2f}"])
    rows1.append(["Execution errors", str(sum(n[k] for k in ("ordinal", "multi", "single"))),
                  str(q["execution_errors"]), str(ds["execution_errors"])])

    H = d["hypotheses"]
    v = lambda x: "holds" if x else "does not hold"
    hdr2 = ["ID", "Registered statement", "Statistic", "Verdict"]
    rows2 = [
        ["H1", "Qwen two-clause F1, C5-G minus C5-O, lower bound above zero", ci(q["two_clause_minus_c5o"]), v(H["H1_two_clause_above_c5o"])],
        ["H2", "Qwen two-clause F1 of C5-G above 20", f"{q['f1']['two_clause']:.2f}", v(H["H2_two_clause_above_20"])],
        ["H3", "Qwen ordinal F1, C5-G minus S1, lower bound above zero", ci(q["ordinal_minus_s1"]), v(H["H3_ordinal_above_s1"])],
        ["H4", "Qwen multi and single F1, C5-G minus C5-O, not below -2",
         f"{q['multi_minus_c5o']['diff']:+.2f}; {q['single_minus_c5o']['diff']:+.2f}", v(H["H4_multi_single_not_below_minus_2"])],
        ["H5", "Qwen ordinal F1 of C5-G below S3 (expected)", ci(q["ordinal_minus_s3"]), v(H["H5_ordinal_below_s3"])],
        ["H6", "H1 for DeepSeek (strip rule)", ci(ds["two_clause_minus_c5o"]), v(H["H6_ds_two_clause_above_c5o"])],
    ]

    systems = ["C5-G Qwen", "C5-G DeepSeek", "C5-O Qwen", "S3 rule", "S1 Qwen3-VL-8B"]
    hdr3 = ["Stratum (two-clause)", "n"] + systems
    rows3 = []
    for key, lab in (("all", "All"), ("regularity / regular", "Regular grid"),
                     ("regularity / irregular", "Irregular grid"), ("regularity / undefined", "Undefined"),
                     ("type / column", "Column templates"), ("type / row", "Row templates"),
                     ("type x regularity / column / irregular", "Column, irregular")):
        st = s["by_stratum"][key]
        rows3.append([lab, str(st[systems[0]]["n"])] + [f"{st[x]['f1']:.2f}" for x in systems])

    note = ("OpenRef test, E17 manifest; per-sample F1 at IoU 0.5; paired bootstrap over samples, 10,000 draws, "
            "seed 4; tau 0.40, primitives grouping, modern stack after D34; registered under tag e25-registered, "
            "run once under e25-frozen. C5-O, S1 and S3 are the archived E19 and E17 runs on the same samples. "
            "Table 3 is post hoc and descriptive (D39). Sources: results/e25/e25_results.json, "
            "results/e25/d39_stratification.json.")
    md = ["# E25: a grouping primitive for ordinal composition (OpenRef test)", "", "## F1 and paired differences", "",
          "| " + " | ".join(hdr1) + " |", "|" + "---|" * len(hdr1)] + ["| " + " | ".join(r) + " |" for r in rows1]
    md += ["", "## Registered hypotheses", "", "| " + " | ".join(hdr2) + " |", "|" + "---|" * len(hdr2)]
    md += ["| " + " | ".join(r) + " |" for r in rows2]
    md += ["", "## Two-clause F1 by grid regularity and template type (D39, post hoc)", "",
           "| " + " | ".join(hdr3) + " |", "|" + "---|" * len(hdr3)] + ["| " + " | ".join(r) + " |" for r in rows3]
    md += ["", note]
    (R / "tables").mkdir(exist_ok=True)
    (R / "tables/phase2b_e25.md").write_text("\n".join(md) + "\n")
    esc = lambda t: t.replace("%", "\\%").replace("_", "\\_")
    tex = []
    for name, hdr, rows, spec in (("E25 F1", hdr1, rows1, "lrll"), ("E25 hypotheses", hdr2, rows2, "llll"),
                                  ("E25 D39 strata", hdr3, rows3, "lrrrrrr")):
        tex += [f"% {name}", f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(esc(h) for h in hdr) + " \\\\",
                "\\midrule"] + [" & ".join(esc(c) for c in r) + " \\\\" for r in rows] + ["\\bottomrule", "\\end{tabular}", ""]
    (R / "tables/phase2b_e25.tex").write_text("\n".join(tex))
    print(f"cross-checks passed: {checks}")
    print("\n".join(md))


if __name__ == "__main__":
    main()
