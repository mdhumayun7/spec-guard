#!/usr/bin/env python
"""E6 calibration on OpenRef dev (E6 amendments 2 and 3). Offline, CPU, no model.

Inputs: results/e6/vlm_pass/dev_lim50_cands.jsonl (vlm find, first 50 per category),
results/e17/sam3_pass/dev_cands.jsonl (SAM 3, E17), results/e17/s1_qwen3vl/dev_lim20_preds.jsonl
(S1 smoke run, first 20 per category), results/e17/selection.json.
Output: results/e6/calibration_dev.json.

Reported, as registered: C-E6; per-call statistics (boxes per call, one-box share, parse
failures, token-limit hits) and the stop rule; ordinal target recall by find(template noun),
vlm against SAM 3 at the E17 tau; single first-box rank. Also S3 on both detectors and
full-query F1 on these dev samples, a dev preview only, not a test of H4.
Scoring uses scripts/openref_score.py; S2 and S3 use the frozen scripts/e17_offline.py.
"""
import collections, json, statistics, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import clip, iou, score_sample  # noqa: E402
from e17_offline import s2_all, s3  # noqa: E402


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def pct(x):
    return round(100.0 * sum(x) / len(x), 2) if x else None


def mean(x):
    return round(statistics.mean(x), 3) if x else None


def f1(row, boxes):
    return 100.0 * score_sample(row, boxes)["f1"]


def recall(boxes, row):
    W, H = row["width"], row["height"]
    gt = [clip(g, W, H) for g in row["gt"]]
    return sum(any(iou(g, clip(b, W, H)) >= 0.5 for b in boxes) for g in gt) / len(gt)


