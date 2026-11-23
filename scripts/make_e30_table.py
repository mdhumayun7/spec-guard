#!/usr/bin/env python
"""E30 table, generated from the archived analysis files only (results/e30/e30_{testA,testB}_results.json).
Writes results/tables/e30.md. Published 2026 numbers are copied from VGE (arXiv 2611.22625, Table 1(a),
original instructions) and labelled as not same-run."""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PUB = {"testA": {"VGE (trained)": 80.6, "Qwen3.5-9B LoRA (trained)": 79.2, "Qwen3.5-9B zero-shot": 71.1, "Groma zero-shot": 52.6},
       "testB": {"VGE (trained)": 72.8, "Qwen3.5-9B LoRA (trained)": 76.6, "Qwen3.5-9B zero-shot": 66.0, "Groma zero-shot": 53.0}}
NAMES = {"router": "E28 router (ours, training-free)", "qwen3vl": "Qwen3-VL-8B, S1 prompt (same run)"}
out = ["# E30: gRefCOCO (generated from results/e30/e30_{testA,testB}_results.json)", ""]
for split in ("testA", "testB"):
    r = json.load(open(REPO / f"results/e30/e30_{split}_results.json"))
    assert r["control"]["passed"], f"{split}: control not passed"
    s = r["scores"]
    out += [f"## {split} ({s['router']['all']['n']} expressions; control passed: {r['control']['records']} records, "
            f"{r['control']['errors']} errors, {r['control']['missing']} missing)", "",
            "| System | Sample F1, all | No-target accuracy | Single F1 | Multiple F1 | Exact-set, all | Exact-set, multiple |",
            "|---|---|---|---|---|---|---|"]
    for k in ("router", "qwen3vl"):
        x = s[k]
        out.append(f"| {NAMES[k]} | {x['all']['sample_f1']:.2f} | {x['none']['exact_set']:.2f} | {x['single']['sample_f1']:.2f} | "
                   f"{x['multiple']['sample_f1']:.2f} | {x['all']['exact_set']:.2f} | {x['multiple']['exact_set']:.2f} |")
    for name, v in PUB[split].items():
        out.append(f"| {name}, published, not same-run | {v:.1f} | | | | | |")
    out += ["", "| Comparison (router minus Qwen3-VL-8B) | Difference | 95% CI (ref_id clusters) | Holds |", "|---|---|---|---|"]
    for k, v in r["hypotheses"].items():
        hold = ("yes" if v["holds"] else "no") if "holds" in v else "reported"
        if split == "testB" and "holds" in v:
            hold += " (testB: reported, no prediction registered)"
        out.append(f"| {k} | {v['diff']:+.2f} | {v['ci95'][0]:+.2f} to {v['ci95'][1]:+.2f} | {hold} |")
    out.append("")
out.append("Sample F1: greedy one-to-one matching at IoU 0.5; an empty answer scores 1 on a no-target row (VGE, Supplementary S3.4). "
           "Exact-set: every target matched and no extra box (GREC Precision@(F1=1, IoU>=0.5)). Published rows: VGE Table 1(a), "
           "original instructions, same split and metric definition, different runs and models.")
p = REPO / "results/tables/e30.md"
p.write_text("\n".join(out) + "\n")
print(p.read_text())
