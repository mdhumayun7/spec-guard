#!/usr/bin/env python
"""A4 (post hoc, descriptive): spatial against non-spatial expressions on the three single-referent test splits.

The `is_spatial` flag is the one each archived record already carries (set from the manifest when the programs
were executed; the same flag behind the spatial and non-spatial columns of E9). For the 2026 stack after the crop
fix, per split and per subset: C2 and C5 for Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite, C5 with the whole-image
rule (whole-image returns replaced by B0), the corrected baseline B0 (E14) and Qwen3-VL-8B (E9). Paired
C5 - B0 differences use a referent cluster bootstrap, 10,000 draws, seed 4.
Output: results/analysis/a4_spatial_split.json and results/tables/a4_spatial_split.md. No model is run.
"""
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

SPLITS = {"refcoco": "RefCOCO testA", "refcocop": "RefCOCO+ testA", "refcocog": "RefCOCOg test"}
GENS = {"q7": "Qwen2.5-Coder-7B", "ds": "DeepSeek-Coder-V2-Lite"}


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def ci(diff, cl, draws=10000, seed=4):
    g = {}
    for d, c in zip(diff, cl):
        g.setdefault(c, []).append(d)
    keys, rng, ms = list(g), random.Random(seed), []
    for _ in range(draws):
        s = t = 0
        for _ in range(len(keys)):
            x = g[keys[rng.randrange(len(keys))]]
            s += sum(x); t += len(x)
        ms.append(100.0 * s / t)
    ms.sort()
    return [round(100.0 * sum(diff) / len(diff), 2), round(ms[int(0.025 * draws)], 2),
            round(ms[int(0.975 * draws)], 2)]


def acc(h, idx):
    return round(100 * sum(h[i] for i in idx) / len(idx), 2) if idx else None


def main():
    out = {}
    for ds, name in SPLITS.items():
        b0 = {r["index"]: r for r in jl(REPO / f"results/phase2a_e14/e14_modern_{ds}_test.jsonl")}
        vlm = {r["index"]: r for r in jl(REPO / f"results/phase2a_qwen3vl/qwen3vl_{ds}_records.jsonl")}
        ref = jl(REPO / f"results/e18_e7/records/e7_modern_d34_c5_ds_{ds}_records.jsonl")
        spatial = {r["index"]: bool(r.get("is_spatial")) for r in ref}
        gt = {r["index"]: r["gt_xyxy"] for r in ref}
        ref_q = {r["index"]: r["query"] for r in ref}
        assert len(spatial) == len(b0) == len(vlm), (ds, len(spatial), len(b0), len(vlm))
        # One flag for every system: the one in the post-fix program records (identical in all four program
        # cells; src/specguard/eval/codegen_analysis.py, phrase "next to"). The Qwen3-VL records copied their flag
        # from an older E7 run that used the token list in exp/make_programs.py ("next" alone); the two disagree
        # only on rows with "next" not followed by "to". Those rows are counted and listed, not dropped.
        for c in ("c2", "c5"):
            for g in GENS:
                other = {r["index"]: bool(r.get("is_spatial")) for r in
                         jl(REPO / f"results/e18_e7/records/e7_modern_d34_{c}_{g}_{ds}_records.jsonl")}
                assert other == spatial, f"program cells disagree on is_spatial: {ds} {c} {g}"
        flag_diff = sorted(i for i in spatial if bool(vlm[i].get("is_spatial")) != spatial[i])
        hb = {i: b0[i]["top1_pred"] is not None and iou_xyxy(b0[i]["top1_pred"], gt[i]) >= 0.5 for i in b0}
        hv = {i: (vlm[i].get("iou") or 0.0) >= 0.5 for i in vlm}
        cl = {i: b0[i]["ref_id"] for i in b0}
        systems = {"B0": hb, "Qwen3-VL-8B": hv}
        for g, gname in GENS.items():
            for c in ("c2", "c5"):
                recs = {r["index"]: r for r in jl(REPO / f"results/e18_e7/records/e7_modern_d34_{c}_{g}_{ds}_records.jsonl")}
                systems[f"{c.upper()} {gname}"] = {i: (recs[i].get("iou") or 0.0) >= 0.5 for i in recs}
                if c == "c5":
                    rule = {}
                    for i, r in recs.items():
                        W, H, p = b0[i]["W"], b0[i]["H"], r.get("pred_xyxy")
                        whole = p is not None and all(abs(u - v) <= 1 for u, v in zip(p, [0, 0, W, H]))
                        rule[i] = hb[i] if whole else (r.get("iou") or 0.0) >= 0.5
                    systems[f"C5 {gname} + whole-image rule"] = rule
        sub = {"spatial": [i for i in spatial if spatial[i]], "non-spatial": [i for i in spatial if not spatial[i]]}
        cell = {"n": {k: len(v) for k, v in sub.items()}, "acc": {}, "c5_minus_b0": {},
                "vlm_flag_disagreements": {"count": len(flag_diff),
                                           "rows": [[i, ref_q[i]] for i in flag_diff]}}
        for s, h in systems.items():
            cell["acc"][s] = {k: acc(h, v) for k, v in sub.items()}
        for gname in GENS.values():
            h = systems[f"C5 {gname}"]
            cell["c5_minus_b0"][gname] = {k: ci([int(h[i]) - int(hb[i]) for i in v], [cl[i] for i in v])
                                          for k, v in sub.items()}
        out[name] = cell
    (REPO / "results/analysis/a4_spatial_split.json").write_text(json.dumps(out, indent=1))
    md = ["# A4 (post hoc): spatial and non-spatial subsets, 2026 stack after D34", ""]
    for name, c in out.items():
        md += [f"## {name} (spatial n = {c['n']['spatial']}, non-spatial n = {c['n']['non-spatial']})", "",
               "| System | Spatial | Non-spatial |", "|---|---|---|"]
        md += [f"| {s} | {v['spatial']} | {v['non-spatial']} |" for s, v in c["acc"].items()]
        md += ["", "| C5 - B0 [95% CI] | Spatial | Non-spatial |", "|---|---|---|"]
        md += [f"| {g} | {v['spatial'][0]:+.2f} [{v['spatial'][1]:+.2f}, {v['spatial'][2]:+.2f}] | "
               f"{v['non-spatial'][0]:+.2f} [{v['non-spatial'][1]:+.2f}, {v['non-spatial'][2]:+.2f}] |"
               for g, v in c["c5_minus_b0"].items()]
        md.append("")
    (REPO / "results/tables/a4_spatial_split.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
