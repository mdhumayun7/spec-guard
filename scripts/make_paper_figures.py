#!/usr/bin/env python
"""Paper 1 figures, generated from archived JSON only (no typed numbers):
  results/analysis/a1_a2.json                 -> fig_components.pdf, fig_risk_coverage.pdf
  results/e32/e32_e33_{testA,conf}_results.json -> fig_no_target.pdf
Writes results/figures/*.pdf and .png. Categorical palette in fixed order (blue, orange, aqua, yellow, magenta),
validated for colour-vision deficiency (dataviz validate_palette.js: all checks pass; identity is also carried by
legends and marker shapes). Sizes are the printed sizes: one ACL column (3.2 in) or the text width (6.3 in); text
7 to 8 pt; TrueType fonts (pdf.fonttype 42), never Type 3.
Revised 2026-11-23 after the figure audit: font embedding; printed sizes; components labelled "only" where a
single check is applied; risk-coverage drawn as operating points with a marker per acceptance rule instead of a
line (the four points are different rules, not a threshold sweep)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/figures"
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
INK, MUTED, GRID = "#1a1a19", "#6b6a63", "#e6e5e0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def components(a2):
    settings = [("refcoco_testB/c5_ds", "RefCOCO testB"), ("refcocop_testB/c5_ds", "RefCOCO+ testB"), ("refadv_s/c5_ds", "Ref-Adv-s")]
    variants = [("program", "Program alone"), ("whole_image_only", "Whole-image rule only"), ("test_only", "Property test only"),
                ("both", "Spec-Guard (both checks)"), ("b0", "Detector only (B0)")]
    fig, ax = plt.subplots(figsize=(6.3, 2.4))
    w = 0.16
    for j, (k, lab) in enumerate(variants):
        xs = [i + (j - 2) * w for i in range(len(settings))]
        ys = [a2[s]["accuracy"][k] for s, _ in settings]
        ax.bar(xs, ys, w * 0.9, color=PAL[j], label=lab)
    ax.set_xticks(range(len(settings)), [n for _, n in settings])
    ax.set_ylabel("Accuracy at IoU 0.5 (%)")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=3, fontsize=7.5, loc="upper right", bbox_to_anchor=(1.0, 1.28))
    save(fig, "fig_components")


def risk_coverage(a2):
    """operating points, not a curve: colour = benchmark, marker = which programs are accepted"""
    from matplotlib.lines import Line2D
    settings = [("refcoco_testB/c5_ds", "RefCOCO testB"), ("refcocop_testB/c5_ds", "RefCOCO+ testB"), ("refadv_s/c5_ds", "Ref-Adv-s")]
    rules = [(None, "o", "all programs"), ("whole_image_only", "s", "whole-image rule passed"),
             ("test_only", "^", "property test passed"), ("both", "*", "both passed (Spec-Guard)")]
    fig, ax = plt.subplots(figsize=(3.2, 2.7))
    for j, (s_, lab) in enumerate(settings):
        e = a2[s_]
        for v, mk, _ in rules:
            x, y = (100.0, e["accuracy"]["program"]) if v is None else (e[f"{v}_coverage_pct"], e[f"{v}_accepted_program_acc"])
            ax.plot(x, y, mk, color=PAL[j], ms=8 if mk == "*" else 5.5, mec="white", mew=0.8, zorder=3)
    ax.set_xlabel("Programs accepted (coverage, %)")
    ax.set_ylabel("Accuracy of accepted programs (%)")
    ax.set_xlim(0, 105); ax.grid(True, color=GRID); ax.set_axisbelow(True)
    h1 = [Line2D([], [], ls="", marker="o", color=PAL[j], ms=5.5, label=lab) for j, (_, lab) in enumerate(settings)]
    h2 = [Line2D([], [], ls="", marker=mk, color=MUTED, ms=8 if mk == "*" else 5.5, label=lab) for _, mk, lab in rules]
    l1 = ax.legend(handles=h1, frameon=False, fontsize=6.5, loc="upper right", title="benchmark", title_fontsize=6.5)
    ax.add_artist(l1)
    ax.legend(handles=h2, frameon=False, fontsize=6.5, loc="center", bbox_to_anchor=(0.47, 0.26), title="accepted", title_fontsize=6.5)
    save(fig, "fig_risk_coverage")


def no_target():
    splits = [("testA", "gRefCOCO testA"), ("conf", "gRefCOCO train sample\n(untouched)")]
    systems = [("router", "Decidable router"), ("vlm", "Qwen3-VL-8B, S1"), ("vlm_e", "Qwen3-VL-8B, S1E")]
    fig, ax = plt.subplots(figsize=(3.2, 2.3))
    w = 0.25
    for j, (k, lab) in enumerate(systems):
        ys = [json.load(open(REPO / f"results/e32/e32_e33_{s}_results.json"))["scores"][k]["none"]["exact_set"] for s, _ in splits]
        ax.bar([i + (j - 1) * w for i in range(len(splits))], ys, w * 0.9, color=PAL[j], label=lab)
    ax.set_xticks(range(len(splits)), [n for _, n in splits])
    ax.set_ylabel("No-target accuracy (%)")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7)
    save(fig, "fig_no_target")


def main():
    a2 = json.load(open(REPO / "results/analysis/a1_a2.json"))["A2"]
    components(a2)
    risk_coverage(a2)
    if (REPO / "results/e32/e32_e33_testA_results.json").exists():
        no_target()
    print("written", sorted(p.name for p in OUT.glob("*")))


if __name__ == "__main__":
    main()
