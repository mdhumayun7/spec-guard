#!/usr/bin/env python3
"""GIoU sensitivity of the exact-set metric (item C6).

Why: the GREC reference implementation (mdetr/datasets/refexp.py in
github.com/henghuiding/gRefCOCO) matches boxes on generalized IoU at 0.5, while
this project's scorer (scripts/e30_e31_analyze.py) matches on plain IoU at 0.5.
Published Pr rows are placed beside this project's exact-set column, so the size
of that convention difference has to be measured, not argued.

What it does: recomputes exact-set from the archived E30 records under both
conventions and writes results/e30/giou_sensitivity.json. No model, no GPU, no
new run: archived JSON only.

Controls, printed and stored, both must pass before the output is used:
  (c1) the IoU path reproduces the registered exact-set of results/e30/<split>_results.json;
  (c2) row counts and record counts match the manifest, with no missing rows.

Definitions, to match the scorer exactly:
  iou  - intersection over union, boxes xyxy.
  giou - iou minus |C \\ (A u B)| / |C|, C the smallest enclosing box (Rezatofighi
         et al., CVPR 2019). giou <= iou always, so a 0.5 threshold on giou is
         the stricter rule.
  exact-set - every target matched and no extra box; on a no-target row, an
         empty answer scores 1 and any box scores 0.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def giou(a, b):
    v = iou(a, b)
    cx1, cy1 = min(a[0], b[0]), min(a[1], b[1])
    cx2, cy2 = max(a[2], b[2]), max(a[3], b[3])
    c = max(0.0, cx2 - cx1) * max(0.0, cy2 - cy1)
    if c <= 0:
        return v
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return v - (c - union) / c


def match(pred, gt, sim, thr=0.5):
    """greedy one-to-one matching, highest similarity first; returns TP, FP, FN"""
    pairs = sorted(((sim(p, g), i, j) for i, p in enumerate(pred) for j, g in enumerate(gt)), reverse=True)
    up, ug, tp = set(), set(), 0
    for v, i, j in pairs:
        if v < thr:
            break
        if i in up or j in ug:
            continue
        up.add(i)
        ug.add(j)
        tp += 1
    return tp, len(pred) - tp, len(gt) - tp


def exact(pred, gt, sim):
    if not gt:
        return float(not pred)
    tp, fp, fn = match(pred, gt, sim)
    return float(fp == 0 and fn == 0)


def self_test():
    """control (c0): both metrics on hand-made cases"""
    b = [0.0, 0.0, 10.0, 10.0]
    assert iou(b, b) == 1.0 and giou(b, b) == 1.0
    far = [100.0, 100.0, 110.0, 110.0]
    assert iou(b, far) == 0.0 and giou(b, far) < 0.0, "giou must be negative for disjoint boxes"
    touch = [10.0, 0.0, 20.0, 10.0]
    assert giou(b, touch) <= iou(b, touch), "giou must never exceed iou"
    assert exact([], [], iou) == 1.0 and exact([b], [], iou) == 0.0
    assert exact([b], [b], giou) == 1.0
    return True


def pct(v):
    return round(100 * (sum(v) / len(v)), 2) if v else None


def load_records(runs_dir, tag):
    recs = {}
    for f in sorted((REPO / runs_dir).glob(f"{tag}_shard*of*.jsonl")):
        if "_smoke" in f.name:
            continue
        for line in open(f):
            x = json.loads(line)
            recs[x["id"]] = x
    return recs


def pred_of(recs, r, key):
    x = recs.get(r["id"]) or {}
    if x.get("error"):
        return []
    if key == "vlm":
        return x.get("vlm_boxes") or []
    return x.get("answer_boxes") or []


GROUPS = {"all": lambda r: True,
          "none": lambda r: r["n_targets"] == 0,
          "single": lambda r: r["n_targets"] == 1,
          "multiple": lambda r: r["n_targets"] > 1}

SYSTEMS = {"router": "router", "qwen3vl": "vlm"}


# label -> (manifest, runs directory, run tag, registered results file)
SPLITS = {
    "testA": ("eval/sample_ids/e30_grefcoco_testA.jsonl", "results/e30/runs", "e30_testA",
              "results/e30/e30_testA_results.json", {"router": "router", "qwen3vl": "qwen3vl"}),
    "testB": ("eval/sample_ids/e30_grefcoco_testB.jsonl", "results/e30/runs", "e30_testB",
              "results/e30/e30_testB_results.json", {"router": "router", "qwen3vl": "qwen3vl"}),
    "confirmation": ("eval/sample_ids/e32_grefcoco_conf.jsonl", "results/e32/runs", "e32_conf",
                     "results/e32/e32_e33_conf_results.json", {"router": "router", "qwen3vl": "vlm"}),
}


def run_split(split):
    man_rel, runs_dir, tag, reg_rel, reg_key = SPLITS[split]
    rows = [json.loads(l) for l in open(REPO / man_rel)]
    recs = load_records(runs_dir, tag)

    registered = json.load(open(REPO / reg_rel))

    out = {"split": split, "manifest": man_rel, "runs": runs_dir, "rows": len(rows), "records": len(recs),
           "missing": sum(1 for r in rows if r["id"] not in recs),
           "extra_records": len(set(recs) - {r["id"] for r in rows}),
           "systems": {}}

    for sysname, key in SYSTEMS.items():
        per = {m: [exact(pred_of(recs, r, key), r["gt"], sim) for r in rows]
               for m, sim in (("iou", iou), ("giou", giou))}
        block = {}
        for g, fn in GROUPS.items():
            keep = [i for i, r in enumerate(rows) if fn(r)]
            e_iou = pct([per["iou"][i] for i in keep])
            e_giou = pct([per["giou"][i] for i in keep])
            block[g] = {"n": len(keep), "exact_set_iou": e_iou, "exact_set_giou": e_giou,
                        "delta": None if e_iou is None or e_giou is None else round(e_giou - e_iou, 2)}
        # control c1: the IoU path must reproduce the registered figure
        reg = registered.get("scores", {}).get(reg_key[sysname], {}).get("all", {}).get("exact_set")
        block["control_registered_exact_set_all"] = reg
        block["control_iou_reproduces_registered"] = (reg is not None and block["all"]["exact_set_iou"] == reg)
        out["systems"][sysname] = block

    out["control_rows_ok"] = out["missing"] == 0 and out["extra_records"] == 0
    out["control_passed"] = out["control_rows_ok"] and all(
        out["systems"][s]["control_iou_reproduces_registered"] for s in SYSTEMS)
    return out


def main():
    result = {"item": "C6", "metric_self_test": self_test(), "splits": {}}
    for split in SPLITS:
        result["splits"][split] = run_split(split)
    result["control_passed"] = all(v["control_passed"] for v in result["splits"].values())

    dest = REPO / "results/e30/giou_sensitivity.json"
    dest.write_text(json.dumps(result, indent=1) + "\n")

    for split, v in result["splits"].items():
        print(f"\n=== {split} === rows {v['rows']} records {v['records']} missing {v['missing']} "
              f"extra {v['extra_records']}")
        for s, b in v["systems"].items():
            ok = "PASS" if b["control_iou_reproduces_registered"] else "FAIL"
            print(f"  {s}: control IoU exact-set all = {b['all']['exact_set_iou']} "
                  f"vs registered {b['control_registered_exact_set_all']}  [{ok}]")
            for g in GROUPS:
                print(f"    {g:<9} n={b[g]['n']:<6} IoU {b[g]['exact_set_iou']}  "
                      f"GIoU {b[g]['exact_set_giou']}  delta {b[g]['delta']}")
    print(f"\ncontrol_passed: {result['control_passed']}")
    print(f"written: {dest}")


if __name__ == "__main__":
    main()
