#!/usr/bin/env python
"""E22 (D36): run each property test on the patch the program returned.

The patch is rebuilt from the program's archived box (top-left xyxy -> bottom-left
left, lower, right, upper) on the modern stack (SigLIP 2 for verify_property and
best_text_match, SAM 3 at 0.3 for exists), with the executor's builtins and a 60 s alarm.
Outcomes: program_fail (error or non-patch return; no test run), no_test, test_error,
assert_fail, pass. Output: <outdir, default results/e22>/test_exec_<name>.jsonl. Runs in the specguard env.

  python scripts/proptest_exec.py --records R.jsonl --tests T.jsonl --version refcoco --split val --name refcoco_val
"""
import argparse, json, os, signal, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def run_test(code, patch, safe, timeout):
    if not code:
        return "no_test", None
    ns = {"__builtins__": safe}
    try:
        exec(compile(code, "<test>", "exec"), ns)
        fn = ns["execute_test"]
    except Exception as e:
        return "test_error", f"{type(e).__name__}: {e}"[:200]
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(timeout)
    try:
        fn(patch)
        return "pass", None
    except AssertionError as e:
        return "assert_fail", str(e)[:200]
    except _Timeout:
        return "test_error", "timeout"
    except Exception as e:
        return "test_error", f"{type(e).__name__}: {e}"[:200]
    finally:
        signal.alarm(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--tests", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--outdir", default="results/e22")
    a = ap.parse_args()

    import numpy as np
    import torch
    from PIL import Image
    from specguard.api.executor import _SAFE_BUILTINS
    from specguard.api.image_patch import ImagePatch
    from specguard.api.vision_bus import ModuleBus
    from specguard.eval.execute_refcoco import _D, load_refcoco
    assert torch.cuda.is_available(), "no GPU"

    recs = {r["index"]: r for r in map(json.loads, open(a.records))}
    tests = {t["index"]: t for t in map(json.loads, open(a.tests))}
    gts = load_refcoco(os.path.join(STORE, "data"), a.version, a.split)
    idx = sorted(set(recs) & set(tests))
    for i in idx:
        assert recs[i]["query"] == tests[i]["query"] == gts[i]["query"], ("join", i)
    print(f"records {len(recs)} tests {len(tests)} joined {len(idx)}", flush=True)
    cfg = _D({"paths": {"pretrained_models": os.path.join(STORE, "pretrained_models")},
              "detect_thresholds": {"glip": 0.2, "sam3": 0.3}, "stack": "modern",
              "load_models": {"glip": True, "clip": True, "depth": True,
                              "xvlm": False, "blip2": False, "llm_qa": False},
              "crop_larger_margin": False, "ratio_box_area_to_image_area": 0.0,
              "device": "cuda:0", "max_detections": 0, "find_nms_iou": 0.0})
    bus = ModuleBus(cfg=cfg, mock=False)
    safe = dict(_SAFE_BUILTINS)
    dest = REPO / a.outdir / f"test_exec_{a.name}.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    counts, t0 = {}, time.time()
    with open(dest, "w") as fh:
        for k, i in enumerate(idx):
            r, g = recs[i], gts[i]
            pil = Image.open(os.path.join(STORE, "data", "coco", "train2014", g["file"])).convert("RGB")
            W, H = pil.size
            p = r["pred_xyxy"]
            whole = p is not None and all(abs(u - v) <= 1 for u, v in zip(p, [0, 0, W, H]))
            if r.get("error") or r.get("kind") != "patch" or p is None:
                out, detail = "program_fail", r.get("error")
            else:
                chw = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
                x0, y0, x1, y1 = (int(round(v)) for v in p)
                patch = ImagePatch(chw, x0, H - y1, x1, H - y0, bus=bus)
                out, detail = run_test(tests[i]["test"], patch, safe, a.timeout)
            counts[out] = counts.get(out, 0) + 1
            fh.write(json.dumps({"index": i, "outcome": out, "detail": detail, "whole_image": whole}) + "\n")
            if (k + 1) % 500 == 0:
                print(f"    {k+1}/{len(idx)}  {time.time()-t0:.0f}s  {counts}", flush=True)
    print(json.dumps({"name": a.name, "n": len(idx), "outcomes": counts,
                      "elapsed_s": round(time.time() - t0, 1)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
