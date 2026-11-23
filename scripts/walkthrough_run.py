#!/usr/bin/env python
"""Pipeline walkthrough (fig_walkthrough): one run per path of the system, with every perception call logged.

Purpose: a figure that shows the pipeline running on real inputs - image and query, the normaliser line
and route (router), the generated or template program, the patches each find() returned, the checks, and
the answer against the ground truth and Qwen3-VL-8B. Illustrative, not evidence: numbers in the paper come
from the registered experiments.

Code: deploy/pipeline.py, the code of the demo and of E30/E31, unchanged. This script only wraps
pipe.bus.call (the module bus every ImagePatch method calls) to log, per call, its name, its text argument,
the size of the image it was given, the boxes it returned (bus coordinates: left, lower, right, upper,
y from the bottom) or its boolean or numeric result. The wrapper calls the pipeline's own traced function,
so the pipeline's answer and its own trace are untouched.

Cases, fixed by this rule before the run (committed with this file); one per path:
  T  Router, route T: the first ordinal paraphrase row (P1 to P4) of eval/sample_ids/openref_e28_test.jsonl,
     in manifest order, routed T in E28 and answered correctly (F1 = 1) by the E28 template execution
     -> test:ordinal:00003#P1.
  E  Router, empty answer on an absent referent: the first gRefCOCO testA row in manifest order with no
     target, an empty E30 router answer and a non-empty Qwen3-VL-8B (S1) answer
     -> grefcoco_testA_130_386.
  A  Spec-Guard accepts the program: the D1 RefCOCO testB example recorded with route "program"
     (results/deploy/recorded/011.json; RefCOCO testB row 3).
  F  Spec-Guard falls back to B0: the D1 RefCOCO testB example recorded with route "B0"
     (results/deploy/recorded/009.json; RefCOCO testB row 2).
Settings: router cases as in E30 (writer qwen, no Spec-Guard fallback); Spec-Guard cases as in E31 and the
D1 page (writer deepseek, C5, property test); Qwen3-VL-8B (S1) on every case.

Amendment (23 November, after the first run, 5b48e3d): that run kept only the first 60 boxes of a call, and
find("drink") in case T returned 108, so the grouping could not be recomputed from the log. Every box is now
kept and the job is run again; the case rule, the pipeline and the control are unchanged.

Stages in the log: the first len(response["trace"]) calls are the program's execution (the pipeline copies
its trace right after execution); in Spec-Guard cases the property test's calls follow, then the detector-only
find() on the whole query (B0). Qwen3-VL-8B does not use the bus.

Control, written with the output, never edited: for each case the route and the answer boxes are compared
with the archived run (E28 template execution, E30 record, D1 recorded runs). Route T is deterministic given
the normaliser line; route P and Spec-Guard programs are regenerated greedily, and a difference is reported
(D28), not hidden. The figure states the control result.

Usage (GPU job): sbatch --gres=shard:72 scripts/run_walkthrough.sh
Output: results/walkthrough/walkthrough.json
"""
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "deploy"))
sys.path.insert(0, str(REPO / "scripts"))
from pipeline import Pipeline, git_commit, load_config  # noqa: E402

OUT = REPO / "results/walkthrough/walkthrough.json"


def jl(p):
    return {r["id"]: r for r in map(json.loads, open(p))}


