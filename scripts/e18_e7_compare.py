#!/usr/bin/env python
"""E18 steps 2 and 3: an E7 cell before and after D34, against the corrected baseline.

  python scripts/e18_e7_compare.py --cell c5_ds_refcoco --programs <programs.jsonl>

Reads
  pre  : results/phase2a_e7/records/e7_modern_<cell>_records.jsonl   (archived, pre-D34)
  post : outputs/runs/*__m2_e7_modern_d34_<cell>/records.jsonl         (newest match)
  B0   : results/phase2a_e14/e14_modern_<ds>_test.jsonl  (corrected B0: top detection,
         unconditional; D33)
and
  1. P1 control: programs that read no crop pixels (d34_impact_audit.classify) must give the
     same kind and box before and after D34; stops otherwise;
  2. accuracy at IoU 0.5 before and after D34, and the paired difference;
  3. post-D34 program minus corrected B0, paired, cluster bootstrap by ref_id (10,000 draws,
     seed 4), the Phase 2A protocol;
  4. writes results/e18_e7/<cell>_compare.json.
"""
import argparse, glob, json, random, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from d34_impact_audit import classify  # noqa: E402

DS_KEY = {"refcoco": "refcoco", "refcocop": "refcocop", "refcocog": "refcocog"}


def iou(a, b):
    ix = min(a[2], b[2]) - max(a[0], b[0]); iy = min(a[3], b[3]) - max(a[1], b[1])
    if ix <= 0 or iy <= 0:
        return 0.0
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def recs(path):
    return {int(json.loads(l)["index"]): json.loads(l) for l in open(path) if l.strip()}


def cluster_ci(diff, cluster, draws=10000, seed=4):
    groups = {}
    for i, c in cluster.items():
        groups.setdefault(c, []).append(i)
    keys = sorted(groups)
    rng = random.Random(seed)
    n = len(diff)
    vals = []
    for _ in range(draws):
        s = cnt = 0
        for _ in keys:
            g = groups[keys[rng.randrange(len(keys))]]
            s += sum(diff[i] for i in g); cnt += len(g)
        vals.append(s / cnt)
    vals.sort()
    return 100 * sum(diff.values()) / n, 100 * vals[int(0.025 * draws)], 100 * vals[int(0.975 * draws) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", required=True, help="e.g. c5_ds_refcoco")
    ap.add_argument("--programs", required=True)
    ap.add_argument("--draws", type=int, default=10000)
    ap.add_argument("--stack", default="modern", choices=["modern", "legacy"])
    ap.add_argument("--p1-documented", type=int, nargs="*", default=[],
                    help="indices whose P1 change has a documented cause other than D34 "
                         "(set-order nondeterminism, research log 2026-11-14); recorded in the output")
    a = ap.parse_args()
    ds = a.cell.split("_")[-1]
    pre = recs(REPO / f"results/phase2a_e7/records/e7_{a.stack}_{a.cell}_records.jsonl")
    cands = sorted(glob.glob(str(REPO / f"outputs/runs/*__m2_e7_{a.stack}_d34_{a.cell}/records.jsonl")))
    if not cands:
        sys.exit(f"[FATAL] no post-D34 run for {a.cell}")
    post = recs(cands[-1])
    b0 = recs(REPO / f"results/phase2a_e14/e14_{a.stack}_{DS_KEY[ds]}_test.jsonl")
    progs = [json.loads(l) for l in open(a.programs)]
    if not (set(pre) == set(post) == set(b0) == set(range(len(progs)))):
        sys.exit(f"[FATAL] index sets differ: pre {len(pre)} post {len(post)} b0 {len(b0)} programs {len(progs)}")
    for i in pre:
        if not (pre[i]["query"] == post[i]["query"] == progs[i]["query"] == b0[i]["query"]):
            sys.exit(f"[FATAL] query mismatch at index {i}")
        if [round(v, 3) for v in pre[i]["gt_xyxy"]] != [round(v, 3) for v in b0[i]["gt_xyxy"]]:
            sys.exit(f"[FATAL] ground truth mismatch at index {i}")

    nc = [i for i in pre if not any(classify(progs[i]["program"]))]
    same = lambda i: pre[i]["kind"] == post[i]["kind"] and pre[i]["pred_xyxy"] == post[i]["pred_xyxy"]
    bad_all = [i for i in nc if not same(i)]
    documented = [int(i) for i in bad_all if int(i) in set(a.p1_documented)]
    bad = [i for i in bad_all if int(i) not in set(a.p1_documented)]
    if documented:
        print(f"P1 documented exceptions, cause other than D34: {documented}")
    print(f"P1 control: {len(nc)} programs read no crop pixels; changed after D34: {len(bad)}")
    zs = lambda E: sum(1 for x in E.values() if x.get("error") and "zero-size" in x["error"])
    print(f"crop-dependent: {len(pre) - len(nc)}; zero-size errors pre {zs(pre)} post {zs(post)}")
    if bad:
        for i in bad[:5]:
            print("   CHANGED", i, pre[i]["kind"], "->", post[i]["kind"], (pre[i].get("error") or "")[:80])
        sys.exit("[STOP] P1 failed: inspect before reporting")

    hit = lambda r: 1.0 if r["iou"] >= 0.5 else 0.0
    b0hit = {i: (1.0 if b0[i]["top1_pred"] and iou(b0[i]["top1_pred"], b0[i]["gt_xyxy"]) >= 0.5 else 0.0) for i in b0}
    cluster = {i: b0[i]["ref_id"] for i in b0}
    n = len(pre)
    acc = lambda d: 100 * sum(d.values()) / n
    pre_h = {i: hit(pre[i]) for i in pre}; post_h = {i: hit(post[i]) for i in post}
    d_pp = cluster_ci({i: post_h[i] - pre_h[i] for i in pre}, cluster, a.draws)
    d_b0 = cluster_ci({i: post_h[i] - b0hit[i] for i in pre}, cluster, a.draws)
    d_b0_pre = cluster_ci({i: pre_h[i] - b0hit[i] for i in pre}, cluster, a.draws)
    res = {"cell": a.cell, "n": n, "clusters": len(set(cluster.values())), "post_run": cands[-1],
           "p1_control_programs": len(nc), "p1_changed": 0, "p1_documented_exceptions": documented,
           "acc_pre": acc(pre_h), "acc_post": acc(post_h), "acc_corrected_b0": acc(b0hit),
           "post_minus_pre": d_pp, "post_minus_b0": d_b0, "pre_minus_b0": d_b0_pre,
           "zero_size_pre": zs(pre), "zero_size_post": zs(post)}
    out = REPO / "results/e18_e7"
    out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out / (f"{a.cell}_compare.json" if a.stack == "modern" else f"legacy_{a.cell}_compare.json"), "w"), indent=1)
    f = lambda t: f"{t[0]:+.2f} ({t[1]:+.2f}, {t[2]:+.2f})"
    print(f"{a.cell}: acc pre {res['acc_pre']:.2f}  post {res['acc_post']:.2f}  corrected B0 {res['acc_corrected_b0']:.2f}")
    print(f"  post - pre           {f(d_pp)}")
    print(f"  pre  - corrected B0  {f(d_b0_pre)}")
    print(f"  post - corrected B0  {f(d_b0)}")


if __name__ == "__main__":
    main()
