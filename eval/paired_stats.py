"""
eval/paired_stats.py
Paired comparison of two conditions from archived records.jsonl files.
Joins on index (query equality asserted), reports accuracy at IoU>=0.5 with
bootstrap 95% CIs, the paired difference with a bootstrap CI, and an exact
McNemar test. Subsets come from the handover lexicon applied to the query text.
Every number printed or saved is computed from the records files given.
"""
import argparse, json, math, os, re, sys
import numpy as np

LEX = ["left", "right", "behind", "in front", "front", "above", "below", "under",
       "underneath", "on top", "top", "beneath", "next to", "beside", "near",
       "nearest", "closest", "farthest", "closer", "between", "around", "middle",
       "center", "corner", "side", "back", "far", "facing", "over", "across"]
REL = re.compile(r"\b(" + "|".join(re.escape(w) for w in LEX) + r")\b", re.I)
# spatial counts produced by codegen_analysis.is_spatial on full testA
EXPECT_SPATIAL = {5657: 3014, 5726: 594, 9602: 3453}


def load(path):
    recs = [json.loads(l) for l in open(path)]
    recs.sort(key=lambda r: r["index"])
    return recs


def correct(r):
    return 1 if (r.get("iou") is not None and r["iou"] >= 0.5) else 0


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1))
    return min(1.0, 2 * tail / 2 ** n)


def boot(a, b, B=10000, seed=0, chunk=500):
    rng = np.random.default_rng(seed)
    n = len(a)
    ma, mb = [], []
    done = 0
    while done < B:
        m = min(chunk, B - done)
        idx = rng.integers(0, n, size=(m, n))
        ma.append(a[idx].mean(axis=1))
        mb.append(b[idx].mean(axis=1))
        done += m
    ma = np.concatenate(ma)
    mb = np.concatenate(mb)
    return ma, mb, mb - ma


def boot_cluster(a, b, ref, B=10000, seed=0, chunk=200):
    uniq, inv = np.unique(ref, return_inverse=True)
    K = len(uniq)
    sa = np.bincount(inv, weights=a, minlength=K)
    sb = np.bincount(inv, weights=b, minlength=K)
    cnt = np.bincount(inv, minlength=K).astype(float)
    rng = np.random.default_rng(seed)
    ma, mb, done = [], [], 0
    while done < B:
        m = min(chunk, B - done)
        idx = rng.integers(0, K, size=(m, K))
        den = cnt[idx].sum(axis=1)
        ma.append(sa[idx].sum(axis=1) / den)
        mb.append(sb[idx].sum(axis=1) / den)
        done += m
    ma = np.concatenate(ma)
    mb = np.concatenate(mb)
    return ma, mb, mb - ma


def ci(x):
    lo, hi = np.percentile(x, [2.5, 97.5])
    return round(float(lo) * 100, 2), round(float(hi) * 100, 2)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--label-a", default="A")
    p.add_argument("--label-b", default="B")
    p.add_argument("--expect-a", type=float)
    p.add_argument("--expect-b", type=float)
    p.add_argument("--boot", type=int, default=10000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--cluster", action="store_true", help="also report ref_id cluster-bootstrap CIs")
    p.add_argument("--out", required=True)
    g = p.parse_args()

    ra, rb = load(g.a), load(g.b)
    assert len(ra) == len(rb), ("length mismatch", len(ra), len(rb))
    bad = [i for i in range(len(ra)) if ra[i]["query"] != rb[i]["query"]]
    assert not bad, ("query mismatch at", bad[:5])
    n = len(ra)
    print("index join verified on", n, "samples")

    ca = np.array([correct(r) for r in ra], dtype=float)
    cb = np.array([correct(r) for r in rb], dtype=float)
    sp = np.array([bool(REL.search(r["query"])) for r in ra])

    fail = False
    if n in EXPECT_SPATIAL and int(sp.sum()) != EXPECT_SPATIAL[n]:
        print("GATE FAIL: spatial count", int(sp.sum()), "expected", EXPECT_SPATIAL[n])
        fail = True
    for lab, arr, exp in [(g.label_a, ca, g.expect_a), (g.label_b, cb, g.expect_b)]:
        got = round(float(arr.mean()) * 100, 2)
        if exp is not None and abs(got - exp) > 0.006:
            print("GATE FAIL:", lab, "accuracy", got, "expected", exp)
            fail = True
    if fail:
        print("Gate failed: do not use these numbers.")
        sys.exit(1)
    print("gates passed (spatial count, both accuracies)")

    refs = None
    if g.cluster:
        import csv
        man = {5657: "eval/sample_ids/refcoco_testA_full_fileorder.tsv",
               5726: "eval/sample_ids/refcocop_testA_full_fileorder.tsv", 9602: "eval/sample_ids/refcocog_test_full_fileorder.tsv"}.get(n)
        assert man, ("no manifest for n", n)
        rows = list(csv.reader(open(man), delimiter="\t"))[1:]
        assert len(rows) == n
        assert all(rows[i][2] == ra[i]["query"] for i in range(n)), "manifest query mismatch"
        refs = np.array([r[1] for r in rows])
        print("cluster mode: ref_id clusters from", man)

    res = {"a": g.a, "b": g.b, "label_a": g.label_a, "label_b": g.label_b,
           "n": n, "boot": g.boot, "seed": g.seed, "subsets": {}}
    masks = {"all": np.ones(n, bool), "spatial": sp, "non_spatial": ~sp}
    for name, m in masks.items():
        a, b = ca[m], cb[m]
        ma, mb, d = boot(a, b, g.boot, g.seed)
        nb = int(((a == 1) & (b == 0)).sum())   # A right, B wrong
        nc = int(((a == 0) & (b == 1)).sum())   # A wrong, B right
        row = {"n": int(m.sum()),
               "acc_a": round(float(a.mean()) * 100, 2), "ci_a": ci(ma),
               "acc_b": round(float(b.mean()) * 100, 2), "ci_b": ci(mb),
               "diff_b_minus_a": round(float(b.mean() - a.mean()) * 100, 2),
               "ci_diff": ci(d),
               "a_only_correct": nb, "b_only_correct": nc,
               "mcnemar_exact_p": mcnemar_exact(nb, nc)}
        res["subsets"][name] = row
        print(name.ljust(12), "n=%d" % row["n"],
              g.label_a, row["acc_a"], row["ci_a"],
              g.label_b, row["acc_b"], row["ci_b"],
              "diff", row["diff_b_minus_a"], row["ci_diff"],
              "b/c=%d/%d" % (nb, nc), "p=%.3g" % row["mcnemar_exact_p"])
        if g.cluster:
            cma, cmb, cd = boot_cluster(a, b, refs[m], g.boot, g.seed)
            row["n_clusters"] = int(len(np.unique(refs[m])))
            row["cluster_ci_a"] = ci(cma)
            row["cluster_ci_b"] = ci(cmb)
            row["cluster_ci_diff"] = ci(cd)
            print("   cluster CI (ref_id, K=%d): a %s  b %s  diff %s   [McNemar p above is per-sentence]" % (
                row["n_clusters"], row["cluster_ci_a"], row["cluster_ci_b"], row["cluster_ci_diff"]))

    os.makedirs(os.path.dirname(g.out) or ".", exist_ok=True)
    json.dump(res, open(g.out, "w"), indent=1)
    print("written", g.out)


if __name__ == "__main__":
    main()
