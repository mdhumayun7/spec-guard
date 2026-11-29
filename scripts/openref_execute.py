#!/usr/bin/env python
"""E17 S4: execute generated programs on OpenRef images with the modern stack.

Same executor, ModuleBus and cfg as execute_refcoco (E7), with stack "modern", the
300 s timeout of the archived runs, and the SAM 3 threshold read from
results/e17/selection.json, so programs and the B0 baseline see the same detector
setting. Programs are joined to the manifest by id, with a query-equality check.

E25 (--primitives grouping): group_lines and order_from are added to the program namespace.
E27 (--manifest): programs are joined to another manifest (paraphrases); default unchanged.

Return handling (pre-registered as C5-L):
  ImagePatch            -> one box
  list/tuple of patches -> one box per patch; non-patch items are dropped and counted
  anything else, error  -> no box (scored as an empty prediction)
ImagePatch coordinates are bottom-left origin; boxes are written top-left xyxy.

  python scripts/openref_execute.py --programs results/e17/s4_programs/<tag>_programs.jsonl --set test
"""
import argparse, json, os, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
DATA = STORE + "/data/openref"

# E17 amendment 4, post hoc sensitivity only: Python builtins that generated programs use
# and that the executor's allow-list does not carry. Added at run time when
# --extra-builtins is given; the executor source and every default run are unchanged.
EXTRA_BUILTINS = {"next": next, "iter": iter, "isinstance": isinstance, "hasattr": hasattr,
                  "Exception": Exception, "IndexError": IndexError, "ValueError": ValueError,
                  "KeyError": KeyError, "TypeError": TypeError, "AttributeError": AttributeError,
                  "ZeroDivisionError": ZeroDivisionError, "StopIteration": StopIteration}


def is_patch(x):
    return hasattr(x, "left") and hasattr(x, "upper") and hasattr(x, "right") and hasattr(x, "lower")


def to_box(p, H):
    return [float(p.left), float(H - p.upper), float(p.right), float(H - p.lower)]


def convert(result, error, H):
    """Returns (kind, boxes, n_items, n_dropped)."""
    if error:
        return "error", [], 0, 0
    if result is None:
        return "none", [], 0, 0
    if is_patch(result):
        return "patch", [to_box(result, H)], 1, 0
    if isinstance(result, (list, tuple)):
        pats = [x for x in result if is_patch(x)]
        return "list", [to_box(x, H) for x in pats], len(result), len(result) - len(pats)
    if isinstance(result, bool):
        return "bool", [], 0, 0
    if isinstance(result, str):
        return "str", [], 0, 0
    return type(result).__name__, [], 0, 0


