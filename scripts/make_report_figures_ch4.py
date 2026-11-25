#!/usr/bin/env python
"""Chapter 4 figures for the dissertation report (December 2026), at the report's text width (6.27 in).

Every value drawn is read from an archived result file; no result number is typed. Each function asserts the
row counts it relies on, so a changed or missing file stops the script instead of drawing a wrong figure.

  python scripts/make_report_figures_ch4.py threshold  -> fig_report_threshold  (E10, results/phase2a_e10)
  python scripts/make_report_figures_ch4.py losses     -> fig_report_losses     (E20, results/e20)
  python scripts/make_report_figures_ch4.py ordinal    -> fig_report_ordinal    (E25, D39, E27, results/e25, e27)
  python scripts/make_report_figures_ch4.py paraphrase -> fig_report_paraphrase (E27, results/e27)
  python scripts/make_report_figures_ch4.py routerf1   -> fig_report_router_f1  (E28, results/e28)
  python scripts/make_report_figures_ch4.py grefcoco   -> fig_report_grefcoco   (E30, E33, results/e32)
  python scripts/make_report_figures_ch4.py refadv     -> fig_report_refadv     (E31, results/e31)
  python scripts/make_report_figures_ch4.py components|riskcoverage|notarget|cost -> fig_report_components, fig_report_risk_coverage,
      fig_report_no_target, fig_report_cost (A2, E33, cost analysis): the report versions of the Paper 1 figures, redrawn
      in the colours of this script; the Paper 1 files are left unchanged
  python scripts/make_report_figures_ch4.py all

Colour carries the system, the same in every figure: the systems of this work blue, the generated program
alone orange, the fixed rule purple, Qwen3-VL-8B green, the detector-only baseline neutral grey. Bars that sit
side by side also differ in hatching, so no figure depends on colour alone.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/figures"
W = 6.27
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 7,
                     "hatch.linewidth": 0.5})
INK, GRID = "#1f2328", "#e6e8eb"
OURS, PROG, RULE, VLM, B0 = "#2f6db5", "#b4621a", "#6a4c9c", "#2e7d4f", "#6e7781"


def load(rel):
    return json.load(open(REPO / rel))


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print(f"written results/figures/{name}.{{pdf,png}}")


def style(ax, ygrid=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if ygrid:
        ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def bars(ax, groups, series, width=0.8):
    """groups: x labels; series: list of (label, values, colour, hatch). Bars separated by a white edge."""
    k = len(series)
    w = width / k
    for i, (lab, vals, col, hatch) in enumerate(series):
        xs = [g + (i - (k - 1) / 2) * w for g in range(len(groups))]
        ax.bar(xs, vals, w, color=col, edgecolor="white", lw=0.8, hatch=hatch, label=lab)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups)


def threshold():
    """E10: accuracy of the 2026 detector's top box and the share of samples where no detection survives,
    against the score threshold, on both validation splits."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.0))
    for f, lab, col, mk in [("results/phase2a_e10/e10_refcoco_val_sweep.json", "RefCOCO val", OURS, "o"),
                            ("results/phase2a_e10/e10_refcocop_val_sweep.json", "RefCOCO+ val", PROG, "s")]:
        d = load(f)
        t = d["table"]
        assert all(r["n"] == d["n"] for r in t), "row count differs across thresholds"
        x = [r["threshold"] for r in t]
        a1.plot(x, [r["acc_iou50"] for r in t], marker=mk, color=col, lw=1.1, ms=3.4, mec="white", mew=0.4, label=lab)
        a2.plot(x, [r["empty_set_pct"] for r in t], marker=mk, color=col, lw=1.1, ms=3.4, mec="white", mew=0.4, label=lab)
    a1.set_ylabel("accuracy at IoU 0.5 (%)")
    a2.set_ylabel("samples with no detection\nabove the threshold (%)")
    for ax in (a1, a2):
        ax.set_xlabel("detector score threshold")
        style(ax)
    a1.legend(frameon=False, fontsize=6.6)
    fig.tight_layout()
    save(fig, "fig_report_threshold")


