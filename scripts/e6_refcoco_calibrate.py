#!/usr/bin/env python
"""E6 RefCOCO arm calibration, as registered: (a) candidate list, (b) rank, and the stop rule.

On the first N samples of a RefCOCO split in codegen order (index join with a query-equality
check, as in execute_refcoco), the string-constant find() arguments of the archived programs
(eval/bare_noun.ast_args) are each sent to the vlm find() (D35) and to SAM 3 at 0.3 (D33), on
the full image. Nested finds on crops are run on the full image here; this approximation is
recorded in the output.

(a) boxes per call; one-box share (stop rule: E6 stops if most calls return one box);
    zero-box share.
(b) rank: on calls with two or more boxes of which one matches the referent at IoU 0.5, how
    often the best-matching box is the first.
Also: whether the referent is among the candidates, on all calls and on the first find()
call of each program, for both detectors.

  python scripts/e6_refcoco_calibrate.py --programs <programs.jsonl> --n 100
"""
import argparse, json, os, statistics, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))


def _load_ast_args():
    """eval/bare_noun.py runs its command line at import (no __main__ guard), so the
    function is taken from its source by AST and executed alone, unchanged."""
    import ast as _ast
    tree = _ast.parse((REPO / "eval" / "bare_noun.py").read_text())
    fn = next(n for n in tree.body if isinstance(n, _ast.FunctionDef) and n.name == "ast_args")
    ns = {"ast": _ast}
    exec(compile(_ast.Module(body=[fn], type_ignores=[]), "bare_noun.py", "exec"), ns)
    return ns["ast_args"]


ast_args = _load_ast_args()


def pct(x):
    return round(100.0 * sum(x) / len(x), 2) if x else None


def summ(name, cs):
    ok = [c[name] for c in cs if c[name]["error"] is None]
    nb = [x["n"] for x in ok]
    ranked = [x for x in ok if x["n"] >= 2 and x["hit"]]
    return {"calls": len(cs), "errors": len(cs) - len(ok),
            "mean_boxes": round(statistics.mean(nb), 3) if nb else None,
            "median_boxes": statistics.median(nb) if nb else None,
            "max_boxes": max(nb, default=0),
            "one_box_pct": pct([v == 1 for v in nb]), "zero_box_pct": pct([v == 0 for v in nb]),
            "referent_among_candidates_pct": pct([x["hit"] for x in ok]),
            "rank_calls": len(ranked), "best_is_first_pct": pct([x["best_idx"] == 0 for x in ranked]),
            "mean_latency_s": round(statistics.mean(x["latency_s"] for x in ok), 3) if ok else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--programs", required=True)
    ap.add_argument("--version", default="refcoco")
    ap.add_argument("--split", default="testA")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--cache", default="results/e6/vlm_find_cache.jsonl")
    ap.add_argument("--outdir", default="results/e6/refcoco_calibration")
    ap.add_argument("--store", default=os.path.expanduser("~/hpc-prog/humayun/vipergpt_store"))
    a = ap.parse_args()

    import numpy as np
    import torch
    from PIL import Image
    from specguard.eval.execute_refcoco import _D, iou_xyxy, load_refcoco
    from specguard.tools.modern.qwen3vl_find import Qwen3VLFind
    from specguard.tools.modern.sam3 import SAM3Model
    assert torch.cuda.is_available(), "no GPU"

    data_root = os.path.join(a.store, "data")
    progs = [json.loads(l) for l in open(a.programs)]
    gt = load_refcoco(data_root, a.version, a.split)
    n = min(a.n, len(progs), len(gt))
    bad = [i for i in range(n) if progs[i]["query"] != gt[i]["query"]]
    if bad:
        sys.exit(f"[FATAL] query mismatch at indices {bad[:5]}")
    print(f"index join verified on {n} samples", flush=True)

    base = {"device": "cuda:0", "detect_thresholds": {"glip": 0.2, "sam3": 0.3},
            "crop_larger_margin": False, "ratio_box_area_to_image_area": 0.0,
            "max_detections": 0, "find_nms_iou": 0.0}
    vlm = Qwen3VLFind(_D({**base, "vlm_find_cache": str(REPO / a.cache)}))
    sam = SAM3Model(_D(base))
    print(f"sam3 threshold in wrapper: {sam.threshold}", flush=True)
    torch.cuda.reset_peak_memory_stats()

    calls, no_args, t0 = [], 0, time.time()
    for i in range(n):
        p, g = progs[i], gt[i]
        args_ = list(dict.fromkeys(ast_args(p["program"])))
        if not args_:
            no_args += 1
            continue
        pil = Image.open(os.path.join(data_root, "coco", "train2014", g["file"])).convert("RGB")
        W, H = pil.size
        chw = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
        for k, arg in enumerate(args_):
            rec = {"index": i, "query": g["query"], "arg": arg, "first_call": k == 0}
            for name, det in (("vlm", vlm), ("sam3", sam)):
                ts = time.time()
                try:
                    bl, err = det.find(chw, arg), None
                except Exception as e:
                    bl, err = [], f"{type(e).__name__}: {e}"[:200]
                boxes = [[float(l), float(H - u), float(r), float(H - lo)] for (l, lo, r, u) in bl]
                ious = [iou_xyxy(b, g["gt_xyxy"]) for b in boxes]
                rec[name] = {"n": len(boxes), "error": err, "ious": [round(v, 4) for v in ious],
                             "best_idx": max(range(len(ious)), key=ious.__getitem__) if ious else None,
                             "hit": any(v >= 0.5 for v in ious),
                             "latency_s": round(time.time() - ts, 3)}
            calls.append(rec)
        if (i + 1) % 20 == 0:
            print(f"    {i+1}/{n}  calls {len(calls)}  {time.time()-t0:.0f}s  peak "
                  f"{torch.cuda.max_memory_allocated()/2**20:.0f} MiB", flush=True)

    first = [c for c in calls if c["first_call"]]
    out = {"version": a.version, "split": a.split, "n_samples": n, "programs": a.programs,
           "programs_without_constant_find_args": no_args,
           "note": "nested finds on crops are run on the full image; referent recall is "
                   "meaningful mainly for the first find() call of each program",
           "all_calls": {"vlm": summ("vlm", calls), "sam3": summ("sam3", calls)},
           "first_call": {"vlm": summ("vlm", first), "sam3": summ("sam3", first)},
           "vlm_find": vlm.stats(),
           "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
           "elapsed_s": round(time.time() - t0, 1)}
    out["stop_rule_most_calls_one_box"] = (out["all_calls"]["vlm"]["one_box_pct"] or 0) > 50
    od = REPO / a.outdir
    od.mkdir(parents=True, exist_ok=True)
    tag = f"{a.version}_{a.split}_n{n}"
    with open(od / f"{tag}_calls.jsonl", "w") as fh:
        for c in calls:
            fh.write(json.dumps(c) + "\n")
    json.dump(out, open(od / f"{tag}.json", "w"), indent=1)
    vlm.close()
    print(json.dumps(out, indent=1))
    print("STOP RULE TRIGGERED" if out["stop_rule_most_calls_one_box"] else "stop rule not triggered")


if __name__ == "__main__":
    main()
