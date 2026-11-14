#!/usr/bin/env python3
"""Spec-Guard G1 and G2 evaluated offline on archived records.

G1 and G2 are routing decisions: when a check fires, the program's prediction
is discarded and the perception module's prediction for the same sample is
used instead. That prediction is already archived in the B0 records of the
same stack, dataset and sample index, so the two checks can be evaluated with
no execution and no GPU.

The checks are implemented from docs/specguard_spec.md, which was committed
before this script was written. Neither check sees the outcome of either
branch when it decides.

Lower bound, and why: the archived B0 run still falls back to the whole image
where no detection passes its threshold, on 2.32 percent of legacy and 32.58
percent of modern samples. Routing to it therefore inherits that defect, and
the accuracy reported here understates what the same checks give once the
corrected baseline is available.

Usage:
  python scripts/specguard_offline.py --stack legacy --dataset refcoco
  python scripts/specguard_offline.py --stack legacy --dataset refcoco --cells c5_ds c2_ds
"""
import argparse
import ast
import csv
import glob
import json
import pickle
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
E7 = REPO / "results" / "phase2a_e7" / "records"
OUT = REPO / "results" / "phase2b_offline"
DATA = Path("/home/mazaveri/hpc-prog/humayun/vipergpt_store/data")

FIND = re.compile(r"""\.find\(\s*(['"])(.*?)\1""", re.S)
FENCE = re.compile(r"^\s*```")

STOP = {
    "a", "an", "the", "of", "in", "on", "at", "to", "with", "and", "or", "is",
    "are", "was", "were", "be", "being", "been", "that", "this", "these",
    "those", "it", "its", "as", "by", "for", "from", "has", "have", "had",
    "there", "s", "side",
}

MANIFEST = {
    "refcoco":  ("refcoco",  "refs(unc).p", "eval/sample_ids/refcoco_testA_full_fileorder.tsv"),
    "refcocop": ("refcoco+", "refs(unc).p", "eval/sample_ids/refcocop_testA_full_fileorder.tsv"),
    "refcocog": ("refcocog", "refs(umd).p", "eval/sample_ids/refcocog_test_full_fileorder.tsv"),
}


def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def strip_fence(src):
    lines = src.split("\n")
    if lines and FENCE.match(lines[0]):
        lines = lines[1:]
    while lines and lines[-1].strip() == "":
        lines.pop()
    if lines and FENCE.match(lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines)


def norm(tok):
    t = re.sub(r"[^a-z0-9]", "", tok.lower())
    if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    return t


def content_words(text):
    return {w for w in (norm(t) for t in text.split()) if w and w not in STOP}


def g1_fires(program):
    """Contract check, from the spec: does not parse, no entry point, or a
    return that cannot yield an ImagePatch."""
    src = strip_fence(str(program))
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return True, "does not parse"
    fn = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "execute_command":
            fn = node
            break
    if fn is None:
        return True, "no execute_command"
    returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return) and n.value is not None]
    if not returns:
        return True, "no return value"
    bad = 0
    for r in returns:
        v = r.value
        if isinstance(v, ast.Constant) and isinstance(v.value, (str, bool, int, float)):
            bad += 1
        elif isinstance(v, (ast.List, ast.Tuple, ast.Dict, ast.Set)):
            bad += 1
        elif isinstance(v, ast.JoinedStr):
            bad += 1
    if bad == len(returns):
        return True, "every return is a non-patch literal"
    return False, ""


def g2_fires(program, query):
    """Query preservation: content words of the expression absent from every
    find() argument."""
    args = [m.group(2) for m in FIND.finditer(strip_fence(str(program)))]
    if not args:
        return False, ""          # no find call is G1's business, not G2's
    want = content_words(query)
    if not want:
        return False, ""
    got = set()
    for a in args:
        got |= content_words(a)
    missing = want - got
    if missing:
        return True, "missing: " + " ".join(sorted(missing))
    return False, ""


