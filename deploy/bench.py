#!/usr/bin/env python
"""D1 latency table and parity control (roadmap Sections 16.6 and 16.3).

100 fixed OpenRef test rows of the E28 manifest, drawn with seed 4: 25 ordinal (template phrasing),
25 ordinal paraphrases, 25 multi-target, 25 single-target. Each row is answered by deploy/pipeline.py
exactly as the demo answers it (no fallback, no VLM), then once more with the Qwen3-VL-8B comparison
to time it.
Latency (Section 16.6): cold start, end-to-end and per-stage mean and median, peak GPU memory.
Parity (Section 16.3, the demo and the paper must not disagree), against the archived E28 run:
  - normaliser line identical to results/e28/norm/e28_test_normalised.jsonl;
  - route identical to results/e28/e28_test_routes.jsonl (amended route);
  - answer boxes identical (to 0.5 px) to the archived execution of the same route: the E28 template
    execution for route T; the E25 or E27 C5-G Qwen execution for route P.
Route P regenerates the program in the specguard environment, while the archived programs were
generated in the vipergpt environment with another transformers version; bf16 generation is not
bit-reproducible across versions (D28), so P-route parity is reported, not required.
Outputs: results/deploy/d1_bench.json and results/tables/d1_latency.md.
Usage: python deploy/bench.py [--n-per-group 25]
"""
import argparse
import json
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "deploy"))
from pipeline import Pipeline, git_commit, load_config  # noqa: E402


def boxes(path):
    return {x["id"]: x["boxes"] for x in map(json.loads, open(path))}


def same(a, b, tol=0.5):
    return len(a) == len(b) and all(all(abs(u - v) <= tol for u, v in zip(x, y)) for x, y in zip(a, b))


def stats(v):
    return {"mean": round(statistics.mean(v), 1), "median": round(statistics.median(v), 1), "n": len(v)} if v else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per-group", type=int, default=25)
    a = ap.parse_args()
    from PIL import Image
    cfg = load_config()
    rows = [json.loads(l) for l in open(REPO / "eval/sample_ids/openref_e28_test.jsonl")]
    groups = {"ordinal template": [r for r in rows if r["source"] == "e17" and r["category"] == "ordinal"],
              "ordinal paraphrase": [r for r in rows if r["source"] == "e27"],
              "multi-target": [r for r in rows if r["category"] == "multi"],
              "single-target": [r for r in rows if r["category"] == "single"]}
    rng = random.Random(4)
    pick = {g: rng.sample(v, a.n_per_group) for g, v in groups.items()}
    norm = {x["id"]: x["normalised"] for x in map(json.loads, open(REPO / "results/e28/norm/e28_test_normalised.jsonl"))}
    route = {x["id"]: x["route"] for x in map(json.loads, open(REPO / "results/e28/e28_test_routes.jsonl"))}
    arch = {**boxes(REPO / "results/e25/programs/test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl"),
            **boxes(REPO / "results/e27/programs/e27_test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl")}
    tex = boxes(REPO / "results/e28/programs/e28_test_template_exec_tau0.40_grp.jsonl")

    pipe = Pipeline(cfg, with_vlm=True)
    recs = []
    for g, rs in pick.items():
        for r in rs:
            pil = Image.open(Path(cfg["data_root"]) / r["image"]).convert("RGB")
            rec = pipe.run(pil, r["expression"])
            ref = tex.get(r["id"]) if route[r["id"]] == "T" else arch[r["id"]]
            rec_v = pipe.run(pil, r["expression"], compare_vlm=True)
            recs.append({"id": r["id"], "group": g, "route": rec["route"], "total_ms": rec["total_ms"],
                         "stages_ms": rec["stages_ms"], "peak_gpu_mib": rec["peak_gpu_mib"],
                         "vlm_ms": rec_v["stages_ms"].get("vlm"),
                         "parity_normaliser": rec["normalised"] == norm[r["id"]],
                         "parity_route": rec["route"] == route[r["id"]],
                         "parity_boxes": ref is not None and same(rec["answer_boxes"], ref)})
            print(f"{len(recs):3d} {g:20s} route {rec['route']} {rec['total_ms']:.0f} ms "
                  f"parity n/r/b {recs[-1]['parity_normaliser']}/{recs[-1]['parity_route']}/{recs[-1]['parity_boxes']}", flush=True)

    out = {"commit": git_commit(), "cold_start_s": pipe.cold, "n": len(recs), "groups": {}}
    for g in list(pick) + ["all"]:
        rs = [x for x in recs if g == "all" or x["group"] == g]
        stage_names = sorted({k for x in rs for k in x["stages_ms"]})
        out["groups"][g] = {
            "end_to_end_ms": stats([x["total_ms"] for x in rs]),
            "stages_ms": {k: stats([x["stages_ms"][k] for x in rs if k in x["stages_ms"]]) for k in stage_names},
            "qwen3vl_ms": stats([x["vlm_ms"] for x in rs if x["vlm_ms"] is not None]),
            "route_T": sum(x["route"] == "T" for x in rs),
            "peak_gpu_mib_max": max(x["peak_gpu_mib"] for x in rs),
            "parity": {k: sum(x[f"parity_{k}"] for x in rs) for k in ("normaliser", "route", "boxes")},
            "parity_boxes_route_T": [sum(x["parity_boxes"] for x in rs if x["route"] == "T"), sum(x["route"] == "T" for x in rs)],
        }
    out["records"] = recs
    (REPO / "results/deploy").mkdir(parents=True, exist_ok=True)
    json.dump(out, open(REPO / "results/deploy/d1_bench.json", "w"), indent=1)

    md = ["# D1 latency and parity (generated from results/deploy/d1_bench.json)", "",
          f"Code version {out['commit']}. Cold start (s): {out['cold_start_s']}. One H100 NVL shard allocation; "
          "mean / median over the rows of each group.", "",
          "| Group | n | Route T | End-to-end ms | Normaliser ms | Program ms | Execution ms | Qwen3-VL-8B ms | Peak GPU MiB | Parity normaliser | Parity route | Parity boxes (route T) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for g, v in out["groups"].items():
        st = v["stages_ms"]
        f = lambda s: f"{s['mean']:.0f} / {s['median']:.0f}" if s else "-"
        md.append(f"| {g} | {v['end_to_end_ms']['n']} | {v['route_T']} | {f(v['end_to_end_ms'])} | {f(st.get('normaliser'))} | "
                  f"{f(st.get('program'))} | {f(st.get('execution'))} | {f(v['qwen3vl_ms'])} | {v['peak_gpu_mib_max']} | "
                  f"{v['parity']['normaliser']} | {v['parity']['route']} | {v['parity_boxes_route_T'][0]} of {v['parity_boxes_route_T'][1]} |")
    md += ["", "Parity is measured against the archived E28 run. Route-T answers are deterministic given the normaliser line; "
           "route-P programs are regenerated in another transformers version and are reported, not required, to match (D28)."]
    (REPO / "results/tables").mkdir(exist_ok=True)
    (REPO / "results/tables/d1_latency.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
