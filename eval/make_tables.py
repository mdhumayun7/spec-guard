"""Phase 1 tables built from archived JSON only (no typed numbers).

A cell's accuracy is taken from the paired-statistics files, which exist only
for comparisons whose gates passed, and every value is cross-checked against
the cell's summary file. Spatial and non-spatial values use the canonical
partition applied by eval/paired_stats.py (D22). Intervals are ref_id
cluster-bootstrap 95% intervals. Tags containing "oracle" are excluded.

Outputs (results/tables/):
  phase1_results.md / .tex        accuracy per dataset, method and condition
  phase1_subsets.md / .tex        spatial and non-spatial accuracy
  phase1_significance.md / .tex   every paired comparison with cluster CI
Usage: python eval/make_tables.py
"""
import glob
import json
import os
import re
import sys

TAG = re.compile(r"__m2_(.+?)_(testA|test)_full\.jsonl$")
DS = [("refcoco", "RefCOCO testA"), ("refcocop", "RefCOCO+ testA"), ("refcocog", "RefCOCOg test")]
BASE = [("b0", "B0 (detector)"), ("b0attr", "B0-attr"), ("b0clip", "B0-clip")]
GEN = [("q7", "Qwen2.5-Coder-7B"), ("ds", "DeepSeek-Coder-V2-Lite"), ("yi", "Yi-Coder-9B")]
SHORT = {"b0": "B0", "b0attr": "B0-attr", "b0clip": "B0-clip", "q7": "Qwen", "ds": "DeepSeek", "yi": "Yi"}
CONDS = ["C1", "C2", "C3", "C4", "C5"]
SUBSETS = ("all", "spatial", "non_spatial")


def parse(path):
    for name in (os.path.basename(path), os.path.basename(os.path.dirname(path)) + ".jsonl"):
        m = TAG.search(name)
        if m:
            tag, split = m.group(1), m.group(2)
            parts = tag.split("_")
            cond = parts[2].upper() if len(parts) > 2 else "B"
            return tag, split, parts[0], parts[1], cond
    return None


cells, comps, problems = {}, [], []
for f in sorted(glob.glob("results/phase1_stats/*.json")):
    with open(f) as fh:
        d = json.load(fh)
    if not isinstance(d, dict) or "subsets" not in d:
        continue
    if "cluster_ci_diff" not in d["subsets"].get("all", {}):
        continue
    pa, pb = parse(d["a"]), parse(d["b"])
    if not pa or not pb:
        problems.append("cannot parse cell tags in " + f)
        continue
    if "oracle" in pa[0] or "oracle" in pb[0]:
        continue
    for side, p in (("a", pa), ("b", pb)):
        vals = {k: (d["subsets"][k]["acc_" + side], d["subsets"][k]["cluster_ci_" + side])
                for k in SUBSETS}
        if p[0] in cells and cells[p[0]]["vals"]["all"][0] != vals["all"][0]:
            problems.append("accuracy of %s differs in %s" % (p[0], f))
        cells.setdefault(p[0], {"meta": p, "vals": vals})
    comps.append((pa, pb, d["subsets"]))

for tag, c in cells.items():
    split = c["meta"][1]
    s = "results/phase1_summaries/%s_%s_full.json" % (tag, split)
    if not os.path.exists(s):
        problems.append("no summary file for " + tag)
        continue
    with open(s) as fh:
        acc = json.load(fh)["acc_iou50"]
    if abs(acc - c["vals"]["all"][0]) > 0.006:
        problems.append("summary %.2f != stats %.2f for %s" % (acc, c["vals"]["all"][0], tag))


def cell_text(v):
    acc, ci = v
    return "%.2f [%.2f, %.2f]" % (acc, ci[0], ci[1])


def lookup(gen, ds, cond, subset="all"):
    for tag, c in cells.items():
        _, _, g, dd, cc = c["meta"]
        if g == gen and dd == ds and cc == cond:
            return cell_text(c["vals"][subset])
    return "-"


def write(name, header, rows):
    os.makedirs("results/tables", exist_ok=True)
    with open("results/tables/%s.md" % name, "w") as fh:
        fh.write("| " + " | ".join(header) + " |\n")
        fh.write("|" + "---|" * len(header) + "\n")
        for r in rows:
            fh.write("| " + " | ".join(r) + " |\n")
    esc = lambda s: s.replace("_", "\\_").replace("%", "\\%")
    with open("results/tables/%s.tex" % name, "w") as fh:
        fh.write("\\begin{tabular}{" + "l" * len(header) + "}\n\\hline\n")
        fh.write(" & ".join(esc(h) for h in header) + " \\\\\n\\hline\n")
        for r in rows:
            fh.write(" & ".join(esc(x) for x in r) + " \\\\\n")
        fh.write("\\hline\n\\end{tabular}\n")


res_rows, sub_rows = [], []
for ds, dname in DS:
    for gen, gname in BASE:
        v = lookup(gen, ds, "B")
        if v != "-":
            res_rows.append([dname, gname, v] + ["-"] * 5)
            sub_rows.append([dname, gname, "B0", lookup(gen, ds, "B", "spatial"),
                             lookup(gen, ds, "B", "non_spatial")])
    for gen, gname in GEN:
        row = [lookup(gen, ds, c) for c in CONDS]
        if any(x != "-" for x in row):
            res_rows.append([dname, gname, "-"] + row)
            for c in CONDS:
                if lookup(gen, ds, c) != "-":
                    sub_rows.append([dname, gname, c, lookup(gen, ds, c, "spatial"),
                                     lookup(gen, ds, c, "non_spatial")])
write("phase1_results", ["Dataset", "Method", "Baseline"] + CONDS, res_rows)
write("phase1_subsets", ["Dataset", "Method", "Condition", "Spatial", "Non-spatial"], sub_rows)

order = {d: i for i, (d, _) in enumerate(DS)}
sig_rows = []
for pa, pb, sub in sorted(comps, key=lambda x: (order.get(x[0][3], 9), x[0][0], x[1][0])):
    name = lambda p: SHORT.get(p[2], p[2]) + ("" if p[4] == "B" else "-" + p[4])
    diffs = []
    for k in SUBSETS:
        x = sub[k]
        diffs.append("%+.2f [%.2f, %.2f]" % (x["diff_b_minus_a"], x["cluster_ci_diff"][0],
                                              x["cluster_ci_diff"][1]))
    lo, hi = sub["all"]["cluster_ci_diff"]
    sig_rows.append([dict(DS).get(pa[3], pa[3]), name(pa) + " to " + name(pb)] + diffs
                    + ["yes" if lo > 0 or hi < 0 else "no", str(sub["all"]["n_clusters"])])
write("phase1_significance", ["Dataset", "Comparison (a to b)", "Diff all", "Diff spatial",
                              "Diff non-spatial", "CI excludes 0", "Clusters"], sig_rows)

print("cells", len(cells), "comparisons", len(comps))
for p in problems:
    print("PROBLEM", p)
sys.exit(1 if problems else 0)
