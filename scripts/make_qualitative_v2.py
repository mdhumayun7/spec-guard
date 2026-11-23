#!/usr/bin/env python
"""Qualitative figure for the Phase 2B benchmarks (fig_qualitative_v2), with a selection rule fixed in this file.

This file is committed before the selection is run, and the selection is written before any image is drawn.
The earlier figure (fig_qualitative, RefCOCO testA, scripts/make_qualitative_figure.py) is kept unchanged.

Records: E30 gRefCOCO testA (router and Qwen3-VL-8B S1), E33 gRefCOCO testA (Qwen3-VL-8B S1E), E31 Ref-Adv-s
(Spec-Guard, its program, B0 and Qwen3-VL-8B S1). Five categories, defined before any sample is viewed; each
maps to a claim or a limit of docs/paper1_evidence.md. Within each, two samples are drawn with
random.Random(4).sample over the sorted list of eligible row ids. No other filter is applied.
  a  gRefCOCO, no target; router answer empty; S1 and S1E both return a box          -> claim 10
  b  gRefCOCO, several targets; router exact set right; S1 exact set wrong           -> claim 11
  c  gRefCOCO, target present; router answer empty (a false rejection)               -> limit L6
  d  Ref-Adv-s, Spec-Guard accepts the program; program right; Qwen3-VL-8B wrong     -> claim 5
  e  Ref-Adv-s, Qwen3-VL-8B right; Spec-Guard wrong                                  -> limit L7
Right and wrong use the registered metrics (scripts/e30_e31_analyze.py): exact set for gRefCOCO, accuracy at
IoU 0.5 for Ref-Adv-s. Rows recorded with an error are not eligible.
Control: the metric self-test passes; every drawn row is found in its manifest, its record and (for a to c)
the E33 record; each drawn row is re-checked against its category definition.

Step 1, selection (no image is read; runs anywhere the records are):
  python scripts/make_qualitative_v2.py --select
  -> results/figures/qualitative_v2_selection.json (rule, eligible counts, picked ids)
Step 2, rendering (reads images; run on the cluster login node, CPU only):
  python scripts/make_qualitative_v2.py --render
  -> results/figures/fig_qualitative_v2.{pdf,png}
Drawing note (2026-11-23, after the first render, selection unchanged): S1E is drawn dashed so that an S1 box
under an identical S1E box stays visible.
"""
import argparse
import glob
import json
import random
import sys
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from e30_e31_analyze import acc_at, exact, self_test  # noqa: E402

R = REPO / "results"
SEL = R / "figures/qualitative_v2_selection.json"
SEED, PER = 4, 2
RULE = "random.Random(4).sample(sorted eligible ids, 2) per category; see module docstring"
TITLES = {"a": "(a) No target: router\nanswers nothing,\nVLM returns a box",
          "b": "(b) Several targets:\nrouter returns the\nexact set",
          "c": "(c) Target present:\nrouter answers\nnothing (limit)",
          "d": "(d) Ref-Adv-s: accepted\nprogram right,\nVLM wrong",
          "e": "(e) Ref-Adv-s: VLM\nright, Spec-Guard\nwrong (limit)"}


def jsonl(pattern):
    out = {}
    for f in sorted(glob.glob(str(REPO / pattern))):
        if "smoke" not in f:
            for line in open(f):
                r = json.loads(line)
                out[r["id"]] = r
    return out


def load():
    man_g = jsonl("eval/sample_ids/e30_grefcoco_testA.jsonl")
    man_r = jsonl("eval/sample_ids/e31_refadv_s.jsonl")
    e30 = jsonl("results/e30/runs/e30_testA_shard*of2.jsonl")
    e33 = jsonl("results/e33/runs/e33_testA_shard*of2.jsonl")
    e31 = jsonl("results/e31/runs/e31_shard0of1.jsonl")
    assert len(e30) == len(man_g) == len(e33) and len(e31) == len(man_r), "records and manifests differ in size"
    return man_g, man_r, e30, e33, e31


def category(c, rid, man_g, man_r, e30, e33, e31):
    if c in "abc":
        m, r, s = man_g[rid], e30[rid], e33[rid]
        if r.get("error") or s.get("error"):
            return False
        gt, router, s1, s1e = m["gt"], r.get("answer_boxes") or [], r.get("vlm_boxes") or [], s.get("vlm_boxes") or []
        if c == "a":
            return not gt and not router and bool(s1) and bool(s1e)
        if c == "b":
            return len(gt) > 1 and exact(router, gt) == 1.0 and exact(s1, gt) == 0.0
        return bool(gt) and not router
    m, r = man_r[rid], e31[rid]
    if r.get("error"):
        return False
    gt, sg, vlm = m["gt"], r.get("answer_boxes") or [], r.get("vlm_boxes") or []
    if c == "d":
        return r.get("route") == "program" and acc_at(sg, gt, 0.5) == 1.0 and acc_at(vlm, gt, 0.5) == 0.0
    return acc_at(vlm, gt, 0.5) == 1.0 and acc_at(sg, gt, 0.5) == 0.0


