#!/usr/bin/env python
"""E6 (D35): one Qwen3-VL find() pass over an OpenRef manifest.

Mirror of openref_sam3_pass.py with the vlm find() in place of SAM 3. Each sample is
queried with the full expression ("full"); ordinal samples whose template parses are
also queried with the template noun ("noun"). Boxes are stored as [x0, y0, x1, y1],
top-left origin, pixels, in the model's output order, with scores 1/(1+i). Answers go
to the shared find() cache, so S3-vlm and the programs see identical detections for
the same (image, argument). --limit-per-cat takes the first N per category in manifest
order, the selection of the S1 smoke run.

  python scripts/openref_vlm_pass.py --set dev --limit-per-cat 50
"""
import argparse, collections, json, os, sys, time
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


def load_chw(path):
    pil = Image.open(path).convert("RGB")
    W, H = pil.size
    return torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32")), W, H


def query(det, chw, H, text):
    try:
        boxes = det.find(chw, text)
    except Exception as e:
        return {"text": text, "boxes": [], "scores": [], "error": f"{type(e).__name__}: {e}"[:300]}
    rec = det.last_rec
    out = [[float(l), float(H - u), float(r), float(H - lo)] for (l, lo, r, u) in boxes]
    return {"text": text, "boxes": out, "scores": list(det.last_scores), "parsed": rec["parsed"],
            "hit_max_new": rec["hit_max_new"], "n_new_tokens": rec["n_new_tokens"], "error": None}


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
    ap.add_argument("--limit-per-cat", type=int, default=0)
    ap.add_argument("--outdir", default="results/e6/vlm_pass")
    ap.add_argument("--cache", default="results/e6/vlm_find_cache.jsonl")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(REPO / f"eval/sample_ids/openref_e17_{a.set}.jsonl")]
    if a.limit_per_cat:
        seen, keep = collections.Counter(), []
        for r in rows:
            if seen[r["category"]] < a.limit_per_cat:
                keep.append(r); seen[r["category"]] += 1
        rows = keep
    tag = a.set + (f"_lim{a.limit_per_cat}" if a.limit_per_cat else "")
    out_dir = REPO / a.outdir
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{tag}_cands.jsonl"
    done = load_done(dest)
    todo = [r for r in rows if r["id"] not in done]
    print(f"set={a.set} rows={len(rows)} done={len(done)} todo={len(todo)} out={dest}", flush=True)
    if not todo:
        print(f"generated 0 skipped {len(done)} failed 0"); return

    from specguard.tools.modern.qwen3vl_find import Qwen3VLFind
    assert torch.cuda.is_available(), "no GPU"
    det = Qwen3VLFind(_D({"device": "cuda:0", "stack": "vlm", "vlm_find_cache": str(REPO / a.cache),
                          "ratio_box_area_to_image_area": 0.0, "max_detections": 0,
                          "find_nms_iou": 0.0}))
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
            if (k + 1) % 25 == 0:
                print(f"    {k+1}/{len(todo)}  {time.time()-t0:.0f}s  peak "
                      f"{torch.cuda.max_memory_allocated()/2**20:.0f} MiB", flush=True)
    meta = {"set": a.set, "tag": tag, "rows": len(rows), "vlm_find": det.stats(),
            "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "elapsed_s_this_run": round(time.time() - t0, 1),
            "query_errors": n_err, "ordinal_unparsed": n_unparsed}
    json.dump(meta, open(out_dir / f"{tag}_meta.json", "w"), indent=1)
    det.close()
    print(json.dumps(meta, indent=1))
    print(f"generated {len(todo)} skipped {len(done)} failed {n_err}", flush=True)


if __name__ == "__main__":
    main()
