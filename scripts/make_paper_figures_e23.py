#!/usr/bin/env python
"""Phase 2B paper figures and latency table, generated only from archived JSON.

Every plotted value is read from a results file; the script contains no result numbers.
Each figure is drawn only after its cross-checks pass:
  F1 gap      e18_e7 compare files agree with the e20 counterfactual files (program, B0; 0.01)
  F2 rescue   file metadata matches the cell; post-D34 rescue-rate sign and interval counts reported
  F3 val      E21, G4-full and E22 agree on n, program, B0, rule accuracy and whole-image count
  F4 openref  S1 and C5-L scores agree with the archived paired files (E17, E19)
A cell that fails its check is skipped and listed, never plotted.

Outputs: results/figures/fig_{gap,rescue,val,openref}.{pdf,png}, results/figures/captions.md,
         results/tables/phase2b_latency.{md,tex}
Usage: python scripts/make_paper_figures_e23.py

Restored 2026-11-23 from commit 8bd4e50, where it was scripts/make_paper_figures.py. Commit 89a9dd0
replaced that file with the A1/A2 figure script, so these four figures and the latency table could no
longer be regenerated from HEAD. The only change is the list of other scripts' files in main(); the
restored script passes its 62 cross-checks and rewrites captions.md and
phase2b_latency.{md,tex} byte for byte; run with matplotlib 3.11.2 the PNGs are 6 to 10 px wider than
the committed ones (drawn with 3.11.1; tight bounding box), with the same data. The committed files are
kept.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
FIG = R / "figures"
TAB = R / "tables"

ACCENT = "#2a78d6"   # programs / this work
GREY = "#52514e"     # baselines and reference lines
GRID = "#e6e5e0"
DS = [("refcoco", "RefCOCO testA"), ("refcocop", "RefCOCO+ testA"), ("refcocog", "RefCOCOg test")]
GEN = [("ds", "DeepSeek-Coder-V2-Lite"), ("q7", "Qwen2.5-Coder-7B"), ("yi", "Yi-Coder-9B")]
TOL = 0.01

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "legend.fontsize": 7, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.0, "ytick.major.size": 0, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})

CHECKS, SKIPPED, NOTES = [], [], []


def J(p):
    return json.load(open(p))


def check(cond, msg):
    if not cond:
        sys.exit(f"CHECK FAILED: {msg}")
    CHECKS.append(msg)


def triple(t):
    p, lo, hi = (float(x) for x in t)
    assert lo <= p <= hi, (p, lo, hi)
    return p, lo, hi


def forest(ax, rows, series, zero=True):
    """rows: [{'label': str, key: (p, lo, hi)}]; series: [(key, color, filled, label)]."""
    n = len(rows)
    ys = list(range(n))[::-1]
    k = len(series)
    for y, r in zip(ys, rows):
        for j, (key, color, filled, _) in enumerate(series):
            if key not in r:
                continue
            p, lo, hi = r[key]
            off = (j - (k - 1) / 2) * 0.22 if k > 1 else 0.0
            ax.plot([lo, hi], [y + off] * 2, color=color, lw=1.0, solid_capstyle="butt", zorder=2)
            ax.plot([p], [y + off], marker="o", ms=3.6, mew=0.9, mec=color,
                    mfc=color if filled else "white", ls="none", zorder=3)
    if zero:
        ax.axvline(0, color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([r["label"] for r in rows])
    ax.set_ylim(-0.6, n - 0.4)
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.set_axisbelow(True)


def handles(series):
    return [Line2D([0], [0], color=c, lw=1.0, marker="o", ms=3.6, mew=0.9, mec=c,
                   mfc=c if f else "white", label=lab) for _, c, f, lab in series]


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=300)
    plt.close(fig)
    print(f"wrote {name}.pdf/.png")


# F1 -----------------------------------------------------------------------------------------
def fig_gap():
    fc = {"modern": J(R / "e20/fallback_counterfactual.json"),
          "legacy": J(R / "e20/fallback_counterfactual_legacy.json")}
    rows = []
    for dk, dn in DS:
        for gk, gn in GEN:
            row = {"label": f"{dn}, {gn}"}
            for stack, prefix in (("legacy", "legacy_"), ("modern", "")):
                f = R / "e18_e7" / f"{prefix}c5_{gk}_{dk}_compare.json"
                key = f"c5_{gk}_{dk}"
                if not f.exists():
                    continue
                c = J(f)
                a = fc[stack].get(key)
                if a is None:
                    SKIPPED.append(f"F1 {stack} {key}: no counterfactual record to cross-check")
                    continue
                if abs(c["acc_post"] - a["acc_program"]) > TOL or abs(c["acc_corrected_b0"] - a["acc_b0"]) > TOL:
                    SKIPPED.append(f"F1 {stack} {key}: compare {c['acc_post']:.2f}/{c['acc_corrected_b0']:.2f} "
                                   f"vs counterfactual {a['acc_program']:.2f}/{a['acc_b0']:.2f}")
                    continue
                CHECKS.append(f"F1 {stack} {key}: program and B0 agree across e18_e7 and e20")
                row[stack] = triple(c["post_minus_b0"])
            if "legacy" in row or "modern" in row:
                rows.append(row)
    check(len(rows) > 0, "F1 has rows")
    series = [("legacy", GREY, False, "2021-22 perception stack"),
              ("modern", ACCENT, True, "2026 perception stack")]
    fig, ax = plt.subplots(figsize=(3.4, 0.24 * len(rows) + 0.75))
    forest(ax, rows, series)
    ax.set_xlabel("C5 program minus corrected B0, accuracy points (95% CI)")
    ax.legend(handles=handles(series), loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2, frameon=False)
    save(fig, "fig_gap")
    return rows


# F2 -----------------------------------------------------------------------------------------
def fig_rescue():
    rows, pos, excl, total = [], 0, 0, 0
    for dk, dn in DS:
        for gk, gn in GEN[:2]:
            row = {"label": f"{dn}, {gn}"}
            for stack in ("legacy", "modern"):
                f = R / "e18_complementarity" / f"paired_{stack}_d34_{dk}_c5_{gk}_vs_c2_{gk}.json"
                check(f.exists(), f"F2 {f.name} exists")
                d = J(f)
                check(d["stack"].startswith(stack) and d["dataset"] == dk and d["a"] == f"c5_{gk}"
                      and d["b"] == f"c2_{gk}" and d["cluster_unit"] == "ref_id",
                      f"F2 {f.name} metadata matches cell")
                rr = d["rescue_rate"]
                row[stack] = triple([rr["diff"]] + list(rr["ci95"]))
                total += 1
                pos += rr["diff"] > 0
                excl += bool(rr["excludes_zero"])
            rows.append(row)
    NOTES.append(f"F2: {pos} of {total} post-D34 cells positive; {excl} intervals exclude zero")
    series = [("legacy", GREY, False, "2021-22 stack"), ("modern", ACCENT, True, "2026 stack")]
    fig, ax = plt.subplots(figsize=(3.4, 0.24 * len(rows) + 0.75))
    forest(ax, rows, series)
    ax.set_xlabel("Rescue rate on Qwen3-VL-8B errors, C5 minus C2, points (95% CI)")
    ax.legend(handles=handles(series), loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2, frameon=False)
    save(fig, "fig_rescue")


# F3 -----------------------------------------------------------------------------------------
def fig_val():
    e21, g4, e22 = J(R / "e21/e21_results.json"), J(R / "e21/g4full.json"), J(R / "e22/e22_results.json")
    splits = [("refcoco", "RefCOCO val"), ("refcoco+", "RefCOCO+ val")]
    for s, _ in splits:
        a, g, p = e21[s], g4[s], e22[s]
        check(a["n"] == g["n"] == p["n"], f"F3 {s} n agrees")
        check(a["acc_program"] == g["acc_program"] == p["acc"]["program"], f"F3 {s} program agrees")
        check(a["acc_b0"] == g["acc_b0"] == p["acc"]["b0"], f"F3 {s} B0 agrees")
        check(a["acc_routed"] == p["acc"]["e21_rule"], f"F3 {s} rule accuracy agrees")
        check(a["whole_image_returns"] == p["whole_image_returns"] == g["reasons"]["whole image"],
              f"F3 {s} whole-image count agrees")
    conds = [("Whole-image rule (E21)", lambda s: e21[s]["routed_minus_b0"], True),
             ("G4, all clauses", lambda s: g4[s]["g4_minus_b0"], False),
             ("PropTest-style check (E22)", lambda s: e22[s]["proptest_minus_b0"], True),
             ("Rule and PropTest-style", lambda s: e22[s]["both_minus_b0"], False)]
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 1.55), sharey=True, sharex=True)
    for ax, (s, sn) in zip(axes, splits):
        rows = [{"label": lab, "v": triple(fn(s))} for lab, fn, _ in conds]
        ys = list(range(len(rows)))[::-1]
        for y, r, (_, _, reg) in zip(ys, rows, conds):
            p, lo, hi = r["v"]
            ax.plot([lo, hi], [y, y], color=ACCENT, lw=1.0, solid_capstyle="butt", zorder=2)
            ax.plot([p], [y], marker="o", ms=3.6, mew=0.9, mec=ACCENT, mfc=ACCENT if reg else "white",
                    ls="none", zorder=3)
        ax.axvline(0, color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=1)
        ax.set_yticks(ys)
        ax.set_yticklabels([r["label"] for r in rows])
        ax.set_ylim(-0.6, len(rows) - 0.4)
        ax.grid(axis="x", color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        ax.set_title(f"{sn} (n = {e21[s]['n']:,})", fontsize=7.5, loc="left")
        ax.set_xlabel("Accuracy minus corrected B0, points (95% CI)")
    leg = [Line2D([0], [0], color=ACCENT, lw=1.0, marker="o", ms=3.6, mec=ACCENT, mfc=ACCENT,
                  label="Condition in a registered hypothesis"),
           Line2D([0], [0], color=ACCENT, lw=1.0, marker="o", ms=3.6, mec=ACCENT, mfc="white",
                  label="Pre-specified, descriptive")]
    fig.legend(handles=leg, loc="lower center", bbox_to_anchor=(0.55, 0.98), ncol=2, frameon=False)
    save(fig, "fig_val")


# F4 -----------------------------------------------------------------------------------------
def score(path):
    d = J(R / path)
    out = {}
    for cat in ("ordinal", "multi", "single"):
        if cat not in d["categories"]:
            continue
        c = d["categories"][cat]
        ci = json.loads(c["ci95"]) if isinstance(c["ci95"], str) else c["ci95"]
        out[cat] = triple([c["f1"]] + list(ci))
        out[cat + "_n"] = c["n"]
    return out


def fig_openref():
    systems = [
        ("Qwen3-VL-8B, direct (S1)", "e17/s1_qwen3vl/test_score.json", GREY),
        ("SAM 3, all boxes above threshold (S2)", "e17/s2_b0_all/test_score.json", GREY),
        ("SAM 3, top-1 (S2)", "e17/s2_b0_top1/test_score.json", GREY),
        ("Fixed rule over SAM 3 (S3, ordinal only)", "e17/s3_rule/test_score.json", GREY),
        ("Programs, Qwen2.5-Coder-7B (C5-L)",
         "e17/s4_programs/test_7B_depth_desc_c5l_greedy_exec_tau0.40_d34_score.json", ACCENT),
        ("Programs, DeepSeek-Coder-V2-Lite (C5-L)",
         "e17/s4_programs/test_DeepSeek-Coder-V2-Lite_depth_desc_c5l_greedy_dedoctest_exec_tau0.40_d34_score.json",
         ACCENT),
    ]
    S = {lab: score(p) for lab, p, _ in systems}
    s1, q7 = S[systems[0][0]], S[systems[4][0]]
    for cat in ("ordinal", "multi"):
        pr = J(R / f"e19/paired/7B_vs_S1_{cat}.json")
        check(abs(pr["f1_b"] - s1[cat][0]) < TOL, f"F4 S1 {cat} F1 agrees with e19 paired file")
        pe = J(R / f"e17/paired/e18_7B_d34_vs_pre_{cat}.json")
        check(abs(pe["f1_a"] - q7[cat][0]) < TOL, f"F4 C5-L 7B {cat} F1 agrees with e17 paired file")
    cats = [("ordinal", "Ordinal"), ("multi", "Multi-target"), ("single", "Single-target")]
    for lab, _, col in systems:
        if lab.startswith("Programs") or "(S1)" in lab or "(S2)" in lab:
            check(all(c in S[lab] for c, _ in cats), f"F4 {lab} scored on all three categories")
    for cat, _ in cats:
        ns = {S[lab][cat + "_n"] for lab, _, _ in systems if cat + "_n" in S[lab]}
        check(len(ns) == 1, f"F4 {cat}: all systems scored on the same n")
    fig, axes = plt.subplots(1, 3, figsize=(5.65, 0.22 * len(systems) + 0.75), sharey=True)
    ys = list(range(len(systems)))[::-1]
    for ax, (cat, cn) in zip(axes, cats):
        for y, (lab, _, col) in zip(ys, systems):
            if cat not in S[lab]:
                continue
            p, lo, hi = S[lab][cat]
            ax.plot([lo, hi], [y, y], color=col, lw=1.0, solid_capstyle="butt", zorder=2)
            ax.plot([p], [y], marker="o", ms=3.6, mew=0.9, mec=col, mfc=col, ls="none", zorder=3)
        ax.set_yticks(ys)
        ax.set_yticklabels([lab for lab, _, _ in systems])
        ax.set_ylim(-0.6, len(systems) - 0.4)
        ax.set_xlim(0, 100)
        ax.grid(axis="x", color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        ax.set_title(f"{cn} (n = {S[systems[0][0]][cat + '_n']:,})", fontsize=7.5, loc="left")
        ax.set_xlabel("F1 at IoU 0.5, % (95% CI)")
    save(fig, "fig_openref")


# T6 -----------------------------------------------------------------------------------------
def table_latency():
    rows = []
    for stack in ("legacy", "modern"):
        d = J(R / f"latency/latency_{stack}.json")
        rows.append([f"Program execution, {stack} stack", "C5-DeepSeek programs, RefCOCO testA", "1",
                     f"{d['mean_s']:.2f}", f"{d['median_s']:.2f}", f"{d['p90_s']:.2f}",
                     f"{d['peak_gpu_mib'] / 1024:.1f}", f"latency/latency_{stack}.json (n = {d['n_stats']})"])
    arch = J(R / "latency/codegen_latency_archived.json")
    for tag, d in arch.items():
        rows.append([f"Code generation, {'C5-O' if 'c5o' in tag else 'C5-L'} prompt, OpenRef test",
                     d["model"].split("/")[-1], str(d["batch_size"]), f"{d['per_program_s_mean']:.2f}",
                     f"{d['per_program_s_median']:.2f}", f"{d['per_program_s_p90']:.2f}",
                     f"{d['peak_mib'] / 1024:.1f}", f"latency/codegen_latency_archived.json (n = {d['n_programs']})"])
    b1 = J(R / "latency/codegen_b1/summary.json")
    for tag, d in b1.items():
        rows.append(["Code generation, single request", d["model"].split("/")[-1], str(d["batch_size"]),
                     f"{d['mean_s']:.2f}", f"{d['median_s']:.2f}", f"{d['p90_s']:.2f}",
                     f"{d['peak_mib'] / 1024:.1f}", f"latency/codegen_b1/summary.json (n = {d['n_timed']})"])
    for s, sn in (("refcoco", "RefCOCO val"), ("refcoco+", "RefCOCO+ val")):
        m = J(R / f"e22/tests_{s}_val_meta.json")
        rows.append([f"Property-test generation (E22), {sn}", m["model"].split("/")[-1], str(m["batch_size"]),
                     f"{m['elapsed_s_this_run'] / m['n']:.2f}", "-", "-", f"{m['peak_mib'] / 1024:.1f}",
                     f"e22/tests_{s}_val_meta.json (elapsed / n, n = {m['n']:,})"])
    for ds, dn in (("refcoco", "RefCOCO testA"), ("refcocop", "RefCOCO+ testA"), ("refcocog", "RefCOCOg test")):
        q = J(R / f"phase2a_qwen3vl/qwen3vl_{ds}_summary.json")
        rows.append([f"Qwen3-VL-8B end to end (E9), {dn}", q["checkpoint"].split("/")[-1], "1",
                     f"{q['elapsed_s'] / q['n']:.2f}", "-", "-", "-",
                     f"phase2a_qwen3vl/qwen3vl_{ds}_summary.json (job elapsed / n, includes loading)"])
    hdr = ["Component", "Model or programs", "Batch", "Mean s", "Median s", "p90 s", "Peak GB", "Source (results/)"]
    md = ["# Phase 2B latency and memory", "", "| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    md += ["", "Seconds per item on one H100 NVL shard. Generation timings are amortized over the batch. "
                "Rows marked elapsed / n divide a job's elapsed time by its item count; for E22 the field covers "
                "the last run of the job. Different rows come from different datasets and a shared GPU, so "
                "sums across rows are estimates."]
    (TAB / "phase2b_latency.md").write_text("\n".join(md) + "\n")
    esc = lambda x: x.replace("_", "\\_").replace("%", "\\%")
    tex = ["\\begin{tabular}{lllrrrrl}", "\\toprule", " & ".join(hdr[:-1] + ["Source"]) + " \\\\", "\\midrule"]
    tex += [" & ".join(esc(c) for c in r[:-1]) + " & \\texttt{" + esc(r[-1].split(" ")[0]) + "} \\\\" for r in rows]
    tex += ["\\bottomrule", "\\end{tabular}"]
    (TAB / "phase2b_latency.tex").write_text("\n".join(tex) + "\n")
    print(f"wrote phase2b_latency.md/.tex ({len(rows)} rows)")


CAPTIONS = """# Figure captions (drafts)

