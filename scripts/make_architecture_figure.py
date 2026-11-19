#!/usr/bin/env python
"""Study-overview figure for Paper 1 (fig_architecture).

Shows the whole study: inputs, the visual-program pipeline under study (generators, prompt conditions
C1 to C5, one ImagePatch API over two perception stacks), Spec-Guard verification, the answer, the
baselines run on the same samples, and the evaluation. Schematic only: no result numbers. Names follow
the project record (C1 to C5: PROJECT_HANDOVER and PROJECT_STATE; legacy stack D9, D11; modern stack
D25, D26; G1, G2, G4 evaluated, G3 not drawn). Program text and thumbnails are illustrative.
Output: results/figures/fig_architecture.{pdf,png} and caption_architecture.md.
Usage: python scripts/make_architecture_figure.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
FIG = REPO / "results" / "figures"

INK, MUTED, FAINT = "#0b0b0b", "#52514e", "#8a8984"
EDGE, FILL, PAPER = "#b9b7b0", "#f4f3f0", "#ffffff"
ACCENT, ACCENT_FILL, ACCENT_BAND = "#2a78d6", "#eef5fd", "#d6e7fa"
EDITOR = "#3b3a37"
SANS, MONO = "DejaVu Sans", "DejaVu Sans Mono"
W, H = 6.9, 3.6

plt.rcParams.update({"font.family": SANS, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


def rbox(ax, x, y, w, h, fc=FILL, ec=EDGE, lw=0.8, dashed=False, r=0.05, z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                ls=(0, (3, 2)) if dashed else "-", zorder=z))


def text(ax, x, y, s, size=5.6, color=MUTED, weight="normal", family=SANS, ha="left", va="top", style="normal", z=5):
    ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, family=family, ha=ha, va=va, style=style,
            zorder=z, linespacing=1.3)


def title(ax, x, y, s, color=INK):
    text(ax, x, y, s, size=6.6, color=color, weight="bold")


def arrow(ax, p, q, color=MUTED, dashed=False, rad=0.0, lw=0.8, z=1):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6.5, lw=lw, color=color,
                                 ls=(0, (3, 2)) if dashed else "-", connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=0, shrinkB=0, zorder=z))


def chip(ax, x, y, w, h, s, fc=PAPER, ec=EDGE, color=INK, size=5.3, bold_prefix=None, pcolor=None):
    rbox(ax, x, y, w, h, fc=fc, ec=ec, lw=0.6, r=0.03, z=3)
    if bold_prefix:
        text(ax, x + 0.05, y + h / 2, bold_prefix, size=size, color=pcolor or color, weight="bold", va="center")
        text(ax, x + 0.05 + 0.2, y + h / 2, s, size=size, color=color, va="center")
    else:
        text(ax, x + 0.05, y + h / 2, s, size=size, color=color, va="center")


def thumbnail(ax, x, y, w, h, box_left=False, whole=False):
    rbox(ax, x, y, w, h, fc="#e9e8e4", ec=ACCENT if whole else EDGE, lw=1.5 if whole else 0.6, r=0.03, z=3)
    ax.add_patch(Rectangle((x, y), w, h * 0.32, fc="#dddbd5", ec="none", zorder=3))
    k = min(1.0, h / 0.4)
    for cx, s in ((0.30, 1.0 * k), (0.66, 0.9 * k)):
        px = x + w * cx
        ax.add_patch(FancyBboxPatch((px - 0.05 * s, y + h * 0.18), 0.10 * s, 0.17 * s,
                                    boxstyle="round,pad=0,rounding_size=0.025", fc="#9c9a94", ec="none", zorder=4))
        ax.add_patch(Circle((px, y + h * 0.18 + 0.17 * s + 0.045 * s), 0.04 * s, fc="#9c9a94", ec="none", zorder=4))
        if box_left and cx < 0.5:
            ax.add_patch(Rectangle((px - 0.085 * k, y + h * 0.12), 0.17 * k, 0.33 * k, fc="none", ec=INK, lw=0.9,
                                   zorder=5))


def stage(ax, x0, x1, num, label, color=MUTED):
    y = H - 0.12
    ax.add_patch(Circle((x0 + 0.08, y), 0.065, fc=color, ec="none", zorder=5))
    text(ax, x0 + 0.08, y, str(num), size=5.6, color=PAPER, weight="bold", ha="center", va="center_baseline", z=6)
    text(ax, x0 + 0.19, y, label, size=6.6, color=color, weight="bold", va="center_baseline")
    ax.plot([x0, x1], [y - 0.12, y - 0.12], color=EDGE, lw=0.6, zorder=1)


CAPTION = """**fig_architecture.** Overview of the study. (1) Referring expressions from RefCOCO, RefCOCO+ and
RefCOCOg, and compositional queries from OpenRef. (2) The system under study: an open code model writes a
program under one of five prompt conditions (C2 to C4 each add to the previous one; C5 replaces one C4
guideline so that the descriptive phrase reaches find()); the program runs on one ImagePatch API backed by
either the 2021-22 or the 2026 perception stack. (3) Spec-Guard checks the result (G1 contract, G2 query
preservation, G4 whole image, error or non-patch) and routes a flagged sample to the detector baseline
B0; the Output panel traces one such sample. (4) Every system, including the baselines run on the same
samples, is scored by one scorer; intervals are cluster-bootstrap by referent and hypotheses are
registered before each run. Program text and thumbnails are illustrative; G3 was not evaluated.
"""


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    A = (0.00, 1.18)
    B1, B2 = (1.33, 1.42), (2.90, 1.52)     # code generator, program
    Bx, Bw = 1.33, 2.90 + 1.52 - 1.33       # executor spans both
    C = (4.57, 1.10)
    D = (5.82, 1.08)
    r1, h1 = 1.78, 1.52
    r2, h2 = 0.24, 1.38
    top1 = r1 + h1

    stage(ax, A[0], A[0] + A[1], 1, "Inputs")
    stage(ax, Bx, Bx + Bw, 2, "System under study: visual programs")
    stage(ax, C[0], C[0] + C[1], 3, "Verification", color=ACCENT)
    stage(ax, D[0], D[0] + D[1], 4, "Evaluation")

    # 1 inputs
    rbox(ax, A[0], r1, A[1], h1)
    title(ax, A[0] + 0.07, top1 - 0.06, "Image and query")
    thumbnail(ax, A[0] + 0.07, r1 + 0.62, A[1] - 0.14, 0.48)
    text(ax, A[0] + 0.07, r1 + 0.56, "\"the man on the left\"", size=5.5, color=INK, style="italic")
    text(ax, A[0] + 0.07, r1 + 0.4, "RefCOCO, RefCOCO+,\nRefCOCOg; OpenRef\n(ordinal, multi-target)", size=5.2)

    # baselines under inputs
    rbox(ax, A[0], r2, A[1], h2)
    title(ax, A[0] + 0.07, r2 + h2 - 0.06, "Baselines")
    text(ax, A[0] + 0.07, r2 + h2 - 0.22, "same samples, same scorer", size=5.0, style="italic")
    bl = [("B0", "detector top-1"), ("VLM", "Qwen3-VL-8B"), ("Test", "PropTest-style"), ("Rule", "fixed, ordinal")]
    for k, (a, b) in enumerate(bl):
        yy = r2 + h2 - 0.52 - k * 0.205
        rbox(ax, A[0] + 0.07, yy, A[1] - 0.14, 0.17, fc=PAPER, ec=EDGE, lw=0.6, r=0.03, z=3)
        text(ax, A[0] + 0.12, yy + 0.085, a, size=5.3, color=INK, weight="bold", va="center")
        text(ax, A[0] + 0.42, yy + 0.085, b, size=5.2, va="center")

    # 2a code generator with prompt ladder
    rbox(ax, B1[0], r1, B1[1], h1)
    title(ax, B1[0] + 0.07, top1 - 0.06, "Code generator")
    text(ax, B1[0] + 0.07, top1 - 0.23, "open code LLMs, greedy:\nQwen2.5-Coder-7B, Yi-Coder-9B,\nDeepSeek-Coder-V2-Lite",
         size=5.2)
    text(ax, B1[0] + 0.07, top1 - 0.64, "prompt condition", size=5.2, color=INK, weight="bold")
    ladder = [("C1", "released API prompt"), ("C2", "+ return-type contract"), ("C3", "+ depth primitives"),
              ("C4", "+ when-to-use rules"), ("C5", "descriptive phrase to find()")]
    for k, (c, d) in enumerate(ladder):
        yy = top1 - 0.86 - k * 0.135
        hl = c == "C5"
        rbox(ax, B1[0] + 0.07, yy, B1[1] - 0.14, 0.115, fc=ACCENT_BAND if hl else PAPER, ec=ACCENT if hl else EDGE,
             lw=0.6, r=0.025, z=3)
        text(ax, B1[0] + 0.11, yy + 0.058, c, size=5.0, color=ACCENT if hl else INK, weight="bold", va="center")
        text(ax, B1[0] + 0.3, yy + 0.058, d, size=5.0, color=INK if hl else MUTED, va="center")

    # 2b program card
    rbox(ax, B2[0], r1, B2[1], h1, fc=PAPER, ec=EDGE)
    ax.add_patch(FancyBboxPatch((B2[0], top1 - 0.17), B2[1], 0.17, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=EDITOR, ec=EDITOR, lw=0.8, zorder=3))
    ax.add_patch(Rectangle((B2[0], top1 - 0.17), B2[1], 0.06, fc=EDITOR, ec="none", zorder=3))
    for k, col in enumerate(("#e34948", "#eda100", "#1baf7a")):
        ax.add_patch(Circle((B2[0] + 0.08 + k * 0.07, top1 - 0.085), 0.021, fc=col, ec="none", zorder=4))
    text(ax, B2[0] + B2[1] / 2 + 0.08, top1 - 0.085, "generated program", size=5.5, color=PAPER, ha="center",
         va="center")
    code = ["def execute_command(img):", '  p = img.find("man")', "  if not p:", "    return img",
            "  p.sort(key=lambda x: x.left)", "  return p[0]"]
    y0, step, hl = top1 - 0.25, 0.165, 3
    ax.add_patch(Rectangle((B2[0] + 0.01, y0 - hl * step - 0.12), B2[1] - 0.02, 0.14, fc=ACCENT_BAND, ec="none",
                           zorder=3))
    for k, ln in enumerate(code):
        yy = y0 - k * step
        text(ax, B2[0] + 0.1, yy, str(k + 1), size=5.0, color=FAINT, family=MONO, ha="right")
        text(ax, B2[0] + 0.14, yy, ln, size=5.1, color=ACCENT if k == hl else INK, family=MONO,
             weight="bold" if k == hl else "normal")
    tx = B2[0] + B2[1] - 0.05
    rbox(ax, tx - 0.5, y0 - hl * step - 0.11, 0.5, 0.115, fc=ACCENT, ec=ACCENT, lw=0.5, r=0.03, z=4)
    text(ax, tx - 0.25, y0 - hl * step - 0.052, "whole image", size=4.8, color=PAPER, weight="bold", ha="center",
         va="center")

    # 2c executor: one API, two stacks
    rbox(ax, Bx, r2, Bw, h2)
    title(ax, Bx + 0.07, r2 + h2 - 0.06, "Executor: one ImagePatch API, two perception stacks")
    cols = [Bx + 0.07, Bx + 1.6, Bx + 2.35]
    cw = [1.48, 0.7, 0.72]
    hy = r2 + h2 - 0.42
    text(ax, cols[0] + 0.03, hy + 0.07, "API call", size=5.2, color=INK, weight="bold", va="center")
    text(ax, cols[1] + 0.03, hy + 0.07, "2021-22", size=5.2, color=INK, weight="bold", va="center")
    text(ax, cols[2] + 0.03, hy + 0.07, "2026", size=5.2, color=ACCENT, weight="bold", va="center")
    rows = [("find(), exists()", "GLIP-L", "SAM 3"),
            ("verify_property(),\nbest_text_match()", "CLIP ViT-L/14", "SigLIP 2"),
            ("compute_depth(),\ndepth_order(), ...", "MiDaS", "Depth\nAnything V2")]
    rh = [0.2, 0.28, 0.28]
    yy = hy - 0.04
    for (a, b, c), h_ in zip(rows, rh):
        yy -= h_ + 0.03
        for x, w_, s, fam, colr, fc in ((cols[0], cw[0], a, MONO, INK, PAPER), (cols[1], cw[1], b, SANS, MUTED, PAPER),
                                        (cols[2], cw[2], c, SANS, ACCENT, ACCENT_FILL)):
            rbox(ax, x, yy, w_ - 0.04, h_, fc=fc, ec=EDGE if fc == PAPER else ACCENT, lw=0.5, r=0.025, z=3)
            text(ax, x + 0.04, yy + h_ / 2, s, size=4.9 if fam == MONO else 5.1, color=colr, family=fam, va="center")

    # 3 Spec-Guard
    rbox(ax, C[0], r1, C[1], h1, fc=ACCENT_FILL, ec=ACCENT, lw=1.0)
    title(ax, C[0] + 0.07, top1 - 0.06, "Spec-Guard", color=ACCENT)
    text(ax, C[0] + 0.07, top1 - 0.23, "decidable checks on the\nprogram and its result", size=5.1)
    checks = [("G1", "contract", None), ("G2", "query", "preservation"), ("G4", "whole image,", "error, non-patch")]
    yy = top1 - 0.47
    for g, a, b in checks:
        hh = 0.27 if b else 0.17
        yy -= hh + 0.04
        isg4 = g == "G4"
        rbox(ax, C[0] + 0.07, yy, C[1] - 0.14, hh, fc=ACCENT_BAND if isg4 else PAPER, ec=ACCENT,
             lw=1.0 if isg4 else 0.6, r=0.03, z=3)
        text(ax, C[0] + 0.12, yy + hh - 0.04, g, size=5.6, color=ACCENT, weight="bold")
        text(ax, C[0] + 0.36, yy + hh - 0.04, a + ("\n" + b if b else ""), size=5.2, color=INK)
    text(ax, C[0] + 0.07, r1 + 0.06, "fires: route to B0", size=5.2, color=ACCENT, style="italic", va="bottom")

    # 3b output with traced sample
    rbox(ax, C[0], r2, C[1], h2)
    title(ax, C[0] + 0.07, r2 + h2 - 0.06, "Answer box")
    text(ax, C[0] + 0.07, r2 + h2 - 0.22, "pass: program box", size=5.1)
    tw, th = C[1] - 0.26, 0.27
    tx0 = C[0] + 0.13
    t1 = r2 + h2 - 0.75
    text(ax, tx0, t1 + th + 0.03, "program: whole image", size=4.9, color=ACCENT, style="italic", va="bottom")
    thumbnail(ax, tx0, t1, tw, th, whole=True)
    t2 = r2 + 0.13
    arrow(ax, (tx0 + tw / 2, t1 - 0.03), (tx0 + tw / 2, t2 + th + 0.11), color=ACCENT, lw=1.0, z=6)
    text(ax, tx0 + tw / 2 + 0.05, (t1 + t2 + th + 0.08) / 2, "G4", size=5.4, color=ACCENT, weight="bold", va="center")
    text(ax, tx0, t2 + th + 0.03, "answer: B0 box", size=4.9, style="italic", va="bottom")
    thumbnail(ax, tx0, t2, tw, th, box_left=True)

    # 4 evaluation
    rbox(ax, D[0], r2, D[1], top1 - r2)
    title(ax, D[0] + 0.07, top1 - 0.06, "Scoring")
    sections = [("Metrics", "accuracy at IoU 0.5\n(RefCOCO family);\nF1 at IoU 0.5 (OpenRef)"),
                ("Statistics", "cluster bootstrap\nby referent; paired\ndifferences, 95% CI"),
                ("Protocol", "hypotheses registered\nbefore each run;\ndeviation register"),
                ("Diagnosis", "rescue rate on VLM\nerrors; loss trace;\nerror taxonomy")]
    yy = top1 - 0.27
    for s, body in sections:
        text(ax, D[0] + 0.07, yy, s, size=5.4, color=INK, weight="bold")
        text(ax, D[0] + 0.07, yy - 0.13, body, size=5.0)
        yy -= 0.7

    # arrows
    m1 = r1 + h1 / 2
    arrow(ax, (A[0] + A[1], m1), (B1[0], m1))
    arrow(ax, (B1[0] + B1[1], m1), (B2[0], m1))
    xp = B2[0] + B2[1] / 2
    arrow(ax, (xp, r1), (xp, r2 + h2))
    text(ax, xp + 0.05, (r1 + r2 + h2) / 2, "execute", size=5.3, style="italic", va="center")
    arrow(ax, (Bx + Bw, r2 + h2 - 0.3), (C[0], r1 + 0.25), rad=-0.2)
    arrow(ax, (C[0] + C[1] / 2, r1), (C[0] + C[1] / 2, r2 + h2), color=ACCENT, lw=1.0)
    arrow(ax, (C[0] + C[1], r2 + h2 / 2), (D[0], r2 + h2 / 2))
    xa = A[0] + A[1] / 2
    arrow(ax, (xa, r1), (xa, r2 + h2))
    yb = r2 - 0.12
    ax.plot([xa, xa, D[0] + D[1] / 2], [r2, yb, yb], color=MUTED, lw=0.8, zorder=1)
    arrow(ax, (D[0] + D[1] / 2, yb), (D[0] + D[1] / 2, r2))
    text(ax, (Bx + C[0] + C[1]) / 2, yb - 0.02, "baseline answers on the same samples; B0 also serves as the fallback",
         size=5.2, style="italic", ha="center")

    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_architecture.{ext}", dpi=300)
    (FIG / "caption_architecture.md").write_text(CAPTION)
    print("wrote fig_architecture.pdf/.png and caption_architecture.md")


if __name__ == "__main__":
    main()
