"""E40 link 1 analysis (registered c9f9e9c, amendment 2). Control first; the equivalence test is read only if it
passes. Two one-sided tests at alpha 0.05: the 90 percent ref_id cluster-bootstrap interval of
(sam3 package - Transformers) Acc@0.5 must lie inside (-1, +1) points. The bootstrap is the method of
scripts/e18_e7_compare.py cluster_ci (10,000 draws, seed 4); its 95 percent interval is checked against cluster_ci."""
import hashlib, json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e18_e7_compare import cluster_ci, iou  # noqa: E402

E14 = "results/phase2a_e14/e14_modern_refcoco_test.jsonl"
SUM = "results/phase2a_e14/e14_modern_refcoco_test_summary.json"
PKG = "results/e40/link1_sam3pkg_records.jsonl"
OUT = "results/e40/link1_results.json"
N, MARGIN, DRAWS, SEED = 5657, 1.0, 10000, 4
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()  # noqa: E731

e14 = [json.loads(l) for l in open(E14)]
pkg = {}
for l in open(PKG):
    if l.strip():
        r = json.loads(l)
        assert r["index"] not in pkg, f"duplicate index {r['index']}"
        pkg[r["index"]] = r
summary_b0 = json.load(open(SUM))["corrected_b0_acc_iou50"]
hit = lambda p, g: float(p is not None and iou(p, g) >= 0.5)  # noqa: E731
a = {e["index"]: hit(e["top1_pred"], e["gt_xyxy"]) for e in e14}
acc_arc = round(100 * sum(a.values()) / N, 2)
ctl = {"e14_rows": len(e14), "pkg_rows": len(pkg), "index_sets_equal": set(pkg) == set(a),
       "ref_ids_equal": all(pkg[i]["ref_id"] == e14[i]["ref_id"] for i in pkg) if set(pkg) == set(a) else False,
       "archived_b0_recomputed": acc_arc, "archived_b0_summary": summary_b0}
ctl["passed"] = (len(e14) == N and len(pkg) == N and ctl["index_sets_equal"] and ctl["ref_ids_equal"]
                 and abs(acc_arc - summary_b0) <= 0.01)
print("control", json.dumps(ctl))
if not ctl["passed"]:
    sys.exit("[STOP] control failed: equivalence not evaluated")

b = {i: hit(pkg[i]["pred_xyxy"], e14[i]["gt_xyxy"]) for i in a}
diff = {i: b[i] - a[i] for i in a}
cluster = {i: e14[i]["ref_id"] for i in a}
pt, lo95, hi95 = cluster_ci(diff, cluster, DRAWS, SEED)
groups = {}
for i, c in cluster.items():
    groups.setdefault(c, []).append(i)
keys = sorted(groups)
rng = random.Random(SEED)
vals = []
for _ in range(DRAWS):  # identical to cluster_ci
    s = cnt = 0
    for _ in keys:
        g = groups[keys[rng.randrange(len(keys))]]
        s += sum(diff[i] for i in g); cnt += len(g)
    vals.append(s / cnt)
vals.sort()
lo90, hi90 = 100 * vals[int(0.05 * DRAWS)], 100 * vals[int(0.95 * DRAWS) - 1]
assert abs(100 * vals[int(0.025 * DRAWS)] - lo95) < 1e-9 and abs(100 * vals[int(0.975 * DRAWS) - 1] - hi95) < 1e-9
both = [i for i in a if pkg[i]["pred_xyxy"] is not None and e14[i]["top1_pred"] is not None]
agree = sum(iou(pkg[i]["pred_xyxy"], e14[i]["top1_pred"]) >= 0.9 for i in both)
res = {"experiment": "E40 link 1", "n": N, "inputs": {E14: sha(E14), PKG: sha(PKG)}, "control": ctl,
       "acc_transformers_e14": acc_arc, "acc_sam3_package": round(100 * sum(b.values()) / N, 2),
       "diff_pkg_minus_tf": round(pt, 2), "ci95": [round(lo95, 2), round(hi95, 2)], "ci90": [round(lo90, 2), round(hi90, 2)],
       "margin": MARGIN, "equivalent_tost": lo90 > -MARGIN and hi90 < MARGIN,
       "rows_both_detect": len(both), "share_top1_iou_ge_0.9_all_rows": round(100 * agree / N, 2),
       "pkg_errors": sum(bool(pkg[i]["error"]) for i in a), "pkg_no_detection": sum(pkg[i]["pred_xyxy"] is None for i in a),
       "method": "TOST alpha 0.05 via 90% ref_id cluster bootstrap (10,000 draws, seed 4); 95% from cluster_ci"}
Path(OUT).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
