#!/usr/bin/env python
"""Cost against accuracy (fig_cost_accuracy), descriptive and post hoc, from archived records only.

Cost is the per-row wall-clock time each system spent, read from the stage timings that the E30 and E31
runs recorded for every row (deploy/pipeline.py, one H100 NVL shard allocation, batch 1, both systems in
the same process on the same rows). The summary statistic is the median over rows, so the first row of a
job, which includes warm-up, does not move it. Accuracy is read from the registered results files and is
never recomputed here.

  gRefCOCO testA (E30), sample F1:
    decidable router = normaliser + route + program + execution; Qwen3-VL-8B (S1) = vlm
  Ref-Adv-s (E31), accuracy at IoU 0.5:
    detector only (B0) = detector only; program alone = program + execution;
    Spec-Guard = program + execution + test generation + test execution + detector only; Qwen3-VL-8B = vlm
  The S1E prompt (E33) recorded no timings, so it is not drawn.

Control (run before anything is written): every row has stage timings and total_ms equals the sum of its
stages within 5 ms; the row count used for cost equals the n of the registered result minus rows recorded
with an error (E31: one row, reported); every accuracy is present in the registered result.
Outputs: results/analysis/cost_accuracy.json, results/figures/fig_cost_accuracy.{pdf,png}.
Usage: python scripts/make_cost_figure.py
"""
import glob
import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
R = REPO / "results"
PAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
INK, MUTED, GRID = "#1a1a19", "#6b6a63", "#e6e5e0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42, "ps.fonttype": 42})

SETTINGS = {
    "grefcoco_testA": {
        "label": "gRefCOCO testA (E30)", "runs": "e30/runs/e30_testA_shard*of2.jsonl",
        "result": "e30/e30_testA_results.json", "metric": "sample_f1", "metric_label": "Sample F1 (%)",
        "systems": [  # name, key in the result, stages summed for cost, colour index (fixed per system)
            ("Decidable router", "router", ["normaliser", "route", "program", "execution"], 0),
            ("Qwen3-VL-8B, S1", "qwen3vl", ["vlm"], 2)]},
    "refadv_s": {
        "label": "Ref-Adv-s (E31)", "runs": "e31/runs/e31_shard0of1.jsonl",
        "result": "e31/e31_results.json", "metric": "acc@0.5", "metric_label": "Accuracy at IoU 0.5 (%)",
        "systems": [
            ("Detector only (B0)", "b0", ["detector only"], 1),
            ("Program alone", "program", ["program", "execution"], 3),
            ("Spec-Guard", "specguard", ["program", "execution", "test generation", "test execution", "detector only"], 4),
            ("Qwen3-VL-8B, S1", "qwen3vl", ["vlm"], 2)]},
}


def load_runs(pattern):
    rows = []
    for f in sorted(glob.glob(str(R / pattern))):
        if "smoke" not in f:
            rows += [json.loads(line) for line in open(f)]
    return rows


def main():
    out = {"role": "descriptive, post hoc (no hypothesis); cost is median wall-clock seconds per row", "settings": {}}
    for sid, s in SETTINGS.items():
        rows = load_runs(s["runs"])
        res = json.load(open(R / s["result"]))
        n_res = res["control"]["rows"]
        timed = [r for r in rows if "stages_ms" in r]
        errors = [r["id"] for r in rows if r.get("error")]
        # control
        assert len(rows) == n_res, (sid, len(rows), n_res)
        assert len(timed) == n_res - len(errors), (sid, len(timed), n_res, errors)
        bad = [r["id"] for r in timed if abs(r["total_ms"] - sum(r["stages_ms"].values())) > 5]
        assert not bad, (sid, bad[:5])
        entry = {"label": s["label"], "metric": s["metric"], "rows": n_res, "rows_timed": len(timed),
                 "rows_without_timing": errors, "systems": {}}
        for name, key, stages, colour in s["systems"]:
            missing = [r["id"] for r in timed if any(k not in r["stages_ms"] for k in stages)]
            assert not missing, (sid, name, missing[:5])
            cost = [sum(r["stages_ms"][k] for k in stages) / 1000.0 for r in timed]
            q = statistics.quantiles(cost, n=10)
            acc = res["scores"][key]["all"][s["metric"]]
            entry["systems"][name] = {"result_key": key, "stages": stages, "median_s": round(statistics.median(cost), 3),
                                      "p10_s": round(q[0], 3), "p90_s": round(q[-1], 3),
                                      "mean_s": round(statistics.mean(cost), 3), "accuracy": acc, "colour": colour}
        out["settings"][sid] = entry
    out["control"] = "passed"
    (R / "analysis").mkdir(exist_ok=True)
    json.dump(out, open(R / "analysis/cost_accuracy.json", "w"), indent=1)

    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.7))
    for ax, (sid, e) in zip(axes, out["settings"].items()):
        for name, v in e["systems"].items():
            c = PAL[v["colour"]]
            ax.plot([v["p10_s"], v["p90_s"]], [v["accuracy"]] * 2, color=c, lw=2, alpha=0.45, solid_capstyle="round")
            ax.plot(v["median_s"], v["accuracy"], "o", color=c, ms=7, mec="white", mew=1.2, label=name)
        ax.set_xscale("log")
        ax.set_xlim(0.2, 16)
        ax.set_xticks([0.25, 0.5, 1, 2, 4, 8])
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.xaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
        ax.set_title(e["label"], fontsize=9, color=INK, loc="left")
        ax.set_xlabel("Seconds per query, log scale", fontsize=8)
        ax.set_ylabel(SETTINGS[sid]["metric_label"])
        ax.set_ylim(0, 100)
        ax.grid(True, color=GRID, which="major"); ax.set_axisbelow(True)
        ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(R / f"figures/fig_cost_accuracy.{ext}", dpi=200, bbox_inches="tight")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
