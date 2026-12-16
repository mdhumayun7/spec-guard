"""E40 link 2 analysis (registered c9f9e9c; amendment 1 1bc679e). Descriptive, no tolerance (registered).
Written and committed before the full-run records were read.
Control (read first; nothing is reported unless it passes): both models have exactly one record for every
(dataset, video, prompt) of the committed samples; every record has no error and one output per decoded frame
(frames_ok); both models saw the same decoded frame count for each video.
Per (video, prompt), over frames t:
 (a) objects per frame for each model;
 (b) share of frames where exactly one model has at least one object;
 (c) on frames where both have objects: one-to-one matching of boxes by Hungarian assignment on box IoU (boxes are
     the API's normalised xywh, converted to xyxy); mean IoU of matched pairs, and the share of boxes left unmatched;
 (d) temporal IoU of the two "object present" timelines, |A and B| / |A or B|; pairs where neither model finds an
     object on any frame are counted separately and excluded from the mean.
Summaries per dataset (nextgqa, meva) and overall; the MEVA "orange" prompts (amendment 1) are also reported on their
own. 95 percent intervals: bootstrap over videos (cluster = dataset and video), 10,000 draws, seed 4.
Amendments 7 and 8 (d7ce9f2, aa482b7; this change committed before the SAM 3.1 run was complete and before any
measure was computed): a record whose error is a memory-guard stop (MEM_GUARD_PRECHECK, or MemGuard: MEM_GUARD) is a
registered exclusion: its (dataset, video, prompt) pair is dropped for both models and listed with the frame count.
Any other error, or a record without one output per decoded frame, still fails the control.
Usage (sam3v environment, which has scipy): python scripts/e40_link2_analyze.py"""
import csv, hashlib, json, random, sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

A, B = "results/e40/link2_sam3_records.jsonl", "results/e40/link2_sam31_records.jsonl"
OUT = "results/e40/link2_results.json"
DRAWS, SEED = 10000, 4
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()  # noqa: E731


def load(p):
    d = {}
    for l in open(p):
        if l.strip():
            r = json.loads(l)
            k = (r["dataset"], r["video"], r["prompt"])
            assert k not in d, f"duplicate record {k} in {p}"
            d[k] = r
    return d


def is_guard(r):
    """Memory-guard stop recorded by scripts/e40_video.py (amendment 7): pre-check or per-frame guard."""
    e = r.get("error") or ""
    return e.startswith("MEM_GUARD_PRECHECK") or e.startswith("MemGuard: MEM_GUARD")


def expected():
    keys = set()
    for ds in ("nextgqa", "meva"):
        for r in csv.DictReader(open(f"eval/sample_ids/e40_link2_{ds}.csv")):
            vid = r.get("video_id") or r.get("clip_id")
            for p in r["prompts"].split("|"):
                keys.add((ds, vid, p))
    return keys


def xyxy(b):
    x, y, w, h = b
    return (x, y, x + w, y + h)


def iou(a, b):
    ix1, iy1, ix2, iy2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def pair_metrics(ra, rb):
    n = ra["decoded_frames"]
    fa, fb = ra["frames"], rb["frames"]
    one_only, both_ious, unmatched, boxes_both, pres_a, pres_b = 0, [], 0, 0, set(), set()
    cnt_a, cnt_b = [], []
    for t in range(n):
        ba = [xyxy(b) for b in fa[str(t)]["boxes"]]
        bb = [xyxy(b) for b in fb[str(t)]["boxes"]]
        cnt_a.append(len(ba)); cnt_b.append(len(bb))
        if ba: pres_a.add(t)
        if bb: pres_b.add(t)
        if bool(ba) != bool(bb):
            one_only += 1
        if ba and bb:
            m = np.array([[iou(x, y) for y in bb] for x in ba])
            ri, ci = linear_sum_assignment(-m)
            both_ious += [float(m[i, j]) for i, j in zip(ri, ci)]
            unmatched += len(ba) + len(bb) - 2 * len(ri)
            boxes_both += len(ba) + len(bb)
    union = pres_a | pres_b
    return {"frames": n, "mean_objects_sam3": float(np.mean(cnt_a)), "mean_objects_sam31": float(np.mean(cnt_b)),
            "share_frames_one_model_only": one_only / n,
            "matched_box_iou_mean": float(np.mean(both_ious)) if both_ious else None,
            "unmatched_box_share": unmatched / boxes_both if boxes_both else None,
            "temporal_iou": len(pres_a & pres_b) / len(union) if union else None,
            "neither_finds_any": not union,
            "any_sam3": bool(pres_a), "any_sam31": bool(pres_b)}