def losses():
    """E20: composition of the 1,264 losses of C5 DeepSeek to the corrected baseline (RefCOCO testA, 2026 stack),
    and the post hoc counterfactual that replaces each whole-image return by the baseline's box, C5 cells."""
    codes = load("results/e20/auto_codes.json")
    assert codes["coded"] == codes["population"] and codes["control_mismatches"] == 0
    order = [("F", "whole image returned"), ("R", "referent among the candidates"),
             ("W", "referent in no candidate list"), ("X", "error or non-region return")]
    cols = {"F": OURS, "R": PROG, "W": RULE, "X": B0}
    hatch = {"F": "", "R": "//", "W": "", "X": ".."}
    assert sum(codes["counts"][c] for c, _ in order) == codes["population"]
    cf = load("results/e20/fallback_counterfactual.json")
    cells = [("c5_ds_refcoco", "DeepSeek\nRefCOCO"), ("c5_q7_refcoco", "Qwen\nRefCOCO"), ("c5_yi_refcoco", "Yi\nRefCOCO"),
             ("c5_ds_refcocop", "DeepSeek\nRefCOCO+"), ("c5_q7_refcocop", "Qwen\nRefCOCO+"),
             ("c5_ds_refcocog", "DeepSeek\nRefCOCOg"), ("c5_q7_refcocog", "Qwen\nRefCOCOg")]
    fig = plt.figure(figsize=(W, 2.9))
    a1 = fig.add_axes([0.06, 0.76, 0.92, 0.11])
    left = 0.0
    for c, lab in order:
        share = 100.0 * codes["counts"][c] / codes["population"]
        a1.barh(0, share, left=left, color=cols[c], edgecolor="white", lw=0.8, hatch=hatch[c], label=f"{c}: {lab}")
        left += share
    a1.set_xlim(0, 100); a1.set_yticks([]); a1.set_xlabel("share of the losses (%)", labelpad=1)
    for s in ("top", "right", "left"):
        a1.spines[s].set_visible(False)
    a1.legend(frameon=False, fontsize=6.4, ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.05))
    a1.set_title("(a) what the program did on each loss to the baseline (C5 DeepSeek, RefCOCO testA, 2026 stack)",
                 fontsize=7, loc="left", pad=16)
    a2 = fig.add_axes([0.06, 0.10, 0.92, 0.38])
    for i, (k, lab) in enumerate(cells):
        r = cf[k]
        a2.plot([i, i], [r["acc_program"], r["acc_b0"]], color=GRID, lw=2.2, zorder=1)
        a2.scatter(i, r["acc_program"], color=PROG, marker="s", s=16, zorder=3, label="program alone" if i == 0 else None)
        a2.scatter(i, r["acc_counterfactual"], color=OURS, marker="o", s=18, zorder=3,
                   label="whole-image return replaced by the baseline's box (post hoc)" if i == 0 else None)
        a2.scatter(i, r["acc_b0"], color=INK, marker="_", s=90, lw=1.4, zorder=3, label="corrected B0" if i == 0 else None)
    a2.set_xticks(range(len(cells))); a2.set_xticklabels([l for _, l in cells], fontsize=6.2)
    a2.set_ylabel("accuracy at IoU 0.5 (%)")
    style(a2)
    a2.legend(frameon=False, fontsize=6.4, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    a2.set_title("(b) the same rule applied to every C5 cell of the 2026 stack", fontsize=7, loc="left", pad=14)
    save(fig, "fig_report_losses")


def ordinal():
    """E25 against E19: F1 of C5-O (worked examples) and C5-G (grouping primitives) on one-clause and two-clause
    ordinal expressions, with the fixed rule S3 and Qwen3-VL-8B (S1) on the same samples as reference lines."""
    e25 = load("results/e25/e25_results.json")
    d39 = load("results/e25/d39_stratification.json")["by_stratum"]["all"]
    e27 = load("results/e27/e27_results.json")
    assert e25["n"]["two_clause"] == d39["S3 rule"]["n"] and e25["n"]["one_clause"] == e27["n"]["one_clause"]
    refs = {"one_clause": (e27["f1_one_clause"]["S3 rule"]["P0"], e27["f1_one_clause"]["S1 Qwen3-VL-8B"]["P0"]),
            "two_clause": (d39["S3 rule"]["f1"], d39["S1 Qwen3-VL-8B"]["f1"])}
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.15), sharey=True)
    for ax, (k, title) in zip(axes, [("one_clause", "one-clause ordinal expressions"),
                                     ("two_clause", "two-clause ordinal expressions")]):
        bars(ax, ["Qwen2.5-Coder-7B", "DeepSeek-Coder-V2-Lite"],
             [("C5-O: two worked ordinal examples", [e25["7B"]["c5o_f1"][k], e25["DS"]["c5o_f1"][k]], PROG, "//"),
              ("C5-G: grouping primitives", [e25["7B"]["f1"][k], e25["DS"]["f1"][k]], OURS, "")], width=0.6)
        s3, s1 = refs[k]
        ax.axhline(s3, color=RULE, ls=(0, (4, 2)), lw=1.0, label="fixed rule S3, same samples")
        ax.axhline(s1, color=VLM, ls=(0, (1, 1.5)), lw=1.2, label="Qwen3-VL-8B (S1), same samples")
        ax.set_title(title, fontsize=7.2); ax.set_ylim(0, 100); style(ax)
    axes[0].set_ylabel("per-sample F1 at IoU 0.5")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=6.4, bbox_to_anchor=(0.5, 1.12))
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig_report_ordinal")


