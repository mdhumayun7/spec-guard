#!/usr/bin/env python3
"""What the generated programs actually ask the perception module for.

The prompt ladder's effect can be measured in the program text alone, with
no GPU, no executor and no perception model: each condition is characterised
by the arguments its programs pass to find(). Phase 1 reported that programs
reduce the query to bare nouns; this script measures that per condition, so
the claim is not carried over from one condition to all of them.

Arguments are extracted from the program source rather than from the calls
field, which records method names only.

Usage:
  python scripts/find_argument_stats.py
"""
import collections
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROGS = REPO / "results" / "phase1_programs"
OUT = REPO / "results" / "phase2a_argstats"

FIND = re.compile(r"""\.find\(\s*(['"])(.*?)\1""", re.S)
COND = {"base": "C1", "grounding": "C2", "depth": "C3",
        "depth_cond": "C4", "depth_desc": "C5"}


def parse_name(name):
    body = name[name.find("m1_") + 3:].replace("_greedy.jsonl", "")
    for suffix in ("depth_desc", "depth_cond", "grounding", "depth", "base"):
        if body.endswith("_" + suffix):
            rest = body[: -len(suffix) - 1]
            ds, gen = rest.split("_", 1)[0], rest.split("_", 2)[-1]
            return ds, gen, COND[suffix]
    return None


def main():
    rows = []
    for f in sorted(PROGS.glob("*.jsonl")):
        meta = parse_name(f.name)
        if meta is None:
            print(f"  skipped, name not parsed: {f.name}")
            continue
        ds, gen, cond = meta
        recs = [json.loads(l) for l in open(f)]
        calls = one = eq = words = nocall = 0
        for r in recs:
            args = [m.group(2) for m in FIND.finditer(str(r.get("program", "")))]
            if not args:
                nocall += 1
                continue
            q = str(r.get("query", "")).strip().lower()
            for a in args:
                calls += 1
                w = len(a.split())
                words += w
                one += (w == 1)
                eq += (a.strip().lower() == q)
        rows.append({"dataset": ds, "generator": gen, "condition": cond,
                     "programs": len(recs), "find_calls": calls,
                     "no_call_programs": nocall,
                     "single_word_pct": round(100 * one / calls, 1) if calls else None,
                     "mean_words": round(words / calls, 2) if calls else None,
                     "equals_query_pct": round(100 * eq / calls, 1) if calls else None,
                     "calls_per_program": round(calls / len(recs), 2),
                     "file": f.name})

    rows.sort(key=lambda r: (r["generator"], r["dataset"], r["condition"]))
    hdr = (f"{'generator':24s} {'dataset':9s} {'cond':5s} {'1-word':>7s} "
           f"{'words':>6s} {'=query':>7s} {'no-call':>8s} {'calls/prog':>11s}")
    print(hdr)
    print("-" * len(hdr))
    last = None
    for r in rows:
        if last and last != (r["generator"], r["dataset"]):
            print()
        last = (r["generator"], r["dataset"])
        print(f"{r['generator']:24s} {r['dataset']:9s} {r['condition']:5s} "
              f"{r['single_word_pct']:6.1f}% {r['mean_words']:6.2f} "
              f"{r['equals_query_pct']:6.1f}% {r['no_call_programs']:8d} "
              f"{r['calls_per_program']:11.2f}")

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "find_argument_stats.json", "w") as fh:
        json.dump(rows, fh, indent=2)
    print(f"\n{len(rows)} cells written to results/phase2a_argstats/find_argument_stats.json")


if __name__ == "__main__":
    main()
