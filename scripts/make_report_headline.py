#!/usr/bin/env python
"""Headline paired results of the dissertation report: one forest figure and its companion table.

Every difference, interval and verdict is read from an archived result file; nothing is typed. Each row names
the file and key it comes from, and the script stops if a key is missing.

  python scripts/make_report_headline.py
    -> results/figures/fig_report_headline.{pdf,png}
    -> results/tables/report_headline.{md,tex}

A filled marker is a registered hypothesis; an open marker is a comparison reported without a prediction.
The verdict column is the archived boolean, not a reading of the interval. Units are accuracy points on the
RefCOCO family and Ref-Adv-s, and F1 points on OpenRef and gRefCOCO, as the row says.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
W = 6.27
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8.5})
INK, GRID, OURS, B0 = "#1f2328", "#e6e8eb", "#2f6db5", "#6e7781"


def load(rel):
    return json.load(open(REPO / rel))


def get(d, path):
    for k in path:
        d = d[k]
    return d


def triple(rel, path):
    """[diff, lo, hi] stored as a list, or {diff, ci95} stored as a dict."""
    v = get(load(rel), path)
    if isinstance(v, list):
        assert len(v) == 3
        return v
    return [v["diff"], v["ci95"][0], v["ci95"][1]]


def pair(rel, path):
    """(diff, [lo, hi]) stored as {'diff':..,'ci95':..} under a comparisons map with list values."""
    v = get(load(rel), path)
    if isinstance(v, dict):
        return [v["diff"], v["ci95"][0], v["ci95"][1]]
    raise KeyError(path)


def comparisons(rel, key):
    """e25/e27/e28 store comparisons as key -> [diff, [lo, hi]] or {'diff','ci95'}."""
    d = load(rel)
    for top in ("comparisons", "7B", "DS"):
        pass
    v = get(d, key)
    if isinstance(v, dict):
        return [v["diff"], v["ci95"][0], v["ci95"][1]]
    if isinstance(v, list) and len(v) == 2:
        return [v[0], v[1][0], v[1][1]]
    if isinstance(v, list) and len(v) == 3:
        return v
    raise ValueError(key)


E24, E25, E27, E28 = "results/e24/e24_results.json", "results/e25/e25_results.json", \
    "results/e27/e27_results.json", "results/e28/e28_results.json"
E30, E33C, E31 = "results/e30/e30_testA_results.json", "results/e32/e32_e33_conf_results.json", \
    "results/e31/e31_results.json"


def verdict(rel, key):
    return "holds" if get(load(rel), ["hypotheses", key]) else "falsified"


def verdict_dict(rel, key):
    return "holds" if get(load(rel), ["hypotheses", key])["holds"] else "falsified"


# (group, label, unit, [diff, lo, hi], verdict, source)
ROWS = [
    ("Single referent, untouched test splits (E24)", "Spec-Guard $-$ program, RefCOCO testB", "acc",
     triple(E24, ["refcoco", "cells", "c5_ds", "both_minus_program"]),
     verdict(E24, "H2_both_above_program"), "E24 H2"),
    (None, "Spec-Guard $-$ program, RefCOCO+ testB", "acc",
     triple(E24, ["refcoco+", "cells", "c5_ds", "both_minus_program"]),
     verdict(E24, "H2_both_above_program"), "E24 H2"),
    (None, "Spec-Guard $-$ property test, RefCOCO testB", "acc",
     triple(E24, ["refcoco", "cells", "c5_ds", "both_minus_proptest"]),
     verdict(E24, "H1_both_above_proptest"), "E24 H1"),
    (None, "Spec-Guard $-$ property test, RefCOCO+ testB", "acc",
     triple(E24, ["refcoco+", "cells", "c5_ds", "both_minus_proptest"]),
     verdict(E24, "H1_both_above_proptest"), "E24 H1"),
    (None, "Accepted $-$ all programs, RefCOCO testB", "acc",
     triple(E24, ["refcoco", "selective_c5_ds", "accepted_minus_all"]),
     verdict(E24, "H7_accepted_above_all"), "E24 H7"),
    (None, "Spec-Guard $-$ B0, RefCOCO testB (predicted below)", "acc",
     triple(E24, ["refcoco", "cells", "c5_ds", "both_minus_b0"]),
     verdict(E24, "H4_refcoco_both_below_b0"), "E24 H4"),
    (None, "Spec-Guard $-$ B0, RefCOCO+ testB", "acc",
     triple(E24, ["refcoco+", "cells", "c5_ds", "both_minus_b0"]),
     verdict(E24, "H3_refcocop_both_above_b0"), "E24 H3"),
    ("Compositional, OpenRef test (E25, E27, E28)", "C5-G $-$ C5-O, two-clause ordinals", "F1",
     comparisons(E25, ["7B", "two_clause_minus_c5o"]),
     verdict(E25, "H1_two_clause_above_c5o"), "E25 H1"),
    (None, "Router $-$ Qwen3-VL-8B, ordinal template", "F1",
     comparisons(E28, ["comparisons", "Router minus S1, ordinal template"]),
     verdict(E28, "H3_router_above_s1_ordinal"), "E28 H3"),
    (None, "Router $-$ Qwen3-VL-8B, ordinal paraphrase", "F1",
     comparisons(E28, ["comparisons", "Router minus S1, ordinal paraphrase"]),
     verdict(E28, "H3_router_above_s1_ordinal"), "E28 H3"),
    (None, "Router $-$ Qwen3-VL-8B, multi-target", "F1",
     comparisons(E28, ["comparisons", "Router minus S1, multi"]),
     verdict(E28, "H4_router_above_s1_multi"), "E28 H4"),
    (None, "Router $-$ Qwen3-VL-8B, all template rows", "F1",
     comparisons(E28, ["comparisons", "Router minus S1, all template rows"]),
     verdict(E28, "H5_router_above_s1_all"), "E28 H5"),
    (None, "Router $-$ Qwen3-VL-8B, single-target", "F1",
     comparisons(E28, ["comparisons", "Router minus S1, single (no direction predicted)"]),
     "reported", "E28"),
    (None, "C5-G, paraphrase $-$ template (predicted $\\geq -10$)", "F1",
     comparisons(E27, ["comparisons", "C5-G Qwen paraphrase minus P0"]),
     verdict(E27, "H2_c5g_keeps_within_10"), "E27 H2"),
    ("Generalised, gRefCOCO (E30, E33)", "Router $-$ Qwen3-VL-8B S1, no-target, testA", "acc",
     triple(E30, ["hypotheses", "H1 router above Qwen3-VL-8B on no-target accuracy"]),
     verdict_dict(E30, "H1 router above Qwen3-VL-8B on no-target accuracy"), "E30 H1"),
    (None, "Router $-$ Qwen3-VL-8B S1E, no-target, confirmation", "acc",
     triple(E33C, ["hypotheses", "E33 H1 router above vlm_e, no-target accuracy"]),
     verdict_dict(E33C, "E33 H1 router above vlm_e, no-target accuracy"), "E33 H1"),
    (None, "Router $-$ Qwen3-VL-8B S1, sample F1, testA", "F1",
     triple(E30, ["hypotheses", "H3 router above Qwen3-VL-8B on sample F1, all rows"]),
     verdict_dict(E30, "H3 router above Qwen3-VL-8B on sample F1, all rows"), "E30 H3"),
    ("Adversarial, Ref-Adv-s (E31)", "Spec-Guard $-$ program", "acc",
     triple(E31, ["hypotheses", "H1 Spec-Guard above its program alone"]),
     verdict_dict(E31, "H1 Spec-Guard above its program alone"), "E31 H1"),
    (None, "Spec-Guard $-$ B0", "acc",
     triple(E31, ["hypotheses", "reported: Spec-Guard minus B0"]), "reported", "E31"),
]
# E31 H2 is registered as Qwen3-VL-8B minus Spec-Guard; it is drawn in the same direction as every other row.
_h2 = triple(E31, ["hypotheses", "H2 Qwen3-VL-8B above Spec-Guard"])
ROWS.append((None, "Spec-Guard $-$ Qwen3-VL-8B (predicted below)", "acc", [-_h2[0], -_h2[2], -_h2[1]],
             verdict_dict(E31, "H2 Qwen3-VL-8B above Spec-Guard"), "E31 H2"))

assert len(ROWS) == 20


def plain(s):
    return s.replace("$-$", "\u2212").replace("$\\geq -10$", "\u2265 \u221210")


def fmt(v):
    return f"{v:+.2f}"


def figure():
    n = len(ROWS)
    fig, ax = plt.subplots(figsize=(W, 5.6))
    y, ticks, labels, heads = 0, [], [], []
    for g, lab, unit, (d, lo, hi), ver, _ in ROWS:
        if g:
            if ticks:
                y += 0.6
            heads.append((y, g))
            y += 1
        filled = ver != "reported"
        ax.plot([lo, hi], [y, y], color=OURS, lw=1.2, solid_capstyle="round")
        ax.plot(d, y, "o", ms=4.2, mec=OURS, mfc=OURS if filled else "white", mew=1.1)
        ticks.append(y)
        labels.append(plain(lab) + ("" if unit == "acc" else "  (F1)"))
        y += 1
    for yy, g in heads:
        ax.text(-0.01, yy, g, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=8.5, fontweight="bold", color=INK)
    ax.axvline(0, color=B0, lw=0.8)
    ax.set_yticks(ticks)
    ax.set_yticklabels(labels)
    ax.set_ylim(y - 0.4, -0.6)
    ax.set_xlabel("Paired difference, points (accuracy or F1 at IoU 0.5), with 95% interval")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    h1, = ax.plot([], [], "o", ms=4.2, mec=OURS, mfc=OURS, label="registered hypothesis")
    h2, = ax.plot([], [], "o", ms=4.2, mec=OURS, mfc="white", label="reported, no prediction")
    ax.legend(handles=[h1, h2], loc="lower right", frameon=False)
    out = REPO / "results/figures"
    for ext in ("pdf", "png"):
        fig.savefig(out / f"fig_report_headline.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("written results/figures/fig_report_headline.{pdf,png}")


def table():
    md = ["| Comparison | Unit | Difference [95% CI] | Verdict | Source |", "|---|---|---|---|---|"]
    tex = [r"% Generated by scripts/make_report_headline.py from archived results; do not edit by hand.",
           r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{7.4cm}lrl l@{}}",
           r"\toprule",
           r"\textbf{Comparison} & \textbf{Unit} & \textbf{Difference [95\% CI]} & \textbf{Verdict} & \textbf{Source} \\",
           r"\midrule"]
    first = True
    for g, lab, unit, (d, lo, hi), ver, src in ROWS:
        if g:
            if not first:
                tex.append(r"\addlinespace")
            tex.append(r"\multicolumn{5}{@{}l}{\emph{" + g + r"}} \\")
            md.append(f"| **{g}** | | | | |")
            first = False
        u = "acc." if unit == "acc" else "F1"
        ci = f"{fmt(d)} [{fmt(lo)}, {fmt(hi)}]"
        md.append(f"| {plain(lab)} | {u} | {ci} | {ver} | {src} |")
        tex.append(f"{lab} & {u} & ${fmt(d)}$ [${fmt(lo)}$, ${fmt(hi)}$] & {ver} & {src} \\\\")
    tex += [r"\bottomrule", r"\end{tabular}"]
    out = REPO / "results/tables"
    (out / "report_headline.md").write_text("\n".join(md) + "\n")
    (out / "report_headline.tex").write_text("\n".join(tex) + "\n")
    print("written results/tables/report_headline.{md,tex}")


if __name__ == "__main__":
    figure()
    table()
