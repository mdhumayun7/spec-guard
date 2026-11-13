#!/usr/bin/env python
"""E17 scorer: per-sample F1 at IoU 0.5 for OpenRef (arXiv 2605.25706).

F1_i = 2 TP_i / (2 TP_i + FP_i + FN_i), averaged over samples.
Matching: one-to-one, greedy by descending IoU; a pair counts only if IoU >= 0.5.
Boxes are [x0, y0, x1, y1] in pixels. GT and predicted boxes are clipped to the image
before IoU; a box with zero area after clipping can never be matched.
A sample with no GT and no prediction scores 1; with no GT but a prediction scores 0
(only relevant if the None category is ever added; E17 excludes it).

Usage:
  python scripts/openref_score.py --manifest eval/sample_ids/openref_e17_test.jsonl \
      --pred results/e17/<system>/preds.jsonl --out results/e17/<system>/score.json
Prediction file: one JSON object per line, {"id": ..., "boxes": [[x0,y0,x1,y1], ...]}.
A manifest id absent from the prediction file is scored as an empty prediction and counted.
"""
import argparse, json, random, sys

IOU_THR = 0.5


def clip(b, W, H):
    x0, y0, x1, y1 = (float(v) for v in b)
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    return [min(max(x0, 0.0), W), min(max(y0, 0.0), H),
            min(max(x1, 0.0), W), min(max(y1, 0.0), H)]


def area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def iou(a, b):
    iw = min(a[2], b[2]) - max(a[0], b[0])
    ih = min(a[3], b[3]) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    u = area(a) + area(b) - inter
    return inter / u if u > 0 else 0.0


def match(gt, pred):
    """Return TP, FP, FN under greedy one-to-one matching at IOU_THR."""
    pairs = []
    for i, g in enumerate(gt):
        if area(g) <= 0:
            continue
        for j, p in enumerate(pred):
            if area(p) <= 0:
                continue
            v = iou(g, p)
            if v >= IOU_THR:
                pairs.append((v, i, j))
    pairs.sort(key=lambda t: (-t[0], t[1], t[2]))
    used_g, used_p, tp = set(), set(), 0
    for v, i, j in pairs:
        if i in used_g or j in used_p:
            continue
        used_g.add(i); used_p.add(j); tp += 1
    return tp, len(pred) - tp, len(gt) - tp


def f1(tp, fp, fn):
    d = 2 * tp + fp + fn
    return 1.0 if d == 0 else 2 * tp / d


def score_sample(row, boxes):
    W, H = row["width"], row["height"]
    gt = [clip(b, W, H) for b in row["gt"]]
    pred = [clip(b, W, H) for b in boxes]
    tp, fp, fn = match(gt, pred)
    return {"id": row["id"], "category": row["category"], "tp": tp, "fp": fp, "fn": fn,
            "n_pred": len(pred), "n_gt": len(gt), "f1": f1(tp, fp, fn)}


def bootstrap_mean(vals, draws=10000, seed=4):
    rng = random.Random(seed); n = len(vals)
    ms = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return ms[int(0.025 * draws)], ms[int(0.975 * draws) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--draws", type=int, default=10000)
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(a.manifest)]
    preds, dup = {}, 0
    for l in open(a.pred):
        r = json.loads(l)
        dup += r["id"] in preds
        preds[r["id"]] = r.get("boxes") or []
    ids = {r["id"] for r in rows}
    extra = len(set(preds) - ids)
    missing = sum(1 for r in rows if r["id"] not in preds)
    if dup or extra:
        sys.exit(f"ABORT: duplicate ids {dup}, ids not in manifest {extra}")

    per = [score_sample(r, preds.get(r["id"], [])) for r in rows]
    summary = {"manifest": a.manifest, "pred": a.pred, "iou_thr": IOU_THR,
               "matching": "one-to-one greedy by IoU", "missing_predictions": missing,
               "categories": {}}
    for cat in sorted({p["category"] for p in per}):
        v = [p["f1"] for p in per if p["category"] == cat]
        lo, hi = bootstrap_mean(v, a.draws)
        summary["categories"][cat] = {
            "n": len(v), "f1": 100 * sum(v) / len(v), "ci95": [100 * lo, 100 * hi],
            "empty_pred": sum(1 for p in per if p["category"] == cat and p["n_pred"] == 0),
            "mean_n_pred": sum(p["n_pred"] for p in per if p["category"] == cat) / len(v)}
    with open(a.out, "w") as f:
        json.dump(summary, f, indent=2)
    with open(a.out.replace(".json", "_per_sample.jsonl"), "w") as f:
        for p in per:
            f.write(json.dumps(p) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
