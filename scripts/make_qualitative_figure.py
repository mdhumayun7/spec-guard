#!/usr/bin/env python
"""Qualitative figure (fig_qualitative) from archived records, with a selection rule fixed in this file.

Samples: RefCOCO testA, modern stack, C5-DeepSeek programs (E18 records copied for E23). Four categories,
defined before any sample is viewed; within each, two samples are drawn with random.Random(4) from the
sorted list of eligible indices. No other filter is applied.
  a  program returns the whole image (E23 whole_image), program wrong, B0 right   -> what G4 recovers
  b  program right, Qwen3-VL-8B (E9) wrong                                         -> where programs help
  c  program right, PropTest-style test fails (assert_fail), B0 wrong              -> cost of the test
  d  program wrong without a whole-image return, B0 wrong                          -> a limitation
Right means IoU >= 0.5 with the ground truth. Cross-checks: record and dataset agree on gt and query for
every drawn sample; category counts are written with the selection.
Outputs: results/figures/fig_qualitative.{pdf,png}, results/figures/qualitative_selection.json.
Usage: python scripts/make_qualitative_figure.py
"""
import json
import os
import random
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
R = REPO / "results"
FIG = R / "figures"
STORE = Path(os.environ.get("SPECGUARD_STORE", os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")))
SEED, PER = 4, 2
COL = {"gt": "#ffffff", "prog": "#2a78d6", "b0": "#eb6834", "vlm": "#1baf7a"}
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42,
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


def iou(a, b):
    if a is None or b is None:
        return 0.0
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def load_jsonl(p):
    return {r["index"]: r for r in map(json.loads, open(p))}


def vlm_box(r):
    for k in ("pred_xyxy", "box", "pred", "bbox"):
        if k in r:
            return r[k]
    sys.exit(f"Qwen3-VL record has no box field; keys are {sorted(r)}")


def main():
    from specguard.eval.execute_refcoco import load_refcoco
    gts = load_refcoco(str(STORE / "data"), "refcoco", "testA")
    man = json.load(open(R / "e23/records/MANIFEST.json"))
    rec = load_jsonl(REPO / man["refcoco"]["copy"])
    tex = load_jsonl(R / "e22/test_exec_refcoco_testA.jsonl")
    b0 = load_jsonl(R / "phase2a_e14/e14_modern_refcoco_test.jsonl")
    vlm = load_jsonl(R / "phase2a_qwen3vl/qwen3vl_refcoco_records.jsonl")
    assert set(rec) == set(tex) == set(b0) == set(vlm) == set(range(len(gts))), "index sets differ"
    ok = lambda box, i: iou(box, rec[i]["gt_xyxy"]) >= 0.5
    prog_ok = {i: (rec[i]["iou"] or 0.0) >= 0.5 for i in rec}
    b0_ok = {i: ok(b0[i]["top1_pred"], i) for i in rec}
    vlm_ok = {i: ok(vlm_box(vlm[i]), i) for i in rec}
    # convention control: accuracies recomputed here must equal the archived summaries
    n = len(rec)
    acc = lambda d: round(100.0 * sum(d.values()) / n, 2)
    ref = {"program": json.load(open(R / "e18_e7/c5_ds_refcoco_compare.json"))["acc_post"],
           "b0": json.load(open(R / "phase2a_e14/e14_modern_refcoco_test_summary.json"))["corrected_b0_acc_iou50"],
           "vlm": json.load(open(R / "phase2a_qwen3vl/qwen3vl_refcoco_summary.json"))["overall_acc_iou50"]}
    got = {"program": acc(prog_ok), "b0": acc(b0_ok), "vlm": acc(vlm_ok)}
    print("convention control:", {k: (got[k], round(ref[k], 2)) for k in ref})
    for k in ref:
        assert abs(got[k] - ref[k]) <= 0.05, f"{k}: recomputed {got[k]} vs archived {ref[k]}; box convention or key wrong"
    cats = {
        "a": [i for i in sorted(rec) if tex[i]["whole_image"] and not prog_ok[i] and b0_ok[i]],
        "b": [i for i in sorted(rec) if prog_ok[i] and not vlm_ok[i]],
        "c": [i for i in sorted(rec) if prog_ok[i] and tex[i]["outcome"] == "assert_fail" and not b0_ok[i]],
        "d": [i for i in sorted(rec) if not prog_ok[i] and not tex[i]["whole_image"] and not b0_ok[i]],
    }
    rng = random.Random(SEED)
    pick = {k: sorted(rng.sample(v, PER)) for k, v in cats.items()}
    for k, idx in pick.items():
        for i in idx:
            g = gts[i]
            assert g["query"] == rec[i]["query"], (i, g["query"], rec[i]["query"])
            assert all(abs(x - y) < 0.01 for x, y in zip(g["gt_xyxy"], rec[i]["gt_xyxy"])), i
    sel = {"rule": "random.Random(4).sample(sorted eligible indices, 2) per category; see module docstring",
           "eligible": {k: len(v) for k, v in cats.items()}, "picked": pick}
    json.dump(sel, open(FIG / "qualitative_selection.json", "w"), indent=1)
    print("eligible:", sel["eligible"], "picked:", pick)

    titles = {"a": "(a) Whole image returned;\nG4 routes it to B0", "b": "(b) Program right,\nQwen3-VL-8B wrong",
              "c": "(c) Program right,\nproperty test fails", "d": "(d) Program and B0\nboth wrong"}
    fig, axes = plt.subplots(2, 4, figsize=(6.3, 3.35))
    for col, k in enumerate("abcd"):
        for row, i in enumerate(pick[k]):
            ax = axes[row, col]
            img = Image.open(STORE / "data/coco/train2014" / gts[i]["file"]).convert("RGB")
            ax.imshow(img)
            ax.set_xticks([]); ax.set_yticks([])
            for s in ax.spines.values():
                s.set_color("#b9b7b0"); s.set_linewidth(0.6)
            boxes = [("gt", rec[i]["gt_xyxy"], (0, (3, 2))), ("b0", b0[i]["top1_pred"], "-"),
                     ("vlm", vlm_box(vlm[i]), "-"), ("prog", rec[i]["pred_xyxy"], "-")]
            for name, bx, ls in boxes:
                if bx is None:
                    continue
                x0, y0, x1, y1 = bx
                lw = 2.0 if name == "prog" else 1.3
                if name == "gt":
                    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#0b0b0b", lw=2.4, zorder=3))
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=COL[name], lw=lw, ls=ls, zorder=4))
            q = "\n".join(textwrap.wrap('"' + gts[i]["query"] + '"', 30)[:2])
            ax.set_xlabel(q, fontsize=6.2, color="#0b0b0b", style="italic", labelpad=2)
            if row == 0:
                ax.set_title(titles[k], fontsize=6.6, color="#0b0b0b", loc="left", pad=3, fontweight="bold")
    leg = [Line2D([0], [0], color="#0b0b0b", lw=1.6, ls=(0, (3, 2)), label="ground truth"),
           Line2D([0], [0], color=COL["prog"], lw=2.0, label="C5-DeepSeek program"),
           Line2D([0], [0], color=COL["b0"], lw=1.3, label="B0 (SAM 3 top-1)"),
           Line2D([0], [0], color=COL["vlm"], lw=1.3, label="Qwen3-VL-8B")]
    fig.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=6.6)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.07, wspace=0.06, hspace=0.3)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_qualitative.{ext}", dpi=300)
    print("wrote fig_qualitative.pdf/.png and qualitative_selection.json")


if __name__ == "__main__":
    main()
