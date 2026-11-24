#!/usr/bin/env python
"""Figures for the dissertation report (December 2026), drawn at the report's text width (6.27 in, A4, 1 in margins).

  python scripts/make_report_figures.py router         -> results/figures/fig_report_router.{pdf,png}
  python scripts/make_report_figures.py ladder         -> results/figures/fig_report_ladder.{pdf,png}
  python scripts/make_report_figures.py findargs       -> results/figures/fig_report_findargs.{pdf,png}
  python scripts/make_report_figures.py depth          -> results/figures/fig_report_depth.{pdf,png} (reads results/e35)
  python scripts/make_report_figures.py all

router is a schematic: it reads no data and carries no result number; its content follows docs/experiments.md
(E28 and amendment 1). The architecture figure of the report is the student's own drawing, not this script.

ladder reads results/e18_e7/*_compare.json (post-D34 accuracies, E18) only; no number is typed. Control: every
cell drawn is read from a file, the corrected B0 of each split is identical across the cells of that split, and
the two legacy cells without a post-D34 record (D34) are reported as absent, not drawn.
"""
import glob
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/figures"
W = 6.27
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 7})

INK, MUTED, RULE, PAPER = "#1f2328", "#57606a", "#c9ced6", "#ffffff"
# panel header colours (validated categorical steps, used for fills only, never for text)
HEAD = {"in": "#2f6db5", "spec": "#2e7d4f", "gen": "#b4621a", "prog": "#24324a", "chk": "#2e7d4f",
        "exe": "#6a4c9c", "api": "#2f6db5", "eval": "#6a4c9c"}
FILL = {"in": "#eef4fb", "spec": "#eef7f1", "gen": "#fdf3ea", "prog": "#f3f5f8", "chk": "#eef7f1",
        "exe": "#f4f0fa", "api": "#eef4fb", "eval": "#f4f0fa"}


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print(f"written results/figures/{name}.{{pdf,png}}")


def panel(ax, x, y, w, h, key, title, lines, mono=False, size=6.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012", fc=FILL[key], ec=RULE, lw=0.6))
    hh = 0.052
    ax.add_patch(FancyBboxPatch((x, y + h - hh), w, hh, boxstyle="round,pad=0,rounding_size=0.012", fc=HEAD[key], ec=HEAD[key], lw=0))
    ax.text(x + 0.012, y + h - hh / 2, title, color="white", fontsize=7.4, fontweight="bold", va="center", ha="left")
    ty = y + h - hh - 0.022
    for ln in lines:
        if ln == "":
            ty -= 0.018
            continue
        bold = ln.startswith("**")
        txt = ln.replace("**", "")
        ax.text(x + 0.014, ty, txt, color=INK if bold else MUTED, fontsize=size, va="top", ha="left",
                fontweight="bold" if bold else "normal", family="DejaVu Sans Mono" if mono and not bold else "DejaVu Sans")
        ty -= 0.031 if not mono else 0.031
    return ty


def arrow(ax, x0, y0, x1, y1, ls="-"):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.9, ls=ls, shrinkA=0, shrinkB=0, mutation_scale=7))


def band(ax, y, text):
    ax.add_patch(FancyBboxPatch((0.0, y), 1.0, 0.045, boxstyle="round,pad=0,rounding_size=0.01", fc="#24324a", ec="none"))
    ax.text(0.5, y + 0.0225, text, color="white", fontsize=8, fontweight="bold", ha="center", va="center")


def router():
    fig = plt.figure(figsize=(W, 1.75))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    def box(x, y, w, h, title, sub, key="prog", emph=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.03",
                                    fc=FILL[key], ec=HEAD[key] if emph else RULE, lw=1.2 if emph else 0.6))
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=7.6, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=6.6, color=MUTED)

    y, h = 0.42, 0.42
    box(0.0, y, 0.15, h, "Query", "image and text", "in")
    box(0.19, y, 0.17, h, "Normaliser", "one line, fixed format", "gen")
    box(0.40, y, 0.19, h, "Decidable check", "parses, clauses stated", "chk", emph=True)
    box(0.635, 0.62, 0.17, 0.30, "Route T", "template, no LLM", "chk")
    box(0.635, 0.16, 0.17, 0.30, "Route P", "C5-G program", "gen")
    box(0.85, y, 0.15, h, "Answer", "set of boxes", "eval")
    arrow(ax, 0.152, y + h / 2, 0.188, y + h / 2)
    arrow(ax, 0.362, y + h / 2, 0.398, y + h / 2)
    arrow(ax, 0.592, y + h * 0.75, 0.633, 0.77)
    arrow(ax, 0.592, y + h * 0.25, 0.633, 0.31)
    ax.text(0.612, 0.86, "yes", fontsize=6.4, color=MUTED, ha="center")
    ax.text(0.612, 0.18, "no", fontsize=6.4, color=MUTED, ha="center")
    arrow(ax, 0.807, 0.77, 0.848, y + h * 0.75)
    arrow(ax, 0.807, 0.31, 0.848, y + h * 0.25)
    ax.text(0.0, 0.07, "Example:  \"the third cup from the left\"   ->   from left {third} cup   ->   route T",
            fontsize=6.6, color=INK, family="DejaVu Sans Mono", ha="left", va="center")
    save(fig, "fig_report_router")