def done_ids(path):
    ids, good = set(), []
    if path.exists():
        for line in open(path):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                print("[resume] dropping partial last line", flush=True); break
            good.append(line); ids.add(r["id"])
        with open(path, "w") as fh:
            fh.writelines(good)
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--programs", required=True)
    ap.add_argument("--set", choices=["dev", "test"], required=True)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--suffix", default="",
                    help="appended to the output name, e.g. _d34 for runs after deviation D34")
    ap.add_argument("--extra-builtins", action="store_true",
                    help="post hoc sensitivity (E17 amendment 4): widen the executor allow-list")
    ap.add_argument("--stack", choices=["modern", "vlm"], default="modern",
                    help="E6 (D35): vlm answers find() with Qwen3-VL-8B; the default is unchanged")
    ap.add_argument("--vlm-cache", default=str(REPO / "results/e6/vlm_find_cache.jsonl"),
                    help="shared find() answer cache for --stack vlm")
    ap.add_argument("--primitives", choices=["none", "grouping"], default="none",
                    help="E25: expose group_lines and order_from (src/specguard/api/grouping.py) "
                         "to programs; the default is unchanged")
    ap.add_argument("--manifest", default=None,
                    help="E27: join programs to this manifest instead of openref_e17_<set>.jsonl; "
                         "the default is unchanged")
    ap.add_argument("--image-root", default=DATA,
                    help="E38: directory the manifest image paths are relative to (COCO images for "
                         "RefCOCO rows); the default, the OpenRef image directory, is unchanged")
    a = ap.parse_args()

    sel_path = REPO / "results/e17/selection.json"
    if not sel_path.exists():
        sys.exit("[FATAL] results/e17/selection.json missing: run e17_offline.py --select first")
    tau = float(json.load(open(sel_path))["tau"])

    man_path = Path(a.manifest) if a.manifest else REPO / f"eval/sample_ids/openref_e17_{a.set}.jsonl"
    man = {json.loads(l)["id"]: json.loads(l) for l in open(man_path)}
    progs = [json.loads(l) for l in open(a.programs)]
    for p in progs:
        m = man.get(p["id"])
        if m is None or m["expression"] != p["query"]:
            sys.exit(f"[FATAL] program {p['id']} does not join the {a.set} manifest")
    src = Path(a.programs)
    dest = src.with_name(src.name.replace("_programs.jsonl", f"_exec_tau{tau:.2f}{'_xb' if a.extra_builtins else ''}{'_vlm' if a.stack == 'vlm' else ''}{'_grp' if a.primitives == 'grouping' else ''}{a.suffix}.jsonl"))
    have = done_ids(dest)
    todo = [p for p in progs if p["id"] not in have]
    print(f"programs={len(progs)} done={len(have)} todo={len(todo)} tau={tau} out={dest}", flush=True)
    if not todo:
        print(f"executed 0 skipped {len(have)} failed 0"); return 0

    import numpy as np
    import torch
    from PIL import Image
    from specguard.api.executor import execute_program
    from specguard.api.vision_bus import ModuleBus
    from specguard.eval.execute_refcoco import _D
    assert torch.cuda.is_available(), "no GPU"
    if a.extra_builtins:
        import specguard.api.executor as _executor
        _executor._SAFE_BUILTINS.update(EXTRA_BUILTINS)
        print(f"extra builtins enabled: {sorted(EXTRA_BUILTINS)}", flush=True)
    if a.primitives == "grouping":
        import specguard.api.executor as _executor
        from specguard.api import grouping as _grouping
        _base_ns = _executor.build_namespace

        def _ns_with_grouping(bus):
            ns = _base_ns(bus)
            ns["group_lines"] = _grouping.group_lines
            ns["order_from"] = _grouping.order_from
            return ns
        _executor.build_namespace = _ns_with_grouping
        print("E25 primitives enabled: group_lines, order_from", flush=True)

    cfg_d = {
        "paths": {"pretrained_models": os.path.join(STORE, "pretrained_models")},
        "detect_thresholds": {"glip": 0.2, "sam3": tau},
        "stack": a.stack,
        "load_models": {"glip": True, "clip": True, "depth": True,
                        "xvlm": False, "blip2": False, "llm_qa": False},
        "crop_larger_margin": False,
        "ratio_box_area_to_image_area": 0.0,
        "device": "cuda:0",
        "max_detections": 0,
        "find_nms_iou": 0.0,
    }
    if a.stack == "vlm":
        cfg_d["vlm_find_cache"] = a.vlm_cache
    cfg = _D(cfg_d)
    bus = ModuleBus(cfg=cfg, mock=False)
    torch.cuda.reset_peak_memory_stats()

    t0, kinds = time.time(), {}
    with open(dest, "a") as fh:
        for k, p in enumerate(todo):
            m = man[p["id"]]
            pil = Image.open(os.path.join(a.image_root, m["image"])).convert("RGB")
            W, H = pil.size
            chw = torch.from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32"))
            ts = time.time()
            res = execute_program(p["program"], chw, bus, timeout_s=a.timeout)
            kind, boxes, n_items, n_drop = convert(res.result, res.error, H)
            kinds[kind] = kinds.get(kind, 0) + 1
            fh.write(json.dumps({"id": p["id"], "category": p["category"], "kind": kind,
                                 "boxes": boxes, "n_items": n_items, "n_dropped": n_drop,
                                 "error": res.error, "tau": tau,
                                 "exec_latency_s": round(time.time() - ts, 3)}) + "\n")
            fh.flush()
            if (k + 1) % 100 == 0:
                print(f"    {k+1}/{len(todo)}  {time.time()-t0:.0f}s  kinds {kinds}", flush=True)
    meta = {"programs": a.programs, "set": a.set, "tau": tau, "stack": a.stack, "suffix": a.suffix,
            "timeout_s": a.timeout, "return_kinds_this_run": kinds,
            "extra_builtins": sorted(EXTRA_BUILTINS) if a.extra_builtins else [],
            "primitives": a.primitives, "manifest": man_path.name, "image_root": a.image_root,
            "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "elapsed_s_this_run": round(time.time() - t0, 1)}
    if a.stack == "vlm":
        meta["vlm_find"] = bus._loaded["qwen3vl_find"].stats()
    json.dump(meta, open(str(dest).replace(".jsonl", "_meta.json"), "w"), indent=1)
    print(json.dumps(meta, indent=1))
    print(f"executed {len(todo)} skipped {len(have)} failed {kinds.get('error', 0)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
