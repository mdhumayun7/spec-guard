#!/usr/bin/env python
"""Single-request code-generation latency (batch 1), for the deployment track.

Reads results/latency/codegen_b1/*_programs.jsonl and the matching meta files written by
openref_codegen.py with --batch-size 1, where gen_latency_s is the wall time of one generate()
call for one query. The first 5 programs of each file are excluded as warm-up.
Output: results/latency/codegen_b1/summary.json.
"""
import glob, json, os, statistics
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
D = REPO / "results/latency/codegen_b1"
WARM = 5


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]


out = {}
for pf in sorted(glob.glob(str(D / "*_programs.jsonl"))):
    tag = os.path.basename(pf).replace("_programs.jsonl", "")
    meta = json.load(open(D / f"{tag}_meta.json"))
    assert meta["batch_size"] == 1, f"{tag}: batch {meta['batch_size']}"
    rows = [json.loads(l) for l in open(pf) if l.strip()]
    lat = [r["gen_latency_s"] for r in rows][WARM:]
    tok = [r["n_new_tokens"] for r in rows][WARM:]
    out[tag] = {"model": meta["model"], "prompt": meta["prompt"], "batch_size": 1,
                "n_programs": len(rows), "warmup_excluded": WARM, "n_timed": len(lat),
                "mean_s": round(statistics.mean(lat), 3), "median_s": round(statistics.median(lat), 3),
                "p90_s": round(q(lat, 0.9), 3), "max_s": round(max(lat), 3),
                "new_tokens_mean": round(statistics.mean(tok), 1),
                "s_per_new_token": round(sum(lat) / sum(tok), 4), "peak_mib": meta["peak_mib"]}
json.dump(out, open(D / "summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))