Generated by scripts/make_paper_figures.py from archived JSON. Captions carry no numbers;
numbers are quoted in the text from the tables.

**fig_gap.** Accuracy of C5 programs minus the corrected detector baseline B0 (the detector's top
box for the full expression), on the test splits, after the crop fix (D34). Points are differences in
accuracy at IoU 0.5; bars are 95 percent cluster-bootstrap intervals with the referent as the unit.
Open markers: 2021-22 perception stack; filled markers: 2026 stack. Programs lose to the detector
they call in every cell, and the gap is larger on the 2026 stack.
Sources: results/e18_e7/*_compare.json, cross-checked against results/e20/fallback_counterfactual*.json.

**fig_rescue.** Share of Qwen3-VL-8B's errors that the program pipeline answers correctly, C5
(specification in the prompt) minus C2 (grounding prompt), after D34. Positive values mean the
specification helps exactly where the 2026 end-to-end model fails. Paired cluster bootstrap.
Sources: results/e18_complementarity/paired_*_d34_*.json.

**fig_val.** Recovery of the programs' loss on unseen val splits with freshly generated
C5-DeepSeek programs, expressed against the corrected baseline B0 (dashed line). Filled markers:
conditions in hypotheses registered before execution (E21, E22); open markers: pre-specified
descriptive conditions. Both checks route to the same fallback, B0.
Sources: results/e21/e21_results.json, results/e21/g4full.json, results/e22/e22_results.json.

**fig_openref.** F1 at IoU 0.5 on the OpenRef test split by query category. Grey: an end-to-end
2026 VLM, the detector alone and a fixed rule over the detector; blue: generated programs. Programs
lead on multi-target queries and trail on ordinal queries, where the fixed rule is strongest. The
fixed rule is defined for ordinal queries only.
Sources: results/e17/*/test_score.json, cross-checked against results/e17/paired and results/e19/paired.
"""


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    own = {f"fig_{n}.{e}" for n in ("gap", "rescue", "val", "openref") for e in ("pdf", "png")} | {"captions.md"}
    other = {"fig_architecture.pdf", "fig_architecture.png", "caption_architecture.md",   # make_architecture_figure.py
             "fig_qualitative.pdf", "fig_qualitative.png", "qualitative_selection.json",  # make_qualitative_figure.py
             # added 2026-11-23 when this file was restored from 8bd4e50 (see the docstring note)
             "fig_components.pdf", "fig_components.png", "fig_risk_coverage.pdf", "fig_risk_coverage.png",
             "fig_no_target.pdf", "fig_no_target.png",                                  # make_paper_figures.py
             "fig_cost_accuracy.pdf", "fig_cost_accuracy.png",                          # make_cost_figure.py
             "fig_router.pdf", "fig_router.png",                                        # make_router_figure.py
             "fig_qualitative_v2.pdf", "fig_qualitative_v2.png", "qualitative_v2_selection.json",  # make_qualitative_v2.py
             "captions_phase2b_final.md",
             "fig_walkthrough_router.pdf", "fig_walkthrough_router.png",              # make_walkthrough_figure.py
             "fig_walkthrough_specguard.pdf", "fig_walkthrough_specguard.png"}
    existing = sorted(p.name for p in FIG.iterdir() if "_preview." not in p.name)   # local previews are git-ignored
    check(set(existing) <= own | other, f"unknown files in results/figures: {sorted(set(existing) - own - other)}")
    fig_gap()
    fig_rescue()
    fig_val()
    fig_openref()
    table_latency()
    (FIG / "captions.md").write_text(CAPTIONS)
    print(f"\ncross-checks passed: {len(CHECKS)}")
    for n in NOTES:
        print("note:", n)
    print(f"skipped cells: {len(SKIPPED)}")
    for s in SKIPPED:
        print("  SKIPPED", s)


if __name__ == "__main__":
    main()
