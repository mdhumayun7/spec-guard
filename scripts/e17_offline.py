#!/usr/bin/env python
"""E17 systems S2 (B0) and S3 (rule baseline), computed offline from the SAM 3 pass.

  --select : on dev, evaluates the pre-registered grid and writes the chosen settings
             to results/e17/selection.json. tau (S2 and S3) is chosen by the mean of the
             dev ordinal, multi and single F1 of S2; alpha and nms (S3) by dev ordinal F1
             at that tau. Ties go to the earlier grid value.
  --apply  : writes prediction files for a set with the settings in selection.json.

  python scripts/e17_offline.py --select
  python scripts/e17_offline.py --apply --set test
"""
import argparse, json, os, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import score_sample, iou  # noqa: E402
from ordinal_template import select  # noqa: E402

TAUS = [0.3, 0.4, 0.5, 0.6, 0.7]
ALPHAS = [0.3, 0.5, 0.7, 1.0]
NMS = [0.0, 0.5]
OUT = REPO / "results" / "e17"
CATS = ["ordinal", "multi", "single"]


def load(set_):
    man = {json.loads(l)["id"]: json.loads(l)
           for l in open(REPO / f"eval/sample_ids/openref_e17_{set_}.jsonl")}
    cands = [json.loads(l) for l in open(OUT / "sam3_pass" / f"{set_}_cands.jsonl")]
    if {c["id"] for c in cands} != set(man):
        sys.exit(f"[FATAL] SAM 3 pass for {set_} does not cover the manifest")
    return man, cands


def above(q, tau):
    return [b for b, s in zip(q["boxes"], q["scores"]) if s >= tau]


def nms(boxes, thr):
    """boxes are already in descending score order."""
    if thr <= 0:
        return boxes
    keep = []
    for b in boxes:
        if all(iou(b, k) < thr for k in keep):
            keep.append(b)
    return keep


def s2_all(c, tau):
    return above(c["full"], tau)


def s2_top1(c):
    q = c["full"]
    return [q["boxes"][0]] if q["boxes"] else []


def s3(c, tau, alpha, nms_thr):
    if c["category"] != "ordinal" or not c.get("template") or "noun" not in c:
        return []
    b = select(c["template"], nms(above(c["noun"], tau), nms_thr), alpha)
    return [b] if b is not None else []


def mean_f1(man, cands, fn, cats):
    out = {}
    for cat in cats:
        v = [score_sample(man[c["id"]], fn(c))["f1"] for c in cands if c["category"] == cat]
        out[cat] = 100 * sum(v) / len(v) if v else None
    return out


def do_select():
    man, cands = load("dev")
    grid_s2 = []
    for tau in TAUS:
        f = mean_f1(man, cands, lambda c: s2_all(c, tau), CATS)
        f["mean3"] = sum(f[k] for k in CATS) / 3
        grid_s2.append({"tau": tau, **f})
        print(f"S2 tau={tau}: " + "  ".join(f"{k} {v:.2f}" for k, v in f.items()), flush=True)
    best = max(grid_s2, key=lambda g: (g["mean3"], -TAUS.index(g["tau"])))
    tau = best["tau"]
    top1 = mean_f1(man, cands, s2_top1, CATS)
    print(f"S2 top-1: " + "  ".join(f"{k} {v:.2f}" for k, v in top1.items()))
    grid_s3 = []
    for a in ALPHAS:
        for n in NMS:
            f = mean_f1(man, cands, lambda c: s3(c, tau, a, n), ["ordinal"])["ordinal"]
            grid_s3.append({"alpha": a, "nms": n, "ordinal": f})
            print(f"S3 tau={tau} alpha={a} nms={n}: ordinal {f:.2f}", flush=True)
    b3 = max(grid_s3, key=lambda g: (g["ordinal"], -ALPHAS.index(g["alpha"]), -NMS.index(g["nms"])))
    sel = {"selected_on": "dev", "tau": tau, "alpha": b3["alpha"], "nms": b3["nms"],
           "grid_s2": grid_s2, "s2_top1_dev": top1, "grid_s3": grid_s3,
           "rule": "tau by mean of dev ordinal/multi/single F1 of S2 (all >= tau); "
                   "alpha, nms by dev ordinal F1 of S3 at that tau; ties to earlier grid value"}
    json.dump(sel, open(OUT / "selection.json", "w"), indent=1)
    print(f"selected tau={tau} alpha={b3['alpha']} nms={b3['nms']} -> results/e17/selection.json")


def do_apply(set_):
    sel = json.load(open(OUT / "selection.json"))
    man, cands = load(set_)
    systems = {"s2_b0_all": lambda c: s2_all(c, sel["tau"]),
               "s2_b0_top1": s2_top1,
               "s3_rule": lambda c: s3(c, sel["tau"], sel["alpha"], sel["nms"])}
    for name, fn in systems.items():
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        rows = [c for c in cands if name != "s3_rule" or c["category"] == "ordinal"]
        with open(d / f"{set_}_preds.jsonl", "w") as fh:
            for c in rows:
                fh.write(json.dumps({"id": c["id"], "category": c["category"], "boxes": fn(c)}) + "\n")
        with open(d / f"{set_}_manifest.jsonl", "w") as fh:
            for c in rows:
                fh.write(json.dumps(man[c["id"]]) + "\n")
        print(f"{name}: {len(rows)} predictions -> {d}/{set_}_preds.jsonl")
    if set_ != "dev":
        unparsed = sum(1 for c in cands if c["category"] == "ordinal" and not c.get("template"))
        print(f"{set_} ordinal templates unparsed: {unparsed}")


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--select", action="store_true")
    g.add_argument("--apply", action="store_true")
    ap.add_argument("--set", default="dev", choices=["dev", "test"])
    a = ap.parse_args()
    do_select() if a.select else do_apply(a.set)


if __name__ == "__main__":
    main()
