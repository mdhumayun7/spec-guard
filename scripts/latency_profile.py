#!/usr/bin/env python
"""Per-query execution latency and peak GPU memory for one perception stack.

Runs the unmodified executor (specguard.eval.execute_refcoco.main) on the first N samples
of RefCOCO testA with archived programs, and times every call to execute_program with CUDA
synchronisation before and after. The first --warmup calls are excluded from the statistics.
Peak memory is torch.cuda.max_memory_allocated() of this process (perception models plus
execution; no code generator is loaded). Writes results/latency/latency_<stack>.json.

  STACK=modern python scripts/latency_profile.py --stack modern --programs <file> --n 105
"""
import argparse, json, os, statistics, sys, time
from pathlib import Path

T_START = time.perf_counter()
import torch
import specguard.eval.execute_refcoco as ER

REPO = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", required=True, choices=["legacy", "modern"])
    ap.add_argument("--programs", required=True)
    ap.add_argument("--n", type=int, default=105)
    ap.add_argument("--warmup", type=int, default=5)
    a = ap.parse_args()
    if os.environ.get("STACK") != a.stack:
        sys.exit(f"[FATAL] environment STACK={os.environ.get('STACK')} but --stack {a.stack}")

    times, first = [], {}
    import importlib
    targets = []
    for name in ("specguard.api.executor", "specguard.pipeline.executor", "specguard.eval.execute_refcoco"):
        try:
            m = importlib.import_module(name)
        except ImportError:
            continue
        if hasattr(m, "execute_program"):
            targets.append(m)
    if not targets:
        sys.exit("[FATAL] execute_program not found in any candidate module")
    orig = targets[0].execute_program

    def timed(*args, **kw):
        if "t" not in first:
            first["t"] = time.perf_counter()
        torch.cuda.synchronize()
        t = time.perf_counter()
        r = orig(*args, **kw)
        torch.cuda.synchronize()
        times.append(time.perf_counter() - t)
        return r

    for m in targets:
        m.execute_program = timed
    print("[latency] timing execute_program in:", [m.__name__ for m in targets], flush=True)
    torch.cuda.reset_peak_memory_stats()
    sys.argv = ["execute_refcoco", "--programs", a.programs, "--version", "refcoco",
                "--split", "testA", "--max-samples", str(a.n), "--timeout", "300",
                "--tag", f"latency_{a.stack}"]
    ER.main()

    if len(times) <= a.warmup:
        sys.exit(f"[FATAL] only {len(times)} timed calls")
    s = times[a.warmup:]
    q = statistics.quantiles(s, n=10)
    out = {
        "stack": a.stack, "programs": Path(a.programs).name, "n_timed": len(times),
        "warmup_excluded": a.warmup, "n_stats": len(s),
        "mean_s": round(statistics.mean(s), 4), "median_s": round(statistics.median(s), 4),
        "p90_s": round(q[8], 4), "min_s": round(min(s), 4), "max_s": round(max(s), 4),
        "first_call_s": round(times[0], 4),
        "start_to_first_call_s": round(first["t"] - T_START, 2),
        "peak_gpu_mib": round(torch.cuda.max_memory_allocated() / 2**20, 1),
        "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__,
        "slurm_job": os.environ.get("SLURM_JOB_ID"), "node": os.uname().nodename,
        "per_call_s": [round(t, 4) for t in times],
    }
    d = REPO / "results/latency"
    d.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(d / f"latency_{a.stack}.json", "w"), indent=1)
    print(f"[latency] {a.stack}: mean {out['mean_s']}s  median {out['median_s']}s  p90 {out['p90_s']}s  "
          f"first call {out['first_call_s']}s  start-to-first {out['start_to_first_call_s']}s  "
          f"peak {out['peak_gpu_mib']} MiB  on {out['gpu']}")


if __name__ == "__main__":
    main()