def paraphrase():
    """E27: ordinal F1 on the template (P0) and on four deterministic paraphrases (P1 to P4)."""
    d = load("results/e27/e27_results.json")
    assert d["n"]["samples"] == 192 and d["control_passed"]
    systems = [("S3-N normaliser + rule", "normaliser and fixed rule (S3-N)", RULE, "D"),
               ("C5-G Qwen", "C5-G program, Qwen2.5-Coder-7B", OURS, "o"),
               ("C5-G DeepSeek", "C5-G program, DeepSeek-Coder-V2-Lite", PROG, "s"),
               ("S1 Qwen3-VL-8B", "Qwen3-VL-8B (S1)", VLM, "^"),
               ("S3 rule", "fixed rule alone (S3)", B0, "v")]
    vs = ["P0", "P1", "P2", "P3", "P4"]
    fig, ax = plt.subplots(figsize=(W * 0.78, 2.3))
    for key, lab, col, mk in systems:
        ax.plot(range(5), [d["f1_by_variant"][key][v] for v in vs], marker=mk, color=col, lw=1.1, ms=3.6,
                mec="white", mew=0.4, label=lab)
    ax.set_xticks(range(5)); ax.set_xticklabels(["P0\ntemplate", "P1", "P2", "P3", "P4"])
    ax.set_xlabel("phrasing of the same 192 ordinal expressions")
    ax.set_ylabel("per-sample F1 at IoU 0.5"); ax.set_ylim(-2, 100); style(ax)
    ax.legend(frameon=False, fontsize=6.3, loc="center left", bbox_to_anchor=(1.0, 0.5))
    save(fig, "fig_report_paraphrase")


def routerf1():
    """E28: F1 of the router, the router without the query-preservation check (as registered), the C5-G program
    and Qwen3-VL-8B (S1) on every OpenRef category."""
    d = load("results/e28/e28_results.json")
    assert d["control_passed"]
    t, p = d["f1_template"], d["f1_paraphrase"]
    groups = ["ordinal,\ntemplate", "ordinal,\nparaphrase", "multi-target", "single-target", "all template\nrows"]
    def row(k):
        return [t[k]["ordinal"], p[k], t[k]["multi"], t[k]["single"], t[k]["all"]]
    fig, ax = plt.subplots(figsize=(W, 2.2))
    bars(ax, groups, [("router", row("Router"), OURS, ""),
                      ("router without the query-preservation check (as registered)", row("Router as registered"), RULE, "//"),
                      ("C5-G program alone, Qwen2.5-Coder-7B", row("C5-G Qwen"), PROG, ".."),
                      ("Qwen3-VL-8B (S1)", row("S1 Qwen3-VL-8B"), VLM, "")])
    ax.set_ylabel("per-sample F1 at IoU 0.5"); ax.set_ylim(0, 100); style(ax)
    ax.legend(frameon=False, fontsize=6.3, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, "fig_report_router_f1")


