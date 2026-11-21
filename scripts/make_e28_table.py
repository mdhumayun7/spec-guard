#!/usr/bin/env python
"""E28 tables, generated only from archived JSON (results/e28/e28_results.json).

Table 1: F1 at IoU 0.5 by category for the router (amended, primary), the router as registered,
C5-G Qwen, S1 Qwen3-VL-8B and S3, on template phrasing (1,681 rows) and ordinal paraphrases (192
samples). Table 2: hypotheses H1 to H5 and the reported comparisons with paired 95 percent
intervals. Table 3: route-T share, latency per row (descriptive) and the oracle bound (an upper
bound, never an accuracy). Cross-checks before writing: control C-E28 passed in every part; the
verdicts recomputed from the intervals equal the stored ones.
Outputs: results/tables/phase2b_e28.{md,tex}. Usage: python scripts/make_e28_table.py
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"


def ci(x):
    return f"{x['diff']:+.2f} ({x['ci95'][0]:+.2f}, {x['ci95'][1]:+.2f})"


def main():
    d = json.load(open(R / "e28/e28_results.json"))
    assert d["control_passed"] is True and all(v["passed"] for v in d["control"].values()), "control C-E28"
    c = d["comparisons"]
    rec = {
        "H1_router_above_c5g_paraphrase": c["Router minus C5-G, ordinal paraphrase"]["ci95"][0] > 0,
        "H2_router_not_below_c5g_multi_single": c["Router minus C5-G, multi"]["diff"] >= -1 and c["Router minus C5-G, single"]["diff"] >= -1,
        "H3_router_above_s1_ordinal": c["Router minus S1, ordinal template"]["ci95"][0] > 0 and c["Router minus S1, ordinal paraphrase"]["ci95"][0] > 0,
        "H4_router_above_s1_multi": c["Router minus S1, multi"]["ci95"][0] > 0,
        "H5_router_above_s1_all": c["Router minus S1, all template rows"]["ci95"][0] > 0,
    }
    assert rec == d["hypotheses"], (rec, d["hypotheses"])
    checks = 2
    ft, fp = d["f1_template"], d["f1_paraphrase"]
    hdr1 = ["System", "Ordinal (template)", "Ordinal (paraphrase)", "Multi-target", "Single-target", "All template rows"]
    f = lambda v: "-" if v is None else f"{v:.2f}"
    rows1 = []
    for s in ("Router", "Router as registered", "C5-G Qwen", "S1 Qwen3-VL-8B"):
        rows1.append([s, f(ft[s]["ordinal"]), f(fp.get(s)), f(ft[s]["multi"]), f(ft[s]["single"]), f(ft[s]["all"])])
    rows1.append(["S3 rule", f(ft["S3 rule"]["ordinal"]), "0.00 (E27)", "-", "-", "-"])
    rows1.append(["S3-N (E27)", "-", f(fp["S3-N"]), "-", "-", "-"])
    v = lambda x: "holds" if x else "does not hold"
    H = d["hypotheses"]
    hdr2 = ["ID", "Statement", "Statistic", "Verdict"]
    rows2 = [
        ["H1", "Router minus C5-G, ordinal paraphrase", ci(c["Router minus C5-G, ordinal paraphrase"]), v(H["H1_router_above_c5g_paraphrase"])],
        ["H2", "Router minus C5-G, multi; single (not below -1)",
         f"{c['Router minus C5-G, multi']['diff']:+.2f}; {c['Router minus C5-G, single']['diff']:+.2f}", v(H["H2_router_not_below_c5g_multi_single"])],
        ["H3", "Router minus S1, ordinal template; paraphrase",
         ci(c["Router minus S1, ordinal template"]) + "; " + ci(c["Router minus S1, ordinal paraphrase"]), v(H["H3_router_above_s1_ordinal"])],
        ["H4", "Router minus S1, multi", ci(c["Router minus S1, multi"]), v(H["H4_router_above_s1_multi"])],
        ["H5", "Router minus S1, all 1,681 template rows", ci(c["Router minus S1, all template rows"]), v(H["H5_router_above_s1_all"])],
    ]
    for k in ("Router minus S3-N, ordinal paraphrase (no direction predicted)", "Router minus S1, single (no direction predicted)",
              "Router minus C5-G, ordinal template (no direction predicted)", "As registered minus C5-G, ordinal paraphrase",
              "As registered minus C5-G, multi", "As registered minus C5-G, single", "As registered minus S1, all template rows"):
        rows2.append(["-", k, ci(c[k]), "reported"])
    hdr3 = ["Measure", "Value"]
    rows3 = [[f"Route T, {k}", f"{a} of {b}"] for k, (a, b) in d["route_T_share"].items()]
    rows3 += [[f"Latency per row, {k} (s)", f"{x:.3f}"] for k, x in d["latency_s_descriptive"].items() if x is not None]
    o = d["oracle_upper_bound_not_accuracy"]
    rows3 += [["Oracle upper bound (not an accuracy), all template rows", f"{o['all_template_rows']:.2f}"],
              ["Oracle upper bound (not an accuracy), ordinal paraphrase", f"{o['ordinal_paraphrase']:.2f}"]]
    note = ("OpenRef test (1,681 rows, template phrasing) and E27 paraphrases (192 ordinal samples x P1 to P4). Router: "
            "route T (normaliser line read by the E17 parser and stated in the expression, E28 amendment 1) answered by a "
            "template program with live SAM 3; otherwise the frozen C5-G Qwen program. Per-sample F1 at IoU 0.5; paired "
            "bootstrap over samples, 10,000 draws, seed 4. Latencies are means of archived per-row timings from different jobs "
            "on a shared GPU; descriptive. Source: results/e28/e28_results.json.")
    md = ["# E28: decidable router (OpenRef test)", "", "## F1", "", "| " + " | ".join(hdr1) + " |", "|" + "---|" * len(hdr1)]
    md += ["| " + " | ".join(r) + " |" for r in rows1]
    md += ["", "## Hypotheses and comparisons", "", "| " + " | ".join(hdr2) + " |", "|" + "---|" * len(hdr2)]
    md += ["| " + " | ".join(r) + " |" for r in rows2]
    md += ["", "## Routing, latency and oracle bound", "", "| " + " | ".join(hdr3) + " |", "|" + "---|" * len(hdr3)]
    md += ["| " + " | ".join(r) + " |" for r in rows3] + ["", note]
    (R / "tables/phase2b_e28.md").write_text("\n".join(md) + "\n")
    esc = lambda t: t.replace("%", "\\%").replace("_", "\\_")
    tex = []
    for name, hdr, rows, spec in (("E28 F1", hdr1, rows1, "lrrrrr"), ("E28 hypotheses", hdr2, rows2, "llll"),
                                  ("E28 routing", hdr3, rows3, "lr")):
        tex += [f"% {name}", f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(esc(h) for h in hdr) + " \\\\",
                "\\midrule"] + [" & ".join(esc(x) for x in r) + " \\\\" for r in rows] + ["\\bottomrule", "\\end{tabular}", ""]
    (R / "tables/phase2b_e28.tex").write_text("\n".join(tex))
    print(f"cross-checks passed: {checks}")
    print("\n".join(md))


if __name__ == "__main__":
    main()