def main():
    man = {r["id"]: r for r in jl(REPO / "eval/sample_ids/openref_e17_dev.jsonl")}
    vlm = jl(REPO / "results/e6/vlm_pass/dev_lim50_cands.jsonl")
    V = {c["id"]: c for c in vlm}
    sam = {c["id"]: c for c in jl(REPO / "results/e17/sam3_pass/dev_cands.jsonl") if c["id"] in V}
    s1 = {r["id"]: r for r in jl(REPO / "results/e17/s1_qwen3vl/dev_lim20_preds.jsonl")}
    sel = json.load(open(REPO / "results/e17/selection.json"))
    tau, alpha, nms_thr = sel["tau"], sel["alpha"], sel["nms"]
    assert set(sam) == set(V), "SAM 3 pass does not cover the calibration samples"
    out = {"n_samples": len(vlm),
           "per_category": dict(collections.Counter(c["category"] for c in vlm)),
           "sam3_tau": tau, "s3_alpha": alpha, "s3_nms": nms_thr}

    # C-E6: find(full expression) through the vlm stack against S1
    rows = []
    for c in vlm:
        if c["id"] not in s1:
            continue
        m = man[c["id"]]; W, H = m["width"], m["height"]
        a = c["full"]["boxes"]
        b = [clip(x, W, H) for x in s1[c["id"]]["boxes"]]
        same = len(a) == len(b) and all(abs(u - v) <= 1.0 for p, q in zip(a, b) for u, v in zip(p, q))
        rows.append((c["category"], same, f1(m, a), f1(m, s1[c["id"]]["boxes"])))
    ce = {"n": len(rows), "identical_pct": pct([r[1] for r in rows]), "by_category": {}}
    for cat in sorted({r[0] for r in rows}):
        rr = [r for r in rows if r[0] == cat]
        fv, fs = statistics.mean(r[2] for r in rr), statistics.mean(r[3] for r in rr)
        ce["by_category"][cat] = {"n": len(rr), "identical_pct": pct([r[1] for r in rr]),
                                  "f1_vlm_full": round(fv, 2), "f1_s1": round(fs, 2),
                                  "f1_diff": round(fv - fs, 2)}
    ce["passed"] = bool(rows) and ce["identical_pct"] >= 80 and all(
        abs(v["f1_diff"]) <= 2 for v in ce["by_category"].values())
    out["C_E6"] = ce

    # per-call statistics and the registered stop rule
    calls = collections.defaultdict(list)
    for c in vlm:
        for q in ("full", "noun"):
            if q in c:
                calls[f"{q}/{c['category']}"].append(c[q])
    st, allnb = {}, []
    for k, qs in sorted(calls.items()):
        ok = [x for x in qs if x["error"] is None]
        nb = [len(x["boxes"]) for x in ok]
        allnb += nb
        st[k] = {"calls": len(qs), "errors": len(qs) - len(ok),
                 "unparsed": sum(not x.get("parsed", True) for x in ok),
                 "hit_max_new": sum(bool(x.get("hit_max_new")) for x in ok),
                 "mean_boxes": mean(nb), "median_boxes": statistics.median(nb) if nb else None,
                 "max_boxes": max(nb, default=0),
                 "one_box_pct": pct([n == 1 for n in nb]), "zero_box_pct": pct([n == 0 for n in nb])}
    out["calls"] = st
    out["one_box_pct_all_calls"] = pct([n == 1 for n in allnb])
    out["stop_rule_most_calls_one_box"] = out["one_box_pct_all_calls"] > 50
    out["mean_sample_latency_s"] = mean([c["latency_s"] for c in vlm])

    # ordinal: is the target among the find(template noun) candidates?
    ords = [c for c in vlm if c["category"] == "ordinal" and "noun" in c]
    assert all("noun" in sam[c["id"]] for c in ords), "template parse differs between passes"
    sam_kept = {c["id"]: [b for b, s in zip(sam[c["id"]]["noun"]["boxes"], sam[c["id"]]["noun"]["scores"])
                          if s >= tau] for c in ords}
    out["ordinal_target_recall"] = {
        "n": len(ords),
        "vlm_pct": round(100 * statistics.mean(recall(c["noun"]["boxes"], man[c["id"]]) for c in ords), 2),
        "sam3_pct": round(100 * statistics.mean(recall(sam_kept[c["id"]], man[c["id"]]) for c in ords), 2),
        "vlm_mean_boxes": mean([len(c["noun"]["boxes"]) for c in ords]),
        "sam3_mean_boxes_at_tau": mean([len(sam_kept[c["id"]]) for c in ords])}

    # single: does the first returned box carry the target when any box does?
    sing = [c for c in vlm if c["category"] == "single"]
    anym = [c for c in sing if recall(c["full"]["boxes"], man[c["id"]]) > 0]
    out["single_rank"] = {"n": len(sing), "any_box_matches": len(anym),
                          "first_box_matches_given_any_pct": pct(
                              [recall(c["full"]["boxes"][:1], man[c["id"]]) > 0 for c in anym]),
                          "mean_boxes": mean([len(c["full"]["boxes"]) for c in sing])}

    # dev preview: S3 on both detectors, split by template clauses; full-query F1
    prev = {}
    for name, src, t in (("s3_vlm", V, 0.0), ("s3_sam3", sam, tau)):
        vals = collections.defaultdict(list)
        for c in ords:
            v = f1(man[c["id"]], s3(src[c["id"]], t, alpha, nms_thr))
            vals["all"].append(v)
            vals[f"{len(c['template']['clauses'])}_clause"].append(v)
        prev[name] = {k: {"n": len(v), "f1": round(statistics.mean(v), 2)} for k, v in sorted(vals.items())}
    for cat in ("ordinal", "multi", "single"):
        cs = [c for c in vlm if c["category"] == cat]
        prev.setdefault("full_query_f1", {})[cat] = {
            "n": len(cs),
            "vlm_find_full": round(statistics.mean(f1(man[c["id"]], c["full"]["boxes"]) for c in cs), 2),
            "sam3_s2_all": round(statistics.mean(f1(man[c["id"]], s2_all(sam[c["id"]], tau)) for c in cs), 2)}
    out["dev_preview_not_a_test"] = prev

    dest = REPO / "results/e6/calibration_dev.json"
    json.dump(out, open(dest, "w"), indent=1)
    print(json.dumps(out, indent=1))
    print("C-E6 PASSED" if ce["passed"] else "C-E6 FAILED")
    print("STOP RULE TRIGGERED" if out["stop_rule_most_calls_one_box"] else "stop rule not triggered")


if __name__ == "__main__":
    main()
