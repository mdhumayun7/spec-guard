"""A2: Paper 1 Table I, RefCOCO+ testA, 2021-22 stack, DeepSeek-Coder-V2-Lite C5 minus corrected B0.
Uses the functions of scripts/e18_e7_compare.py (cluster bootstrap by ref_id, 10,000 draws, seed 4).
Control first: C5 47.05 and B0 48.93 must reproduce Table I, and the rows must align, before the interval is written."""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from e18_e7_compare import iou, cluster_ci  # noqa: E402

C5 = "results/e18_e7/records/e7_legacy_d34_c5_ds_refcocop_records.jsonl"
B0 = "results/phase2a_e14/e14_legacy_refcocop_test.jsonl"
N = 5726
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
load = lambda p: {r["index"]: r for r in map(json.loads, open(p))}
c5, b0 = load(C5), load(B0)
assert len(c5) == N and len(b0) == N and set(c5) == set(b0), (len(c5), len(b0))
idx = sorted(c5)
q_equal = sum(c5[i]["query"] == b0[i]["query"] for i in idx)
gt_equal = sum(all(abs(a - b) < 1e-6 for a, b in zip(c5[i]["gt_xyxy"], b0[i]["gt_xyxy"])) for i in idx)
c5_hit = [float(c5[i]["iou"] >= 0.5) for i in idx]
b0_hit = [float(b0[i]["top1_pred"] is not None and iou(b0[i]["top1_pred"], b0[i]["gt_xyxy"]) >= 0.5) for i in idx]
acc_c5, acc_b0 = round(100 * sum(c5_hit) / N, 2), round(100 * sum(b0_hit) / N, 2)
ctl = {"queries_equal": q_equal, "gt_equal": gt_equal, "acc_c5": acc_c5, "acc_b0": acc_b0,
       "expected": {"c5": 47.05, "b0": 48.93}}
ctl["passed"] = q_equal == N and gt_equal == N and acc_c5 == 47.05 and acc_b0 == 48.93
print("control", json.dumps(ctl))
if not ctl["passed"]:
    print("first B0 record keys:", sorted(b0[idx[0]].keys()))
    sys.exit("[STOP] control failed: interval not computed")
diff = {i: a - b for i, a, b in zip(idx, c5_hit, b0_hit)}
cluster = {i: b0[i]["ref_id"] for i in idx}
ci = cluster_ci(diff, cluster, draws=10000, seed=4)
point = round(100 * sum(diff.values()) / N, 2)
print("point", point, "cluster_ci returned", ci)
out = {"item": "Open_Items A2", "claim": "Paper 1 Table I, RefCOCO+ testA, 2021-22 stack, DeepSeek-Coder-V2-Lite C5 minus B0",
       "inputs": {C5: sha(C5), B0: sha(B0)}, "n": N, "control": ctl, "point_diff": point, "ci95": ci,
       "method": "paired per-row Acc@0.5 difference, ref_id cluster bootstrap, 10,000 draws, seed 4 (scripts/e18_e7_compare.py)",
       "paper_value": "-1.89 [-3.01, -0.75]"}
Path("results/e18_e7/legacy_c5_ds_refcocop_compare.json").write_text(json.dumps(out, indent=1, default=str))
print("wrote results/e18_e7/legacy_c5_ds_refcocop_compare.json")