def image_sizes(dataset):
    vdir, rf, man = MANIFEST[dataset]
    refs = pickle.load(open(DATA / "refcoco" / vdir / rf, "rb"))
    inst = json.load(open(DATA / "refcoco" / vdir / "instances.json"))
    size = {im["id"]: (im["width"], im["height"]) for im in inst["images"]}
    byref = {r["ref_id"]: r for r in refs}
    with open(REPO / man, newline="") as fh:
        rows = {int(r[0]): int(r[1]) for r in list(csv.reader(fh, delimiter="\t"))[1:]}
    return {i: size[byref[rid]["image_id"]] for i, rid in rows.items()}


def programs_for(cell, dataset):
    """Resolve the program file for a cell from the E7 cell lists."""
    want = f"{cell}_{dataset}"
    for cfg in ("configs/e7_cells.txt", "configs/e12_yi_cells.txt"):
        for line in open(REPO / cfg):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            ds, split, prog, tag = s.split()
            if tag == want:
                hits = sorted(glob.glob(str(REPO / prog)))
                if hits:
                    return hits[-1]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", required=True, choices=["legacy", "modern"])
    ap.add_argument("--dataset", required=True, choices=sorted(MANIFEST))
    ap.add_argument("--cells", nargs="*", default=None)
    ap.add_argument("--records-dir", default=None, help="default results/phase2a_e7/records")
    ap.add_argument("--prefix", default=None, help="record file prefix, default e7_<stack>_")
    ap.add_argument("--b0", default="archived", choices=["archived", "corrected"],
                    help="routing target: archived E7 B0, or corrected B0 from E14 (D33)")
    ap.add_argument("--out-dir", default=None, help="default results/phase2b_offline")
    args = ap.parse_args()

    RD = REPO / args.records_dir if args.records_dir else E7
    pre = args.prefix or f"e7_{args.stack}_"
    suf = f"_{args.dataset}_records.jsonl"
    avail = sorted(p.name[len(pre):-len(suf)] for p in RD.glob(f"{pre}*{suf}"))
    cells = args.cells or [c for c in avail if c != "b0"]

    if args.b0 == "archived":
        b0 = {int(r["index"]): r for r in
              (json.loads(l) for l in open(E7 / f"e7_{args.stack}_b0{suf}"))}
    else:
        b0 = {}
        for l in open(REPO / f"results/phase2a_e14/e14_{args.stack}_{args.dataset}_test.jsonl"):
            r = json.loads(l)
            tp = r["top1_pred"]
            b0[int(r["index"])] = {"query": r["query"], "pred_xyxy": tp,
                                   "iou": iou(tp, r["gt_xyxy"]) if tp else 0.0}
    sizes = image_sizes(args.dataset)

    if args.b0 == "archived":
        print(f"\n{args.stack} {args.dataset}   routing target: archived B0 "
              f"(still falls back to the whole image, so these are lower bounds)")
    else:
        print(f"\n{args.stack} {args.dataset}   routing target: corrected B0 (E14, D33)   "
              f"records: {RD.relative_to(REPO)}/{pre}*")
    hdr = (f"{'cell':10s} {'n':>6s} {'prog':>7s} {'B0':>7s} {'G1%':>6s} {'G2%':>6s} "
           f"{'+G1':>7s} {'+G2':>7s} {'+both':>7s}")
    print(hdr)
    print("-" * len(hdr))

    report = {"stack": args.stack, "dataset": args.dataset,
              "routing_target": "archived B0 of the same stack",
              "note": ("G4 is not evaluated here: its action is the detector's top "
                       "detection unconditionally, which the archived B0 does not "
                       "provide. G1 and G2 gains are lower bounds for the same reason."),
              "cells": {}}
    if args.b0 == "corrected":
        report["routing_target"] = ("corrected B0 of the same stack (E14, D33): "
                                    "the detector's top detection, unconditionally")
        report["note"] = ("G4 is not evaluated here. The routing target is the corrected "
                          "B0, so G1 and G2 figures are not lower bounds.")
    if args.records_dir or args.prefix:
        report["records"] = f"{RD.relative_to(REPO)}/{pre}*"

    for cell in cells:
        pf = programs_for(cell, args.dataset)
        if pf is None:
            print(f"{cell:10s} no program file resolved")
            continue
        progs = [json.loads(l) for l in open(pf)]
        recs = [json.loads(l) for l in open(RD / f"{pre}{cell}{suf}")]
        if len(progs) != len(recs):
            print(f"{cell:10s} ABORT: {len(progs)} programs against {len(recs)} records")
            continue
        if args.b0 == "corrected" and any(r["query"] != b0[int(r["index"])]["query"] for r in recs):
            print(f"{cell:10s} ABORT: corrected B0 queries do not match the records")
            continue

        n = len(recs)
        hit_prog = hit_b0 = 0
        fire1 = fire2 = 0
        hit_g1 = hit_g2 = hit_both = 0
        reasons1, reasons2 = {}, {}
        flagged1_hit = flagged1_n = 0
        g2_prog_hit = g2_b0_hit = g2_n = 0

        for p, r in zip(progs, recs):
            i = int(r["index"])
            gt = r["gt_xyxy"]
            ph = (r.get("iou") or 0) >= 0.5
            bp = b0[i].get("pred_xyxy")
            bh = (b0[i].get("iou") or 0) >= 0.5
            hit_prog += ph
            hit_b0 += bh

            f1, why1 = g1_fires(p.get("program", ""))
            f2, why2 = g2_fires(p.get("program", ""), r.get("query", ""))
            if f1:
                fire1 += 1
                reasons1[why1] = reasons1.get(why1, 0) + 1
                flagged1_n += 1
                flagged1_hit += ph
            if f2:
                fire2 += 1
                key = why2.split(":")[0]
                reasons2[key] = reasons2.get(key, 0) + 1
                g2_n += 1
                g2_prog_hit += ph
                g2_b0_hit += bh

            hit_g1 += bh if f1 else ph
            hit_g2 += bh if f2 else ph
            hit_both += bh if (f1 or f2) else ph

        acc = lambda h: round(100 * h / n, 2)
        entry = {
            "n": n, "program_acc": acc(hit_prog), "b0_acc": acc(hit_b0),
            "g1_fire_pct": round(100 * fire1 / n, 2),
            "g2_fire_pct": round(100 * fire2 / n, 2),
            "acc_with_g1": acc(hit_g1), "acc_with_g2": acc(hit_g2),
            "acc_with_both": acc(hit_both),
            "g1_flagged_program_acc": round(100 * flagged1_hit / flagged1_n, 2) if flagged1_n else None,
            "g2_flagged_program_acc": round(100 * g2_prog_hit / g2_n, 2) if g2_n else None,
            "g2_flagged_b0_acc": round(100 * g2_b0_hit / g2_n, 2) if g2_n else None,
            "g1_reasons": reasons1,
            "programs_file": Path(pf).name,
        }
        report["cells"][cell] = entry
        print(f"{cell:10s} {n:6d} {entry['program_acc']:7.2f} {entry['b0_acc']:7.2f} "
              f"{entry['g1_fire_pct']:5.1f}% {entry['g2_fire_pct']:5.1f}% "
              f"{entry['acc_with_g1']:7.2f} {entry['acc_with_g2']:7.2f} "
              f"{entry['acc_with_both']:7.2f}")

    print("\nP1 check, G1-flagged samples: the program's accuracy on them should be near zero")
    for c, e in report["cells"].items():
        if e["g1_flagged_program_acc"] is not None:
            print(f"  {c:10s} flagged {e['g1_fire_pct']:5.1f}%  "
                  f"program acc on flagged {e['g1_flagged_program_acc']:6.2f}")
    print("\nP2 check, G2-flagged samples: B0 should beat the program on them")
    for c, e in report["cells"].items():
        if e["g2_flagged_program_acc"] is not None:
            d = e["g2_flagged_b0_acc"] - e["g2_flagged_program_acc"]
            print(f"  {c:10s} program {e['g2_flagged_program_acc']:6.2f}  "
                  f"B0 {e['g2_flagged_b0_acc']:6.2f}  diff {d:+6.2f}")

    OD = REPO / args.out_dir if args.out_dir else OUT
    OD.mkdir(parents=True, exist_ok=True)
    dest = OD / f"specguard_g1g2_{args.stack}_{args.dataset}.json"
    with open(dest, "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"\nwritten to {dest.relative_to(REPO)}")


if __name__ == "__main__":
    main()
