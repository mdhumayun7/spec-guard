#!/usr/bin/env python
"""E20: why a program loses to its own detector (docs/experiments.md, E20 pre-registration).

C5-DeepSeek, modern stack, post-D34, RefCOCO testA. Population: program IoU < 0.5 and
corrected-B0 IoU >= 0.5. Each program is re-executed with every module call recorded; the final
box must equal the archived post-D34 prediction (control). Automatic codes, first applicable:
X error or non-patch return; F whole image returned; W referent in no full-image find()
candidate list (or no full-image find() call); R referent was among the candidates.
Outputs in results/e20/: traces.jsonl (all), auto_codes.json, sample20.txt (seed 4, for reading).

  python scripts/e20_trace.py --dry-run     # population and sample only, no models
  python scripts/e20_trace.py
"""
import argparse, json, os, random, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
REC = REPO / "results/e18_e7/records/e7_modern_d34_c5_ds_refcoco_records.jsonl"
B0 = REPO / "results/phase2a_e14/e14_modern_refcoco_test.jsonl"
PROGS = REPO / ("results/phase1_programs/20260927T210649__nogit__m1_refcoco_testA_"
                "DeepSeek-Coder-V2-Lite_depth_desc_greedy.jsonl")
OUT = REPO / "results/e20"
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def population():
    from specguard.eval.execute_refcoco import iou_xyxy
    recs = {r["index"]: r for r in jl(REC)}
    b0 = {r["index"]: r for r in jl(B0)}
    assert len(recs) == len(b0) == 5657, (len(recs), len(b0))
    for i in recs:
        assert recs[i]["query"] == b0[i]["query"], i
        assert all(abs(a - b) < 1e-3 for a, b in zip(recs[i]["gt_xyxy"], b0[i]["gt_xyxy"])), i
    pop = sorted(i for i, r in recs.items()
                 if (r["iou"] or 0.0) < 0.5 and iou_xyxy(b0[i]["top1_pred"], r["gt_xyxy"]) >= 0.5)
    sample = sorted(random.Random(4).sample(pop, 20))
    return recs, b0, pop, sample