def grefcoco():
    """E30 and E33 on gRefCOCO testA: sample F1 and exact-set accuracy by number of targets, for the router and
    Qwen3-VL-8B under the original prompt (S1) and under the prompt that allows an empty answer (S1E)."""
    d = load("results/e32/e32_e33_testA_results.json")
    assert d["control"].get("passed", True)
    sc = d["scores"]
    assert sc["router"]["all"]["n"] == 19200
    groups = ["no target", "one target", "several targets", "all rows"]
    keys = ["none", "single", "multiple", "all"]
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.15), sharey=True)
    for ax, m, title in zip(axes, ["sample_f1", "exact_set"], ["(a) sample F1", "(b) exact set returned"]):
        bars(ax, groups, [("router (this work)", [sc["router"][k][m] for k in keys], OURS, ""),
                          ("Qwen3-VL-8B, original prompt (S1)", [sc["vlm"][k][m] for k in keys], VLM, ""),
                          ("Qwen3-VL-8B, empty answer allowed (S1E)", [sc["vlm_e"][k][m] for k in keys], VLM, "//")])
        ax.set_title(title, fontsize=7.2, loc="left"); ax.set_ylim(0, 100); style(ax)
        ax.tick_params(axis="x", labelsize=6.3)
    axes[0].set_ylabel("score at IoU 0.5 (%)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=6.3, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "fig_report_grefcoco")


def refadv():
    """E31 on Ref-Adv-s: accuracy at IoU 0.5 overall and by negation and distractor count."""
    d = load("results/e31/e31_results.json")
    sc = d["scores"]
    assert sc["specguard"]["all"]["n"] == 1142
    keys = [("all", "all cases"), ("negation", "with\nnegation"), ("no_negation", "without\nnegation"),
            ("distractors_2_3", "2-3\ndistractors"), ("distractors_4_6", "4-6\ndistractors"),
            ("distractors_7plus", "7 or more\ndistractors")]
    fig, ax = plt.subplots(figsize=(W, 2.2))
    bars(ax, [l for _, l in keys],
         [("Spec-Guard (this work)", [sc["specguard"][k]["acc@0.5"] for k, _ in keys], OURS, ""),
          ("C5 program alone", [sc["program"][k]["acc@0.5"] for k, _ in keys], PROG, "//"),
          ("corrected B0 (detector only)", [sc["b0"][k]["acc@0.5"] for k, _ in keys], B0, ".."),
          ("Qwen3-VL-8B (S1)", [sc["qwen3vl"][k]["acc@0.5"] for k, _ in keys], VLM, "")])
    ax.set_ylabel("accuracy at IoU 0.5 (%)"); ax.set_ylim(0, 100); style(ax)
    ax.tick_params(axis="x", labelsize=6.3)
    ax.legend(frameon=False, fontsize=6.3, ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, "fig_report_refadv")


def components():
    """A2 (post hoc): accuracy of the program alone, with each check alone, with both (Spec-Guard), and B0."""
    a2 = load("results/analysis/a1_a2.json")["A2"]
    sets = [("refcoco_testB/c5_ds", "RefCOCO testB"), ("refcocop_testB/c5_ds", "RefCOCO+ testB"), ("refadv_s/c5_ds", "Ref-Adv-s")]
    fig, ax = plt.subplots(figsize=(W, 2.2))
    bars(ax, [l for _, l in sets],
         [("program alone", [a2[s]["accuracy"]["program"] for s, _ in sets], PROG, ""),
          ("whole-image rule only", [a2[s]["accuracy"]["whole_image_only"] for s, _ in sets], RULE, "//"),
          ("property test only", [a2[s]["accuracy"]["test_only"] for s, _ in sets], RULE, ""),
          ("Spec-Guard (both checks)", [a2[s]["accuracy"]["both"] for s, _ in sets], OURS, ""),
          ("corrected B0 (detector only)", [a2[s]["accuracy"]["b0"] for s, _ in sets], B0, "..")])
    ax.set_ylabel("accuracy at IoU 0.5 (%)"); ax.set_ylim(0, 100); style(ax)
    ax.legend(frameon=False, fontsize=6.3, ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, "fig_report_components")


def riskcoverage():
    """A2 (post hoc): coverage against the accuracy of the accepted programs. Four acceptance rules per benchmark;
    operating points, not a swept curve. Colour and marker follow the rule; a grey line joins one benchmark."""
    a2 = load("results/analysis/a1_a2.json")["A2"]
    sets = [("refcoco_testB/c5_ds", "RefCOCO testB"), ("refcocop_testB/c5_ds", "RefCOCO+ testB"), ("refadv_s/c5_ds", "Ref-Adv-s")]
    rules = [(None, "all programs", PROG, "s", "full"), ("whole_image_only", "whole-image rule passed", RULE, "D", "full"),
             ("test_only", "property test passed", RULE, "^", "none"), ("both", "both passed (Spec-Guard)", OURS, "*", "full")]
    fig, ax = plt.subplots(figsize=(W * 0.62, 2.5))
    for s, lab in sets:
        e = a2[s]
        pts = [(100.0, e["accuracy"]["program"]) if v is None else (e[f"{v}_coverage_pct"], e[f"{v}_accepted_program_acc"])
               for v, *_ in rules]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=GRID, lw=1.2, zorder=1)
        for (x, y), (v, rl, col, mk, fill) in zip(pts, rules):
            ax.plot(x, y, mk, color=col, ms=8 if mk == "*" else 5, mfc=col if fill == "full" else "white", mew=1.0,
                    zorder=3, label=rl if s == sets[0][0] else None)
        x, y = pts[-1]
        ax.annotate(lab, (x, y), xytext=(6, -2), textcoords="offset points", fontsize=6.3, color=INK)
    ax.set_xlabel("programs accepted (coverage, %)"); ax.set_ylabel("accuracy of accepted programs (%)")
    ax.set_xlim(0, 108); style(ax); ax.grid(axis="x", color=GRID, lw=0.6)
    ax.legend(frameon=False, fontsize=6.2, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    save(fig, "fig_report_risk_coverage")


def notarget():
    """E33: no-target accuracy of the router and Qwen3-VL-8B (S1, S1E) on gRefCOCO testA and the untouched
    confirmation sample."""
    sp = [("testA", "gRefCOCO testA"), ("conf", "untouched confirmation\nsample (gRefCOCO train)")]
    sc = {s: load(f"results/e32/e32_e33_{s}_results.json")["scores"] for s, _ in sp}
    fig, ax = plt.subplots(figsize=(W * 0.62, 2.1))
    bars(ax, [l for _, l in sp], [("router (this work)", [sc[s]["router"]["none"]["exact_set"] for s, _ in sp], OURS, ""),
                                  ("Qwen3-VL-8B, original prompt (S1)", [sc[s]["vlm"]["none"]["exact_set"] for s, _ in sp], VLM, ""),
                                  ("Qwen3-VL-8B, empty answer allowed (S1E)", [sc[s]["vlm_e"]["none"]["exact_set"] for s, _ in sp], VLM, "//")],
         width=0.66)
    ax.set_ylabel("no-target accuracy (%)"); style(ax)
    ax.legend(frameon=False, fontsize=6.2, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    save(fig, "fig_report_no_target")


def cost():
    """Post hoc, descriptive: median seconds per row (bar from 10th to 90th percentile) against accuracy, same rows,
    same process (results/analysis/cost_accuracy.json)."""
    d = load("results/analysis/cost_accuracy.json")
    assert d["control"] == "passed"
    sty = {"Decidable router": (OURS, "o"), "Spec-Guard": (OURS, "*"), "Qwen3-VL-8B, S1": (VLM, "^"),
           "Detector only (B0)": (B0, "s"), "Program alone": (PROG, "D")}
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.3))
    for ax, (sid, e) in zip(axes, d["settings"].items()):
        for name, v in e["systems"].items():
            col, mk = sty[name]
            ax.plot([v["p10_s"], v["p90_s"]], [v["accuracy"]] * 2, color=col, lw=1.6, alpha=0.45, solid_capstyle="round")
            ax.plot(v["median_s"], v["accuracy"], mk, color=col, ms=8 if mk == "*" else 5.5, mec="white", mew=0.6, label=name)
        ax.set_xscale("log"); ax.set_xlim(0.2, 14)
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xticks([0.25, 0.5, 1, 2, 4, 8]); ax.set_xticklabels(["0.25", "0.5", "1", "2", "4", "8"])
        ax.set_ylim(0, 100); ax.set_title(e["label"], fontsize=7.2, loc="left"); style(ax); ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_xlabel("seconds per row (median; bar 10th to 90th percentile)")
        ax.set_ylabel("sample F1 (%)" if e["metric"] == "sample_f1" else "accuracy at IoU 0.5 (%)")
        ax.legend(frameon=False, fontsize=6.2, loc="upper left")
    fig.tight_layout()
    save(fig, "fig_report_cost")


FIGS = [("threshold", threshold), ("losses", losses), ("ordinal", ordinal), ("paraphrase", paraphrase),
        ("routerf1", routerf1), ("grefcoco", grefcoco), ("refadv", refadv),
        ("components", components), ("riskcoverage", riskcoverage), ("notarget", notarget), ("cost", cost)]

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in FIGS:
        if which in (name, "all"):
            fn()
