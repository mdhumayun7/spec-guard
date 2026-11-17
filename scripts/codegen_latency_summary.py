#!/usr/bin/env python
"""Code-generation latency from archived OpenRef test generations (no GPU).

gen_latency_s in each programs file is the wall time of one generate() call divided by the
number of programs in its batch, so it is a per-program cost at that batch size (throughput),
not the latency of a single request. Batch size, prompt and peak memory come from the meta file.
Output: results/latency/codegen_latency_archived.json.
"""
import json, statistics, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
D = REPO / "results/e17/s4_programs"
TAGS = ["test_7B_depth_desc_c5l_greedy", "test_DeepSeek-Coder-V2-Lite_depth_desc_c5l_greedy",
        "test_7B_depth_desc_c5o_greedy", "test_DeepSeek-Coder-V2-Lite_depth_desc_c5o_greedy"]


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]


out = {}
for t in TAGS:
    pf, mf = D / f"{t}_programs.jsonl", D / f"{t}_meta.json"
    if not pf.exists() or not mf.exists():
        print("missing", t); continue
    rows = [json.loads(l) for l in open(pf) if l.strip()]
    meta = json.load(open(mf))
    lat = [r["gen_latency_s"] for r in rows if "gen_latency_s" in r]
    tok = [r["n_new_tokens"] for r in rows if "n_new_tokens" in r]
    out[t] = {"model": meta["model"], "prompt": meta["prompt"], "batch_size": meta["batch_size"],
              "max_new_tokens": meta["max_new_tokens"], "peak_mib": meta["peak_mib"],
              "elapsed_s_job": meta.get("elapsed_s_this_run"), "n_programs": len(rows),
              "n_with_latency": len(lat),
              "per_program_s_mean": round(statistics.mean(lat), 3) if lat else None,
              "per_program_s_median": round(statistics.median(lat), 3) if lat else None,
              "per_program_s_p90": round(q(lat, 0.9), 3) if lat else None,
              "new_tokens_mean": round(statistics.mean(tok), 1) if tok else None,
              "hit_max_new": sum(bool(r.get("hit_max_new")) for r in rows)}
dest = REPO / "results/latency/codegen_latency_archived.json"
dest.parent.mkdir(parents=True, exist_ok=True)
json.dump(out, open(dest, "w"), indent=1)
print(json.dumps(out, indent=1))
