"""E7 table: legacy against modern on identical programs. Reads archived JSON only."""
import glob, json

PHASE1 = {  # Phase 1 full-split tables, for reference only
    ("refcoco", "b0"): 53.40, ("refcocop", "b0"): 49.00, ("refcocog", "b0"): 52.73,
    ("refcoco", "c1_q7"): 0.00, ("refcoco", "c2_q7"): 38.66,
    ("refcoco", "c3_q7"): 35.60, ("refcoco", "c4_q7"): 42.83, ("refcoco", "c5_q7"): 47.11,
    ("refcoco", "c1_ds"): 0.00, ("refcoco", "c2_ds"): 30.65,
    ("refcoco", "c3_ds"): 42.32, ("refcoco", "c4_ds"): 44.14, ("refcoco", "c5_ds"): 49.96,
    ("refcoco", "c1_yi"): 4.03, ("refcoco", "c2_yi"): 45.24, ("refcoco", "c5_yi"): 46.53,
    ("refcocop", "c1_q7"): 0.00, ("refcocop", "c2_q7"): 28.55,
    ("refcocop", "c3_q7"): 26.91, ("refcocop", "c4_q7"): 38.02, ("refcocop", "c5_q7"): 43.05,
    ("refcocop", "c1_ds"): 0.00, ("refcocop", "c2_ds"): 25.31,
    ("refcocop", "c3_ds"): 36.13, ("refcocop", "c4_ds"): 39.52, ("refcocop", "c5_ds"): 43.26,
    ("refcocog", "c2_q7"): 25.48, ("refcocog", "c4_q7"): 34.31, ("refcocog", "c5_q7"): 36.14,
    ("refcocog", "c2_ds"): 26.67, ("refcocog", "c4_ds"): 38.51, ("refcocog", "c5_ds"): 41.52,
}

def load(stack, tag):
    """Accuracy straight from the per-sample records. Weighting the rounded
    subset accuracies from summary.json costs up to about 0.05 points."""
    fs = sorted(glob.glob(f"outputs/runs/*e7_{stack}_{tag}/records.jsonl"))
    if not fs:
        return None
    n = hit = 0
    for line in open(fs[-1]):
        r = json.loads(line)
        n += 1
        iou = r.get("iou")
        hit += 1 if (iou is not None and iou >= 0.5) else 0
    return {"n": n, "overall": 100.0 * hit / n if n else 0.0}

cells = [l.split()[3] for l in open("configs/e7_cells.txt")
         if l.strip() and not l.startswith("#")]

print(f"{'cell':<18}{'n':>6}{'legacy':>9}{'modern':>9}{'delta':>9}{'phase1':>9}")
print("-" * 60)
for tag in cells:
    a, b = load("legacy", tag), load("modern", tag)
    if not a or not b:
        print(f"{tag:<18}{'missing':>6}"); continue
    ds = ("refcocog" if tag.endswith("refcocog")
          else "refcocop" if tag.endswith("refcocop") else "refcoco")
    cond = tag.rsplit("_", 1)[0]
    p1 = PHASE1.get((ds, cond))
    print(f"{tag:<18}{a['n']:>6}{a['overall']:>9.2f}{b['overall']:>9.2f}"
          f"{b['overall']-a['overall']:>+9.2f}" + (f"{p1:>9.2f}" if p1 is not None else f"{'-':>9}"))
