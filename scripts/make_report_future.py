#!/usr/bin/env python
"""Chapter 5 figure: the future-work plan as three tracks with their entry conditions.

A schematic, not a result: it carries no measured number. The items and their order follow
docs (roadmap Phase 4, Phase 2B final handover, open items) and Chapter 5 of the report.

  python scripts/make_report_future.py  -> results/figures/fig_report_future.{pdf,png}
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42})
INK, MUTED, LINE = "#1f2328", "#57606a", "#8c959f"
OURS, PROG, RULE = "#2f6db5", "#b4621a", "#6a4c9c"
TINT = {OURS: "#e8f0fa", PROG: "#f8ede3", RULE: "#efeaf6"}

W, H = 6.27, 3.75
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(7, 70)
ax.axis("off")


def box(x, y, w, h, title, items, color, gate=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc=TINT[color], ec=color, lw=1.1))
    ax.text(x + 1.2, y + h - 2.2, title, fontsize=7.9, fontweight="bold", color=INK, va="top")
    ty = y + h - 7.0
    for it in items:
        ax.text(x + 1.6, ty, "•", fontsize=7.4, color=color, va="top")
        ax.text(x + 3.6, ty, it, fontsize=7.0, color=INK, va="top", linespacing=1.15)
        ty -= 1.95 * (it.count("\n") + 1) + 2.2
    if gate:
        ax.add_patch(FancyBboxPatch((x, y - 9.2), w, 6.0, boxstyle="round,pad=0.3,rounding_size=1.0",
                                    fc="white", ec=LINE, lw=0.8, ls=(0, (3, 2))))
        ax.text(x + w / 2, y - 6.2, gate, fontsize=6.6, color=MUTED, ha="center", va="center",
                linespacing=1.1)


def arrow(x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=9,
                                 color=LINE, lw=1.0))


box(1, 18, 31, 50, "Open questions, images",
    ["calibrated rejection with a\nstated risk bound",
     "scope routing (G3), never\nimplemented",
     "one perception model swapped\nat a time",
     "independent second coder\nfor the error taxonomy",
     "full guard on RefCOCOg;\nlarger depth evaluation",
     "learned router over\nricher signals",
     "a 2026 code generator; a second\nend-to-end comparator"], OURS,
    gate="each registered before its job,\nconfirmed on untouched data")
box(35.5, 18, 31, 50, "Video and surveillance",
    ["same API and checks on\nshort video",
     "keyframe sampling and one\ntemporal primitive",
     "SAM 3 video mode for\ntracking",
     "G1 and G2 for video\nreturn types",
     "NExT-QA and SurveillanceVQA\nsubsets, ~200 verified items",
     "baselines: frame-sampled\nQwen3-VL-8B, no guard",
     "keyframe budget 4 / 8 / 16"], PROG,
    gate="entry: licence cleared and\nethics paragraph recorded")
box(70, 18, 29, 50, "Deployment, parallel track",
    ["fix a memory and latency\nbudget first",
     "smallest or quantised\ncomponents that meet it",
     "accuracy, latency and peak\nmemory from one run",
     "loss in accuracy measured,\nnot estimated"], RULE,
    gate="entry: budget stated before\nany component is chosen")
arrow(32.6, 45, 35.2, 45)

out = REPO / "results/figures"
for ext in ("pdf", "png"):
    fig.savefig(out / f"fig_report_future.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03)
print("written results/figures/fig_report_future.{pdf,png}")