def select():
    assert self_test() == "passed"
    data = load()
    man_g, man_r = data[0], data[1]
    eligible, picked = {}, {}
    for c in "abcde":
        ids = sorted(man_g if c in "abc" else man_r)
        el = [i for i in ids if category(c, i, *data)]
        eligible[c] = len(el)
        picked[c] = random.Random(SEED).sample(el, PER)
        assert all(category(c, i, *data) for i in picked[c])
    json.dump({"rule": RULE, "eligible": eligible, "picked": picked, "control": "passed"}, open(SEL, "w"), indent=1)
    print(json.dumps({"eligible": eligible, "picked": picked}, indent=1))


def render():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    from PIL import Image

    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42})
    COL = {"sys": "#2a78d6", "s1": "#1baf7a", "s1e": "#eda100"}
    sel = json.load(open(SEL))
    man_g, man_r, e30, e33, e31 = load()
    fig, axes = plt.subplots(2, 5, figsize=(6.3, 3.6))   # ACL text width; text 6 to 6.8 pt

    def box(ax, b, color, ls="-", lw=1.2):
        ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fill=False, ec=color, lw=lw, ls=ls))

    for j, c in enumerate("abcde"):
        for i, rid in enumerate(sel["picked"][c]):
            ax = axes[i, j]
            if c in "abc":
                m, r, s = man_g[rid], e30[rid], e33[rid]
                drawn = [(r.get("answer_boxes") or [], COL["sys"], "router", "-"), (r.get("vlm_boxes") or [], COL["s1"], "S1", "-"),
                         (s.get("vlm_boxes") or [], COL["s1e"], "S1E", (0, (4, 3)))]
            else:
                m, r = man_r[rid], e31[rid]
                drawn = [(r.get("answer_boxes") or [], COL["sys"], "Spec-Guard", "-"), (r.get("vlm_boxes") or [], COL["s1"], "S1", "-")]
            ax.imshow(Image.open(m["image"]).convert("RGB"))
            for g in m["gt"]:
                box(ax, g, "white", "-", 1.8)
                box(ax, g, "black", (0, (2, 2)), 1.8)
            empty = []
            for boxes, colour, name, style in drawn:
                for b in boxes:
                    box(ax, b, colour, style)
                if not boxes:
                    empty.append(name)
            note = ("no box: " + ", ".join(empty)) if empty else ""
            q = "\n".join(textwrap.wrap('"' + textwrap.shorten(m["expression"], 46, placeholder=" ...") + '"', 26)[:2])
            ax.set_xlabel(q + ("\n" + note if note else ""), fontsize=6, style="italic", labelpad=2)
            ax.set_xticks([]); ax.set_yticks([])
            if i == 0:
                ax.set_title(" \n \n ", fontsize=6.4, pad=3)      # room for the column title, placed below
    handles = [Line2D([], [], color="black", ls=(0, (3, 3)), lw=1.5, label="ground truth"),
               Line2D([], [], color=COL["sys"], lw=1.5, label="router (a to c) or Spec-Guard (d, e)"),
               Line2D([], [], color=COL["s1"], lw=1.5, label="Qwen3-VL-8B, S1"),
               Line2D([], [], color=COL["s1e"], lw=1.5, ls=(0, (4, 3)), label="Qwen3-VL-8B, S1E")]
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, fontsize=6.4)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.canvas.draw()                            # column titles on one baseline, above the tallest image of row 1
    top = max(ax.get_position().y1 for ax in axes[0])
    for j, c in enumerate("abcde"):
        fig.text(axes[0, j].get_position().x0, top + 0.012, TITLES[c], fontsize=6.4, fontweight="bold", va="bottom", ha="left")
    for ext in ("pdf", "png"):
        fig.savefig(R / f"figures/fig_qualitative_v2.{ext}", dpi=200, bbox_inches="tight")
    print("written results/figures/fig_qualitative_v2.{pdf,png}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--select", action="store_true")
    g.add_argument("--render", action="store_true")
    a = ap.parse_args()
    select() if a.select else render()
