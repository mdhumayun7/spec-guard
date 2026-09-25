"""Unified control and analysis for any two experiment cells.

Replaces b0_control.py, c5_control.py and the ad-hoc box-size / flip-count
one-liners. No GPU: reads archived records only.

    python exp/analyze.py --a <tagA> --b <tagB>
    python exp/analyze.py --a b0clip_refcoco --b b0_refcoco
    python exp/analyze.py --a c5_refcoco --b grid_refcoco_7B_depth_cond
    python exp/analyze.py --grid                # the whole selection table

Tags are matched against results/records/*<tag>.jsonl and, failing that,
outputs/runs/*<tag>/records.jsonl, so a cell works before it is archived.

Every comparison verifies the index join by query-string equality before
reporting anything. A mismatch is fatal, not a warning: two runs in a different
order cannot be compared and a silent misalignment would look like a result.
"""
import argparse
import glob
import json
import sys


def load(tag):
    for pat in (f"results/records/*{tag}.jsonl",
                f"outputs/runs/*{tag}/records.jsonl"):
        fs = sorted(glob.glob(pat))
        if fs:
            return [json.loads(l) for l in open(fs[-1])], fs[-1]
    return None, None


def acc(rs):
    return 100.0 * sum(r["iou"] >= 0.5 for r in rs) / len(rs) if rs else float("nan")


def area(b):
    return (b[2] - b[0]) * (b[3] - b[1]) if b else None


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else float("nan")


def kinds(rs):
    d = {}
    for r in rs:
        d[r["kind"]] = d.get(r["kind"], 0) + 1
    return d


def compare(ta, tb):
    a, fa = load(ta)
    b, fb = load(tb)
    if a is None:
        sys.exit(f"[FATAL] no records for tag: {ta}")
    if b is None:
        sys.exit(f"[FATAL] no records for tag: {tb}")

    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    mism = [i for i in range(n) if a[i]["query"] != b[i]["query"]]
    if mism:
        sys.exit(f"[FATAL] query mismatch at indices {mism[:5]} — "
                 f"different sampling order, not comparable")

    print(f"\n{'=' * 72}")
    print(f"  {ta}   vs   {tb}      n={n}   index join verified")
    print(f"{'=' * 72}")
    print(f"  A: {fa}")
    print(f"  B: {fb}")
    print(f"\n  return kinds  A {kinds(a)}")
    print(f"                B {kinds(b)}")

    ok = [i for i in range(n) if a[i]["kind"] == "patch" and b[i]["kind"] == "patch"]

    print(f"\n  {'subset':<32} {'A':>8} {'B':>8} {'A-B':>8}")
    print(f"  {'-' * 32} {'-' * 8} {'-' * 8} {'-' * 8}")
    x, y = acc(a), acc(b)
    print(f"  {'all samples':<32} {x:7.2f}% {y:7.2f}% {x - y:+8.2f}")
    x, y = acc([a[i] for i in ok]), acc([b[i] for i in ok])
    print(f"  {'both returned a patch (n=%d)' % len(ok):<32} {x:7.2f}% {y:7.2f}% {x - y:+8.2f}")
    for name, flag in (("spatial", True), ("non-spatial", False)):
        idx = [i for i in ok if bool(a[i].get("is_spatial")) == flag]
        if idx:
            x, y = acc([a[i] for i in idx]), acc([b[i] for i in idx])
            print(f"  {'%s (n=%d)' % (name, len(idx)):<32} {x:7.2f}% {y:7.2f}% {x - y:+8.2f}")

    # --- box geometry: is one side systematically choosing differently sized boxes?
    gt = median(area(r["gt_xyxy"]) for r in a)
    ma = median(area(r.get("pred_xyxy")) for r in a)
    mb = median(area(r.get("pred_xyxy")) for r in b)
    print(f"\n  median box area   GT {gt:8.0f}   A {ma:8.0f} ({ma / gt:.2f}x)   "
          f"B {mb:8.0f} ({mb / gt:.2f}x)")

    # --- flips: an average hides whether a change is systematic or noisy
    broke = sum(1 for i in range(n) if b[i]["iou"] >= 0.5 > a[i]["iou"])
    fixed = sum(1 for i in range(n) if a[i]["iou"] >= 0.5 > b[i]["iou"])
    both = sum(1 for i in range(n) if a[i]["iou"] >= 0.5 and b[i]["iou"] >= 0.5)
    print(f"\n  A fixed what B got wrong : {fixed}")
    print(f"  A broke what B got right : {broke}")
    print(f"  both correct             : {both}")
    if fixed:
        print(f"  break:fix ratio          : {broke / fixed:.2f}")


SELECTION_GRID = [
    # label,                tag,                       dataset
    ("B0            [0]",   "b0_refcoco",              "refcoco"),
    ("B0-clip  rerank",     "b0clip_refcoco",          "refcoco"),
    ("B0-oracle select",    "e2_b0oracle_refcoco",     "refcoco"),
    ("B0            [0]",   "b0_refcoco+",             "refcoco+"),
    ("B0-clip  rerank",     "b0clip_refcocoplus",      "refcoco+"),
    ("B0-oracle select",    "e2_b0oracle_refcocoplus", "refcoco+"),
]


def grid():
    print(f"\n  {'cell':<20} {'dataset':<10} {'overall':>9} {'spatial':>9} {'non-sp':>9}")
    print(f"  {'-' * 20} {'-' * 10} {'-' * 9} {'-' * 9} {'-' * 9}")
    for label, tag, ds in SELECTION_GRID:
        rs, _ = load(tag)
        if rs is None:
            print(f"  {label:<20} {ds:<10} {'--':>9} {'--':>9} {'--':>9}   (missing: {tag})")
            continue
        sp = [r for r in rs if r.get("is_spatial")]
        ns = [r for r in rs if not r.get("is_spatial")]
        print(f"  {label:<20} {ds:<10} {acc(rs):8.2f}% {acc(sp):8.2f}% {acc(ns):8.2f}%")
    print("\n  oracle rows leak ground truth: diagnostic bounds, not results.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", help="tag of the first cell")
    ap.add_argument("--b", help="tag of the second cell")
    ap.add_argument("--grid", action="store_true", help="print the selection grid")
    args = ap.parse_args()
    if args.grid:
        grid()
    elif args.a and args.b:
        compare(args.a, args.b)
    else:
        ap.error("give --a and --b, or --grid")


if __name__ == "__main__":
    main()