def cases(cfg):
    from refcoco import RefcocoReplay
    man_or = jl(REPO / "eval/sample_ids/openref_e28_test.jsonl")
    man_g = jl(REPO / "eval/sample_ids/e30_grefcoco_testA.jsonl")
    ex28 = jl(REPO / "results/e28/programs/e28_test_template_exec_tau0.40_grp.jsonl")
    e30 = {}
    for f in sorted((REPO / "results/e30/runs").glob("e30_testA_shard*of2.jsonl")):
        if "smoke" not in f.name:
            e30.update(jl(f))
    rc = RefcocoReplay(cfg.get("store"))
    rc.load("refcoco_testB")
    out = []
    m = man_or["test:ordinal:00003#P1"]
    out.append({"key": "T", "path": "Router, route T", "mode": "openref", "id": m["id"], "query": m["expression"],
                "image": str(Path(cfg["data_root"]) / m["image"]), "gt": m["gt"],
                "archived": {"source": "E28 template execution", "route": "T", "answer_boxes": ex28[m["id"]]["boxes"] or []}})
    m = man_g["grefcoco_testA_130_386"]
    out.append({"key": "E", "path": "Router, absent referent", "mode": "openref", "id": m["id"], "query": m["expression"],
                "image": m["image"], "gt": m["gt"],
                "archived": {"source": "E30 record", "route": e30[m["id"]]["route"], "answer_boxes": e30[m["id"]]["answer_boxes"],
                             "vlm_boxes": e30[m["id"]].get("vlm_boxes")}})
    for key, path, n in (("A", "Spec-Guard accepts the program", "011"), ("F", "Spec-Guard falls back to B0", "009")):
        rec = json.load(open(REPO / f"results/deploy/recorded/{n}.json"))
        split, idx = rec["image"]["key"].split(":")
        idx = int(idx)
        r = rec["response"]
        assert rc.load(split)["rows"][idx]["query"] == rec["request"]["query"], (split, idx)
        out.append({"key": key, "path": path, "mode": "refcoco", "id": f"{split}:{idx}", "query": rec["request"]["query"],
                    "image": str(rc.image_path(split, idx)), "gt": [rc.load(split)["rows"][idx]["gt"]],
                    "archived": {"source": f"D1 recorded run {n}", "route": r["route"], "answer_boxes": r["answer_boxes"],
                                 "program": r.get("program")}})
    return out


def main():
    from PIL import Image
    cfg = load_config()
    cs = cases(cfg)
    pipe = Pipeline(cfg, with_vlm=True, coders=("qwen", "deepseek"))
    log = []
    inner = pipe.bus.call

    def logged(name, *args):
        out = inner(name, *args)
        e = {"call": name, "argument": next((a for a in args if isinstance(a, str)), None)}
        img = args[0] if args else None
        shp = getattr(img, "shape", None)
        e["image_hw"] = [int(v) for v in shp[-2:]] if shp is not None and len(shp) >= 2 else None
        if isinstance(out, (list, tuple)) and all(hasattr(b, "__len__") and len(b) >= 4 for b in out):
            e["n_out"] = len(out)
            e["boxes_bus"] = [[float(v) for v in b[:4]] for b in list(out)]
        elif isinstance(out, bool):
            e["result"] = out
        elif isinstance(out, (int, float)):
            e["result"] = float(out)
        elif isinstance(out, str):
            e["result"] = out
        log.append(e)
        return out

    pipe.bus.call = logged
    res = {"commit": git_commit(), "cold_start": pipe.cold, "rule": "see module docstring", "cases": []}
    for c in cs:
        log.clear()
        pil = Image.open(c["image"]).convert("RGB")
        t = time.time()
        if c["mode"] == "openref":
            full = pipe.run(pil, c["query"], spec_guard_fallback=False, compare_vlm=True, writer="qwen")
        else:
            full = pipe.run_refcoco(pil, c["query"], writer="deepseek", condition="c5", proptest=True, compare_vlm=True)
        full = json.loads(json.dumps(full, default=str))
        same_route = full.get("route") == c["archived"]["route"]
        same_boxes = [[round(v) for v in b] for b in (full.get("answer_boxes") or [])] == \
                     [[round(v) for v in b] for b in (c["archived"]["answer_boxes"] or [])]
        res["cases"].append({**{k: c[k] for k in ("key", "path", "mode", "id", "query", "gt", "archived")},
                             "image_size": list(pil.size), "response": full, "calls": list(log),
                             "wall_s": round(time.time() - t, 2),
                             "control": {"same_route": same_route, "same_answer_boxes": same_boxes}})
        print(c["key"], c["id"], "route", full.get("route"), "control", same_route, same_boxes, flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    print("written", OUT)


if __name__ == "__main__":
    main()
