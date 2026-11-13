#!/usr/bin/env python
"""Paired comparison of two E17 systems on one category, from per-sample score files.

Joins the two *_score_per_sample.jsonl files by id (aborts unless the id sets match
exactly for the category), and reports mean F1 of each, the paired difference A - B, and
a 95% bootstrap interval for the difference, resampling samples (each test image is
unique), 10,000 draws, seed 4, as pre-registered in E17. Also counts samples where only
A, only B, both or neither score F1 = 1 (exact for single-target categories).

  python scripts/e17_paired.py --a results/e17/s3_rule/test_score_per_sample.jsonl \
      --b results/e17/s1_qwen3vl/test_score_per_sample.jsonl --cat ordinal --name-a S3 --name-b S1
"""
import argparse, json, random, sys


def load(path, cat):
    out = {}
    for l in open(path):
        r = json.loads(l)
        if r["category"] == cat:
            out[r["id"]] = r["f1"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    ap.add_argument("--cat", required=True)
    ap.add_argument("--name-a", default="A"); ap.add_argument("--name-b", default="B")
    ap.add_argument("--draws", type=int, default=10000); ap.add_argument("--seed", type=int, default=4)
    ap.add_argument("--out")
    a = ap.parse_args()
    A, B = load(a.a, a.cat), load(a.b, a.cat)
    if set(A) != set(B) or not A:
        sys.exit(f"[FATAL] id sets differ or empty: |A|={len(A)} |B|={len(B)} |A^B|={len(set(A) ^ set(B))}")
    ids = sorted(A)
    d = [A[i] - B[i] for i in ids]
    n = len(d)
    rng = random.Random(a.seed)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(a.draws))
    lo, hi = ms[int(0.025 * a.draws)], ms[int(0.975 * a.draws) - 1]
    ca = sum(1 for i in ids if A[i] == 1.0); cb = sum(1 for i in ids if B[i] == 1.0)
    both = sum(1 for i in ids if A[i] == 1.0 and B[i] == 1.0)
    res = {"category": a.cat, "n": n, "a": a.name_a, "b": a.name_b,
           "f1_a": 100 * sum(A.values()) / n, "f1_b": 100 * sum(B.values()) / n,
           "diff": 100 * sum(d) / n, "ci95": [100 * lo, 100 * hi],
           "only_a": ca - both, "only_b": cb - both, "both": both, "neither": n - ca - cb + both,
           "draws": a.draws, "seed": a.seed, "files": [a.a, a.b]}
    print(f"{a.cat} n={n}: {a.name_a} {res['f1_a']:.2f}  {a.name_b} {res['f1_b']:.2f}  "
          f"diff {res['diff']:+.2f} (95% CI {res['ci95'][0]:+.2f}, {res['ci95'][1]:+.2f})  "
          f"only_{a.name_a} {res['only_a']} only_{a.name_b} {res['only_b']} both {both} neither {res['neither']}")
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