def summarise(name, args, out, H, W, gt, sam, iou_xyxy):
    e = {"call": name}
    img = args[0] if args else None
    shp = list(img.shape[1:]) if hasattr(img, "shape") else None
    if name in ("find", "exists"):
        e["arg"] = args[1]
        e["root"] = shp == [H, W]
        e["crop_hw"] = shp
    if name == "find":
        e["n"] = len(out)
        e["scores"] = [round(float(s), 3) for s in (getattr(sam, "last_scores", None) or [])][:len(out)]
        if e["root"]:
            boxes = [[float(l), float(H - u), float(r), float(H - lo)] for (l, lo, r, u) in out]
            e["ious"] = [round(iou_xyxy(b, gt), 3) for b in boxes]
    elif name == "exists":
        e["result"] = bool(out)
    else:
        e["args"] = [a if isinstance(a, str) else (list(a)[:8] if isinstance(a, (list, tuple)) else
                     (list(a.shape) if hasattr(a, "shape") else repr(a)[:40])) for a in args]
        e["result"] = out if isinstance(out, (bool, int, str)) else (
            round(float(out), 4) if isinstance(out, float) else repr(out)[:60])
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args()
    recs, b0, pop, sample = population()
    print(f"population {len(pop)} of 5657 ({100*len(pop)/5657:.2f}%); sample (seed 4): {sample}", flush=True)
    if a.dry_run:
        return 0

    import numpy as np
    import torch
    from PIL import Image
    from specguard.api.executor import execute_program
    from specguard.api.vision_bus import ModuleBus
    from specguard.eval.execute_refcoco import _D, iou_xyxy, load_refcoco
    assert torch.cuda.is_available(), "no GPU"

    data_root = os.path.join(STORE, "data")
    progs = jl(PROGS)
    gts = load_refcoco(data_root, "refcoco", "testA")
    assert all(progs[i]["query"] == gts[i]["query"] for i in pop), "index join failed"
    cfg = _D({"paths": {"pretrained_models": os.path.join(STORE, "pretrained_models")},
              "detect_thresholds": {"glip": 0.2, "sam3": 0.3}, "stack": "modern",
              "load_models": {"glip": True, "clip": True, "depth": True,
                              "xvlm": False, "blip2": False, "llm_qa": False},
              "crop_larger_margin": False, "ratio_box_area_to_image_area": 0.0,
              "device": "cuda:0", "max_detections": 0, "find_nms_iou": 0.0})
    bus = ModuleBus(cfg=cfg, mock=False)
    sam = bus._loaded["sam3"]
    orig = bus.call
    OUT.mkdir(parents=True, exist_ok=True)
    counts, mism, t0 = {}, [], time.time()
    with open(OUT / "traces.jsonl", "w") as fh:
        for k, i in enumerate(pop):
            g, r = gts[i], recs[i]
            pil = Image.open(os.path.join(data_root, "coco", "train2014", g["file"])).convert("RGB")
            W, H = pil.size
            chw = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
            log = []

            def traced(name, *args):
                out = orig(name, *args)
                log.append(summarise(name, args, out, H, W, g["gt_xyxy"], sam, iou_xyxy))
                return out
            bus.call = traced
            res = execute_program(progs[i]["program"], chw, bus, timeout_s=a.timeout)
            bus.call = orig
            p = res.result
            ispatch = hasattr(p, "left") and hasattr(p, "upper")
            pred = [float(p.left), float(H - p.upper), float(p.right), float(H - p.lower)] if ispatch and not res.error else None
            match = (pred is None and r["pred_xyxy"] is None) or (
                pred is not None and r["pred_xyxy"] is not None
                and all(abs(u - v) < 1e-6 for u, v in zip(pred, r["pred_xyxy"])))
            roots = [e for e in log if e["call"] == "find" and e.get("root")]
            if res.error or not ispatch:
                code = "X"
            elif all(abs(u - v) <= 1 for u, v in zip(pred, [0, 0, W, H])):
                code = "F"
            elif not roots or not any(v >= 0.5 for e in roots for v in e["ious"]):
                code = "W"
            else:
                code = "R"
            if not match:
                mism.append(i)
            else:
                counts[code] = counts.get(code, 0) + 1
            fh.write(json.dumps({"index": i, "query": g["query"], "gt": g["gt_xyxy"], "W": W, "H": H,
                                 "b0_pred": b0[i]["top1_pred"],
                                 "b0_iou": round(iou_xyxy(b0[i]["top1_pred"], g["gt_xyxy"]), 3),
                                 "program": progs[i]["program"], "calls": log, "error": res.error,
                                 "pred": pred, "archived_pred": r["pred_xyxy"], "archived_iou": r["iou"],
                                 "control_match": match, "auto_code": code}) + "\n")
            if (k + 1) % 100 == 0:
                print(f"    {k+1}/{len(pop)}  {time.time()-t0:.0f}s  {counts}  mismatches {len(mism)}", flush=True)

    n = sum(counts.values())
    out = {"population": len(pop), "control_mismatches": len(mism), "mismatch_indices": mism[:50],
           "coded": n, "counts": counts,
           "pct": {c: round(100 * v / n, 2) for c, v in sorted(counts.items())} if n else {},
           "sample_seed4": sample, "elapsed_s": round(time.time() - t0, 1)}
    json.dump(out, open(OUT / "auto_codes.json", "w"), indent=1)

    tr = {t["index"]: t for t in jl(OUT / "traces.jsonl")}
    with open(OUT / "sample20.txt", "w") as fh:
        for j, i in enumerate(sample, 1):
            t = tr[i]
            fh.write(f"===== {j}/20  index {i}  auto {t['auto_code']}  control {'ok' if t['control_match'] else 'MISMATCH'}\n")
            fh.write(f"QUERY: {t['query']}\nGT (top-left): {[round(v,1) for v in t['gt']]}  image {t['W']}x{t['H']}\n")
            fh.write(f"B0: {t['b0_pred']}  IoU {t['b0_iou']}\n")
            fh.write(f"PROGRAM: pred {t['pred']}  IoU {t['archived_iou']}  error {t['error']}\n\n{t['program']}\n\nCALLS:\n")
            for e in t["calls"]:
                fh.write("  " + json.dumps(e) + "\n")
            fh.write("\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