def boot(rows, field):
    vals = [(r["cluster"], r[field]) for r in rows if r[field] is not None]
    if not vals:
        return None
    groups = {}
    for c, v in vals:
        groups.setdefault(c, []).append(v)
    keys = sorted(groups)
    rng = random.Random(SEED)
    est = []
    for _ in range(DRAWS):
        s = cnt = 0
        for _ in keys:
            g = groups[keys[rng.randrange(len(keys))]]
            s += sum(g); cnt += len(g)
        est.append(s / cnt)
    est.sort()
    mean = sum(v for _, v in vals) / len(vals)
    return {"mean": round(mean, 4), "ci95": [round(est[int(0.025 * DRAWS)], 4), round(est[int(0.975 * DRAWS) - 1], 4)],
            "n": len(vals)}


def summary(rows):
    if not rows:
        return None
    out = {"pairs": len(rows), "neither_finds_any": sum(r["neither_finds_any"] for r in rows),
           "any_sam3": sum(r["any_sam3"] for r in rows), "any_sam31": sum(r["any_sam31"] for r in rows)}
    for f in ("share_frames_one_model_only", "matched_box_iou_mean", "unmatched_box_share", "temporal_iou",
              "mean_objects_sam3", "mean_objects_sam31"):
        out[f] = boot(rows, f)
    return out


def main():
    a, b, exp = load(A), load(B), expected()
    keys_ok = set(a) == exp == set(b)
    dropped = sorted(k for k in exp if keys_ok and (is_guard(a[k]) or is_guard(b[k])))
    keep = [k for k in sorted(exp) if k not in set(dropped)] if keys_ok else []
    ctl = {"expected_pairs": len(exp), "sam3_pairs": len(a), "sam31_pairs": len(b),
           "sam3_keys_equal": set(a) == exp, "sam31_keys_equal": set(b) == exp,
           "guard_sam3": sum(is_guard(r) for r in a.values()), "guard_sam31": sum(is_guard(r) for r in b.values()),
           "errors_sam3": sum(bool(r["error"]) and not is_guard(r) for r in a.values()),
           "errors_sam31": sum(bool(r["error"]) and not is_guard(r) for r in b.values()),
           "frames_ok_sam3": sum(bool(a[k]["frames_ok"]) for k in keep), "frames_ok_sam31": sum(bool(b[k]["frames_ok"]) for k in keep),
           "pairs_dropped_by_guard": len(dropped), "pairs_analysed": len(keep)}
    same_frames = keys_ok and all(a[k]["decoded_frames"] == b[k]["decoded_frames"] for k in exp)
    ctl["same_decoded_frames"] = same_frames
    ctl["passed"] = (ctl["sam3_keys_equal"] and ctl["sam31_keys_equal"] and ctl["errors_sam3"] == 0 and ctl["errors_sam31"] == 0
                     and ctl["frames_ok_sam3"] == len(keep) and ctl["frames_ok_sam31"] == len(keep) and len(keep) > 0
                     and same_frames)
    print("control", json.dumps(ctl))
    if not ctl["passed"]:
        sys.exit("[STOP] control failed: link 2 not summarised")
    dropped_list = [{"dataset": k[0], "video": k[1], "prompt": k[2], "frames": a[k]["decoded_frames"],
                     "sam3_error": a[k]["error"] if is_guard(a[k]) else None,
                     "sam31_error": b[k]["error"] if is_guard(b[k]) else None} for k in dropped]
    rows = []
    for k in keep:
        m = pair_metrics(a[k], b[k])
        m.update({"dataset": k[0], "video": k[1], "prompt": k[2], "cluster": f"{k[0]}:{k[1]}"})
        rows.append(m)
    res = {"experiment": "E40 link 2", "inputs": {A: sha(A), B: sha(B)}, "control": ctl,
           "dropped_by_guard": dropped_list,
           "overall": summary(rows),
           "nextgqa": summary([r for r in rows if r["dataset"] == "nextgqa"]),
           "meva": summary([r for r in rows if r["dataset"] == "meva"]),
           "meva_orange_prompts": summary([r for r in rows if r["dataset"] == "meva" and r["prompt"] == "orange"]),
           "meva_without_orange": summary([r for r in rows if r["dataset"] == "meva" and r["prompt"] != "orange"]),
           "per_pair": [{k: v for k, v in r.items() if k != "cluster"} for r in rows],
           "method": "descriptive; video-cluster bootstrap 10,000 draws seed 4; Hungarian matching on box IoU"}
    Path(OUT).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("dropped_by_guard", "overall", "nextgqa", "meva", "meva_orange_prompts")}, indent=1))


if __name__ == "__main__":
    main()