def ladder():
    conds = ["c1", "c2", "c3", "c4", "c5"]
    gens = [("q7", "Qwen2.5-Coder-7B", "o", "#2f6db5"), ("ds", "DeepSeek-Coder-V2-Lite", "s", "#b4621a"),
            ("yi", "Yi-Coder-9B", "^", "#2e7d4f")]
    splits = [("refcoco", "RefCOCO testA"), ("refcocop", "RefCOCO+ testA"), ("refcocog", "RefCOCOg test")]
    stacks = [("legacy_", "2021-22 stack"), ("", "2026 stack")]
    fig, axes = plt.subplots(2, 3, figsize=(W, 3.6), sharex=True, sharey=True)
    absent = []
    for i, (pre, sname) in enumerate(stacks):
        for j, (sp, spname) in enumerate(splits):
            ax = axes[i, j]
            b0 = set()
            for g, gname, mk, col in gens:
                xs, ys = [], []
                for k, c in enumerate(conds):
                    f = REPO / f"results/e18_e7/{pre}{c}_{g}_{sp}_compare.json"
                    if f.exists():
                        d = json.load(open(f))
                        xs.append(k); ys.append(d["acc_post"]); b0.add(round(d["acc_corrected_b0"], 6))
                    elif not (g == "yi" and sp == "refcocog") and not (pre == "" and g == "yi") and not (sp == "refcocog" and c in ("c1", "c3")):
                        absent.append(f.name)
                if xs:
                    ax.plot(xs, ys, marker=mk, color=col, lw=1.1, ms=3.6, label=gname, mec="white", mew=0.4)
            assert len(b0) == 1, f"corrected B0 differs within {pre}{sp}: {b0}"
            ax.axhline(b0.pop(), color=INK, ls=(0, (4, 2)), lw=0.9)
            ax.set_xticks(range(5)); ax.set_xticklabels([c.upper() for c in conds])
            ax.grid(axis="y", color="#e6e8eb", lw=0.6); ax.set_axisbelow(True)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            if i == 0:
                ax.set_title(spname, fontsize=7.4)
            if j == 0:
                ax.set_ylabel(f"{sname}\naccuracy at IoU 0.5 (%)", fontsize=7)
    h, l = axes[0, 0].get_legend_handles_labels()
    h.append(plt.Line2D([], [], color=INK, ls=(0, (4, 2)), lw=0.9)); l.append("corrected B0 (detector only)")
    fig.legend(h, l, loc="upper center", ncol=4, frameon=False, fontsize=6.6, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    print("cells without a post-D34 record (not drawn):", absent)
    save(fig, "fig_report_ladder")


def depth():
    src = REPO / "results/e35/e35_depth_gt.json"
    assert src.exists(), "run E35 first (scripts/run_e35.sh)"
    S = json.load(open(src))["summary"]
    assert S.get("control") == "passed", "E35 control did not pass"
    models = [("midas", "MiDaS DPT (2021-22 stack)"), ("dav2", "Depth Anything V2 (2026 stack)")]
    conds = [("crop", "sign as implemented"), ("crop_flip", "sign flipped")]
    cols = {"crop": "#2f6db5", "crop_flip": "#b4621a"}
    fig, ax = plt.subplots(figsize=(W * 0.62, 2.3))
    width = 0.34
    for i, (m, mname) in enumerate(models):
        for k, (c, cname) in enumerate(conds):
            p, lo, hi = S["models"][m][c]
            x = i + (k - 0.5) * width
            ax.bar(x, p, width * 0.92, color=cols[c], label=cname if i == 0 else None)
            ax.errorbar(x, p, yerr=[[p - lo], [hi - p]], color=INK, lw=0.8, capsize=2)
    ax.axhline(S["chance"][0], color=INK, ls=(0, (4, 2)), lw=0.9, label="chance (mean 1/n)")
    ax.set_xticks(range(len(models))); ax.set_xticklabels([n for _, n in models])
    ax.set_ylabel("correct choice of nearest or\nfarthest box (%)", fontsize=7)
    ax.set_ylim(0, 100)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e6e8eb", lw=0.6); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=6.6, loc="upper right")
    save(fig, "fig_report_depth")


def findargs():
    """What reaches the detector: share of find() arguments that are a single word, full splits (Phase 1 programs,
    results/phase2a_argstats/find_argument_stats.json). Static measurement of program text; no execution."""
    rows = json.load(open(REPO / "results/phase2a_argstats/find_argument_stats.json"))
    gens = [("7B", "Qwen2.5-Coder-7B", "o", "#2f6db5"), ("DeepSeek-Coder-V2-Lite", "DeepSeek-Coder-V2-Lite", "s", "#b4621a"),
            ("Yi-Coder-9B-Chat", "Yi-Coder-9B", "^", "#2e7d4f")]
    splits = [("refcoco", "RefCOCO testA"), ("refcoco+", "RefCOCO+ testA"), ("refcocog", "RefCOCOg test")]
    conds = ["C1", "C2", "C3", "C4", "C5"]
    fig, axes = plt.subplots(1, 3, figsize=(W, 2.1), sharey=True)
    for ax, (sp, spname) in zip(axes, splits):
        for g, gname, mk, col in gens:
            pts = sorted((conds.index(r["condition"]), r["single_word_pct"]) for r in rows
                         if r["dataset"] == sp and r["generator"] == g)
            assert len({c for c, _ in pts}) == len(pts), "duplicate cell"
            if pts:
                ax.plot([c for c, _ in pts], [v for _, v in pts], marker=mk, color=col, lw=1.1, ms=3.6,
                        label=gname, mec="white", mew=0.4)
        ax.set_title(spname, fontsize=7.4); ax.set_xticks(range(5)); ax.set_xticklabels(conds)
        ax.set_ylim(0, 100); ax.grid(axis="y", color="#e6e8eb", lw=0.6); ax.set_axisbelow(True)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
    axes[0].set_ylabel("find() arguments that are\na single word (%)", fontsize=7)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=6.6, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "fig_report_findargs")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in [("router", router), ("ladder", ladder), ("depth", depth), ("findargs", findargs)]:
        if which in (name, "all"):
            fn()
