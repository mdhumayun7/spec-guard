#!/usr/bin/env python
"""Paper 1 figures, generated from archived JSON only (no typed numbers):
  results/analysis/a1_a2.json                 -> fig_components.pdf, fig_risk_coverage.pdf
  results/e32/e32_e33_{testA,conf}_results.json -> fig_no_target.pdf
Writes results/figures/*.pdf and .png. Categorical palette in fixed order (blue, orange, aqua, yellow, magenta)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/figures"
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
INK, MUTED, GRID = "#1a1a19", "#6b6a63", "#e6e5e0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def components(a2):
    settings = [("refcoco_testB/c5_ds", "RefCOCO testB"), ("refcocop_testB/c5_ds", "RefCOCO+ testB"), ("refadv_s/c5_ds", "Ref-Adv-s")]
    variants = [("program", "Program alone"), ("whole_image_only", "Whole-image rule"), ("test_only", "Property test"),
                ("both", "Spec-Guard (both)"), ("b0", "Detector only (B0)")]
    fig, ax = plt.subplots(figsize=(6.6, 2.8))
    w = 0.16
    for j, (k, lab) in enumerate(variants):
        xs = [i + (j - 2) * w for i in range(len(settings))]
        ys = [a2[s]["accuracy"][k] for s, _ in settings]
        ax.bar(xs, ys, w * 0.9, color=PAL[j], label=lab)
    ax.set_xticks(range(len(settings)), [n for _, n in settings])
    ax.set_ylabel("Accuracy at IoU 0.5 (%)")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=3, fontsize=8, loc="upper right", bbox_to_anchor=(1.0, 1.25))
    save(fig, "fig_components")


def risk_coverage(a2):
    settings = [("refcoco_testB/c5_ds", "RefCOCO testB"), ("refcocop_testB/c5_ds", "RefCOCO+ testB"), ("refadv_s/c5_ds", "Ref-Adv-s")]
    fig, ax = plt.subplots(figsize=(4.2, 3.0))
    for j, (s, lab) in enumerate(settings):
        e = a2[s]
        pts = [(100.0, e["accuracy"]["program"])] + [(e[f"{v}_coverage_pct"], e[f"{v}_accepted_program_acc"])
                                                     for v in ("whole_image_only", "test_only", "both")]
        pts.sort()
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "-o", color=PAL[j], lw=2, ms=5, label=lab, mec="white", mew=1)
    ax.set_xlabel("Programs accepted by the checks (coverage, %)")
    ax.set_ylabel("Accuracy of accepted programs (%)")
    ax.set_xlim(0, 105); ax.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8)
    save(fig, "fig_risk_coverage")


def no_target():
    splits = [("testA", "gRefCOCO testA"), ("conf", "Confirmation sample")]
    systems = [("router", "Decidable router"), ("vlm", "Qwen3-VL-8B, S1"), ("vlm_e", "Qwen3-VL-8B, S1E")]
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    w = 0.25
    for j, (k, lab) in enumerate(systems):
        ys = [json.load(open(REPO / f"results/e32/e32_e33_{s}_results.json"))["scores"][k]["none"]["exact_set"] for s, _ in splits]
        ax.bar([i + (j - 1) * w for i in range(len(splits))], ys, w * 0.9, color=PAL[j], label=lab)
    ax.set_xticks(range(len(splits)), [n for _, n in splits])
    ax.set_ylabel("No-target accuracy (%)")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8)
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
