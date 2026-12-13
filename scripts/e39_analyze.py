"""E39 (D46) analysis. Control C-E39 first; C3 and C4 are read only if it passes."""
import glob, hashlib, json, sys

def load(p):
    return [json.loads(l) for l in open(p)]

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def acc(rows):
    return round(100 * sum(r["iou"] >= 0.5 for r in rows) / len(rows), 2)

def run_records(tag):
    m = sorted(glob.glob(f"outputs/runs/*__m2_{tag}/records.jsonl"))
    if len(m) != 1:
        sys.exit(f"[FATAL] expected one run for {tag}, found {m}")
    return m[0]

N = 5657
ctl_p = run_records("e7_modern_e39ctl_c5_yi_refcoco")
arc_p = "results/e18_e7/records/e7_modern_d34_c5_yi_refcoco_records.jsonl"
ctl, arc = load(ctl_p), load(arc_p)
assert len(ctl) == N and len(arc) == N, (len(ctl), len(arc))
ci, ai = {r["index"]: r for r in ctl}, {r["index"]: r for r in arc}
assert set(ci) == set(ai) and len(ci) == N, "index sets differ"
same_query = sum(ci[i]["query"] == ai[i]["query"] for i in ci)
changed = [i for i in ci if (ci[i]["iou"] >= 0.5) != (ai[i]["iou"] >= 0.5)]
iou_diff = sum(abs(ci[i]["iou"] - ai[i]["iou"]) > 1e-6 for i in ci)
ctl_acc, arc_acc = acc(ctl), acc(arc)
passed = ctl_acc == 52.98 and arc_acc == 52.98 and len(changed) <= 6 and same_query == N
out = {"experiment": "E39", "deviation": "D46", "n": N,
       "control": {"records": ctl_p, "sha256": sha(ctl_p), "archived": arc_p, "archived_sha256": sha(arc_p),
                   "acc_control": ctl_acc, "acc_archived": arc_acc, "queries_equal": same_query,
                   "rows_hit_changed": len(changed), "changed_indices": changed[:50],
                   "rows_iou_differ_1e-6": iou_diff, "rule": "acc 52.98 and at most 6 rows change hit status",
                   "passed": passed}}
print(json.dumps(out["control"], indent=1))
if passed:
    for c, tag in (("C3", "e7_modern_d34_c3_yi_refcoco"), ("C4", "e7_modern_d34_c4_yi_refcoco")):
        p = run_records(tag); rows = load(p)
        assert len(rows) == N and len({r["index"] for r in rows}) == N, (c, len(rows))
        out[c] = {"records": p, "sha256": sha(p), "acc_iou50": acc(rows),
                  "errors": sum(bool(r.get("error")) for r in rows), "table1_value": {"C3": 49.73, "C4": 49.83}[c]}
        print(c, json.dumps(out[c]))
else:
    print("CONTROL FAILED: C3 and C4 not read")
json.dump(out, open("results/e39/e39_results.json", "w"), indent=1)
print("wrote results/e39/e39_results.json")
