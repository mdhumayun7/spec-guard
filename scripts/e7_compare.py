"""E7 table: legacy against modern on identical programs. Reads archived JSON only."""
import glob, json

PHASE1 = {  # full testA, Phase 1 tables, for reference only
    ("refcoco", "b0"): 53.40, ("refcocop", "b0"): 49.00,
    ("refcoco", "c1_q7"): 0.00, ("refcoco", "c2_q7"): 38.66,
    ("refcoco", "c5_q7"): 47.11, ("refcoco", "c5_ds"): 49.96,
    ("refcocop", "c1_q7"): 0.00, ("refcocop", "c2_q7"): 28.55,
    ("refcocop", "c5_q7"): 43.05, ("refcocop", "c5_ds"): 43.26,
}

def load(stack, tag):
    fs = sorted(glob.glob(f"outputs/runs/*e7_{stack}_{tag}/summary.json"))
    if not fs:
        return None
    d = json.load(open(fs[-1]))
    s, n = d["spatial"], d["non_spatial"]
    ov = (s["n"]*s["acc_iou50"] + n["n"]*n["acc_iou50"]) / d["n"]
    return {"n": d["n"], "overall": ov,
            "spatial": s["acc_iou50"], "non_spatial": n["acc_iou50"]}

cells = [l.split()[3] for l in open("configs/e7_cells.txt")
         if l.strip() and not l.startswith("#")]

print(f"{'cell':<18}{'n':>6}{'legacy':>9}{'modern':>9}{'delta':>9}{'phase1':>9}")
print("-" * 60)
for tag in cells:
    a, b = load("legacy", tag), load("modern", tag)
    if not a or not b:
        print(f"{tag:<18}{'missing':>6}"); continue
    ds = "refcocop" if tag.endswith("refcocop") else "refcoco"
    cond = tag.rsplit("_", 1)[0]
    p1 = PHASE1.get((ds, cond))
    print(f"{tag:<18}{a['n']:>6}{a['overall']:>9.2f}{b['overall']:>9.2f}"
          f"{b['overall']-a['overall']:>+9.2f}" + (f"{p1:>9.2f}" if p1 is not None else f"{'-':>9}"))
