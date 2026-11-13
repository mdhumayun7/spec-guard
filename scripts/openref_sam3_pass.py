#!/usr/bin/env python
"""E17: one SAM 3 pass over an OpenRef manifest, recording every candidate.

For each sample SAM 3 is queried with the full expression (system S2, B0). For ordinal
samples whose template parses, it is also queried with the template's object noun
(system S3). The wrapper is the one every Phase 2A modern number was produced with,
built through the same _D config as E14, with its threshold set to 0.0; candidates with
score >= KEEP are stored, so S2 and S3 at any threshold in the E17 grid are computed
offline without the GPU. Boxes are stored as [x0, y0, x1, y1], top-left origin, pixels.

  python scripts/openref_sam3_pass.py --set dev
"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from specguard.eval.execute_refcoco import _D  # noqa: E402
from ordinal_template import parse  # noqa: E402

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data/openref"
KEEP = 0.10


def build_detector():
    cfg = _D({
        "paths": {"pretrained_models": os.path.join(STORE, "pretrained_models")},
        "detect_thresholds": {"glip": 0.0, "sam3": 0.0},
        "stack": "modern",
        "load_models": {"glip": True, "clip": False, "depth": False,
                        "xvlm": False, "blip2": False, "llm_qa": False},
        "crop_larger_margin": False,
        "ratio_box_area_to_image_area": 0.0,
        "device": "cuda:0",
        "max_detections": 0,
        "find_nms_iou": 0,
    })
    from specguard.tools.modern.sam3 import SAM3Model
    det = SAM3Model(cfg)
    print(f"detector threshold in wrapper: {det.threshold}", flush=True)
    return det


def load_chw(path):
    pil = Image.open(path).convert("RGB")
    W, H = pil.size
    return torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32")), W, H


def query(det, chw, H, text):
    try:
        boxes = det.find(chw, text)
    except Exception as e:
        return {"text": text, "boxes": [], "scores": [], "error": f"{type(e).__name__}: {e}"[:300]}
    scores = [float(s) for s in (det.last_scores or [])]
    keep = [(b, s) for b, s in zip(boxes, scores) if s >= KEEP]
    # find() returns (left, lower, right, upper) bottom-left origin -> top-left xyxy
    out = [[float(l), float(H - u), float(r), float(H - lo)] for (l, lo, r, u), _ in keep]
    return {"text": text, "boxes": out, "scores": [s for _, s in keep], "error": None}


def load_done(path):
    done, good = set(), []
    if path.exists():
        for line in open(path):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                print("[resume] dropping partial last line", flush=True)
                break
            good.append(line); done.add(rec["id"])
        with open(path, "w") as fh:
            fh.writelines(good)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], required=True)
    ap.add_argument("--outdir", default="results/e17/sam3_pass")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(REPO / f"eval/sample_ids/openref_e17_{a.set}.jsonl")]
    out_dir = REPO / a.outdir
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{a.set}_cands.jsonl"
    done = load_done(dest)
    todo = [r for r in rows if r["id"] not in done]
    print(f"set={a.set} rows={len(rows)} done={len(done)} todo={len(todo)} keep>={KEEP}", flush=True)
    if not todo:
        print(f"generated 0 skipped {len(done)} failed 0"); return

    det = build_detector()
    torch.cuda.reset_peak_memory_stats()
    t0, n_err, n_unparsed = time.time(), 0, 0
    with open(dest, "a") as fh:
        for k, r in enumerate(todo):
            ts = time.time()
            chw, W, H = load_chw(os.path.join(DATA, r["image"]))
            if (W, H) != (r["width"], r["height"]):
                sys.exit(f"[FATAL] size mismatch for {r['id']}")
            rec = {"id": r["id"], "category": r["category"], "W": W, "H": H,
                   "full": query(det, chw, H, r["expression"])}
            n_err += rec["full"]["error"] is not None
            if r["category"] == "ordinal":
                p = parse(r["expression"])
                rec["template"] = p
                if p is None:
                    n_unparsed += 1
                else:
                    rec["noun"] = query(det, chw, H, p["noun"])
                    n_err += rec["noun"]["error"] is not None
            rec["latency_s"] = round(time.time() - ts, 3)
            fh.write(json.dumps(rec) + "\n"); fh.flush()
            if (k + 1) % 500 == 0:
                print(f"    {k+1}/{len(todo)}  {time.time()-t0:.0f}s  peak "
                      f"{torch.cuda.max_memory_allocated()/2**20:.0f} MiB", flush=True)
    meta = {"set": a.set, "keep_score": KEEP, "rows": len(rows),
            "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "elapsed_s_this_run": round(time.time() - t0, 1),
            "query_errors": n_err, "ordinal_unparsed": n_unparsed}
    json.dump(meta, open(out_dir / f"{a.set}_meta.json", "w"), indent=1)
    print(json.dumps(meta, indent=1))
    print(f"generated {len(todo)} skipped {len(done)} failed {n_err}", flush=True)


if __name__ == "__main__":
    main()
