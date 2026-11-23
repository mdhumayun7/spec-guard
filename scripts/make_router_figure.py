#!/usr/bin/env python
"""Schematic of the decidable router (fig_router), the second half of the study overview.

fig_architecture (scripts/make_architecture_figure.py) shows the visual-program pipeline and Spec-Guard
as studied in Phase 1 to E24. This figure shows the system added in E28 and evaluated in E29, E30, E32
and E33: a normaliser writes the query in a specified format; a decidable check (the E17 parser and
the E28 amendment-1 query-preservation check) sends the row to a template program written by code
(route T) or to a generated C5-G program (route P); the answer is a set of boxes that may be empty.
Names follow docs/experiments.md (E28 registration and amendment 1, E30, E33). Schematic only: no
result numbers. The example line is illustrative.
Output: results/figures/fig_router.{pdf,png}.
Usage: python scripts/make_router_figure.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FIG = REPO / "results" / "figures"
INK, MUTED = "#0b0b0b", "#52514e"
EDGE, FILL = "#b9b7b0", "#f4f3f0"
ACCENT, ACCENT_FILL = "#2a78d6", "#eef5fd"
SANS, MONO = "DejaVu Sans", "DejaVu Sans Mono"
plt.rcParams.update({"font.family": SANS, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


def box(ax, x, y, w, h, title, body, accent=False, mono_line=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.04",
                                fc=ACCENT_FILL if accent else FILL, ec=ACCENT if accent else EDGE,
                                lw=1.2 if accent else 0.8, zorder=2))
    ax.text(x + 0.06, y + h - 0.07, title, fontsize=6.6, fontweight="bold", color=ACCENT if accent else INK,
            va="top", zorder=5)
    ax.text(x + 0.06, y + h - 0.27, body, fontsize=6.0, color=MUTED, va="top", linespacing=1.35, zorder=5)
    if mono_line:
        ax.text(x + 0.06, y + 0.08, mono_line, fontsize=5.8, family=MONO, color=INK, va="bottom", zorder=5)


def arrow(ax, a, b, label=None, rad=0.0, lx=0, ly=0.04):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, lw=0.9, color=MUTED,
                                 connectionstyle=f"arc3,rad={rad}", zorder=3))
    if label:
        ax.text((a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly, label, fontsize=6.0, color=MUTED, style="italic",
                ha="center", va="bottom", zorder=5)


def main():
    # the drawing is laid out on a 6.9 x 2.7 grid and printed at the ACL text width (6.3 in), axes filling the figure
    k = 6.3 / 6.9
    fig = plt.figure(figsize=(6.9 * k, 2.7 * k))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.03, 6.93); ax.set_ylim(-0.03, 2.73); ax.axis("off")

    box(ax, 0.0, 1.0, 1.15, 1.65, "Image and query",
        "OpenRef (ordinal,\nmulti-target, single-\ntarget); gRefCOCO\n(none, one or several\ntargets)",
        mono_line='"the third cup\n from the left"')
    box(ax, 1.35, 1.0, 1.25, 1.65, "Normaliser",
        "Qwen2.5-Coder-7B,\ngreedy, frozen E27\nprompt; writes the\nquery as one line in\na specified format",
        mono_line="from left {third} cup")
    box(ax, 2.8, 1.0, 1.35, 1.65, "Decidable route",
        "T if the E17 parser\nreads the line and\nevery clause is stated\nin the query (query\npreservation); else P.\nNo label or answer\nis used.", accent=True)
    box(ax, 4.4, 1.78, 1.15, 0.87, "Route T",
        "template program\nwritten by code from\nthe parsed line; no\nlanguage model")
    box(ax, 4.4, 1.0, 1.15, 0.68, "Route P",
        "C5-G program written\nby Qwen2.5-Coder-7B")
    box(ax, 5.75, 1.0, 1.15, 1.65, "Executor, answer",
        "ImagePatch API on\nSAM 3 with grouping\nprimitives; the answer\nis a set of boxes,\nempty when nothing\nmatches")
    box(ax, 1.35, 0.05, 5.55, 0.65, "Comparators on the same rows, same scorer",
        "Qwen3-VL-8B with prompt S1 (original) and S1E (S1 plus one sentence\nthat allows an empty answer); sample F1, exact set, no-target accuracy")

    arrow(ax, (1.15, 2.05), (1.35, 2.05))
    arrow(ax, (2.6, 2.05), (2.8, 2.05))
    arrow(ax, (4.15, 2.25), (4.4, 2.25), "T")
    arrow(ax, (4.15, 1.6), (4.4, 1.4), "P", lx=0.0, ly=-0.16)
    arrow(ax, (5.55, 2.25), (5.75, 2.25))
    arrow(ax, (5.55, 1.4), (5.75, 1.4))
    arrow(ax, (0.575, 1.0), (1.35, 0.375), rad=0.25)
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_router.{ext}", dpi=300, bbox_inches=None)
    print("written results/figures/fig_router.{pdf,png}")


if __name__ == "__main__":
    main()
