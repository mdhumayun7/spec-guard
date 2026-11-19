#!/usr/bin/env python
"""E19 second coding, step 2: agreement between the recorded codes and the second coder.

Inputs: results/e19/second_coder/sheet.tsv (filled), key.json, results/e19/taxonomy/{7B,DS}_codes.tsv.
Primary codes only (first applicable, E N A G D B P). Reports raw agreement and Cohen's kappa, overall
and per generator, with a 95 percent bootstrap interval over items (10,000 draws, seed 4), the
confusion matrix, and both coders' counts. No code in the taxonomy files is changed (E19 amendment 5).
Output: results/e19/second_coder/agreement.json. Usage: python scripts/e19_agreement.py
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SC = REPO / "results/e19/second_coder"
CODES = list("ENAGDBP")


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in CODES) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po


def boot(a, b, draws=10000, seed=4):
    rng = random.Random(seed); n = len(a); ks = []
    for _ in range(draws):
        idx = [rng.randrange(n) for _ in range(n)]
        ks.append(kappa([a[i] for i in idx], [b[i] for i in idx])[0])
    ks.sort()
    return round(ks[int(0.025 * draws)], 3), round(ks[int(0.975 * draws)], 3)


def main():
    key = {int(k): v for k, v in json.load(open(SC / "key.json")).items()}
    first = {}
    for gen in ("7B", "DS"):
        with open(REPO / f"results/e19/taxonomy/{gen}_codes.tsv") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                first[(gen, r["id"])] = r["code"].strip()
    second = {}
    with open(SC / "sheet.tsv") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            c = (r["code"] or "").strip().upper()
            assert c in CODES, f"item {r['item']}: code '{c}' is not one of {CODES}"
            second[int(r["item"])] = c
    assert sorted(second) == sorted(key) == list(range(1, 81)), "sheet must code all 80 items"
    out = {}
    for name, sel in (("all", lambda g: True), ("7B", lambda g: g == "7B"), ("DS", lambda g: g == "DS")):
        items = [i for i in sorted(key) if sel(key[i]["generator"])]
        a = [first[(key[i]["generator"], key[i]["sample_id"])] for i in items]
        b = [second[i] for i in items]
        k, po = kappa(a, b)
        out[name] = {"n": len(items), "raw_agreement_pct": round(100 * po, 2), "kappa": round(k, 3),
                     "kappa_ci95": boot(a, b), "first_counts": dict(Counter(a)), "second_counts": dict(Counter(b)),
                     "confusion_first_by_second": {c: dict(Counter(y for x, y in zip(a, b) if x == c)) for c in CODES
                                                   if c in a}}
        print(name, out[name]["n"], "agreement", out[name]["raw_agreement_pct"], "kappa", out[name]["kappa"],
              out[name]["kappa_ci95"])
    json.dump(out, open(SC / "agreement.json", "w"), indent=1)
    print("agreement.json written")


if __name__ == "__main__":
    main()
