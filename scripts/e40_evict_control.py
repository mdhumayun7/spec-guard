"""E40/E41 amendment 5 control: records produced with evict_cached_frame_outputs=True must equal the records
already produced without it, for the same (dataset, video, prompt). Rule (fixed before the run): object ids equal on
every frame, boxes within 1e-3 and probabilities within 1e-3 (GPU non-determinism), the same decoded frame count, no
error. Also reports the long-clip test (results/e41/e41_sam31_evictlong_records.jsonl): frames_ok and peak memory.
Usage: python scripts/e40_evict_control.py"""
import json, os, sys

PAIRS = [("results/e40/link2_sam31_records.jsonl", "results/e40/link2_sam31_evictctl_records.jsonl"),
         ("results/e40/link2_sam3_records.jsonl", "results/e40/link2_sam3_evictctl_records.jsonl"),
         ("results/e41/e41_sam31_records.jsonl", "results/e41/e41_sam31_evictctl_records.jsonl")]
LONG = "results/e41/e41_sam31_evictlong_records.jsonl"


def load(p):
    return {(r["dataset"], r["video"], r["prompt"]): r for r in map(json.loads, (l for l in open(p) if l.strip()))}


ok, report = True, {}
for main_p, ctl_p in PAIRS:
    if not os.path.exists(ctl_p):
        report[ctl_p] = "missing"; ok = False; continue
    m, c = load(main_p), load(ctl_p)
    rep = {"pairs": 0, "frames": 0, "ids_mismatch_frames": 0, "max_box_diff": 0.0, "max_prob_diff": 0.0, "problems": []}
    for k, rc in c.items():
        rep["pairs"] += 1
        if k not in m:
            rep["problems"].append(f"{k} not in main"); continue
        rm = m[k]
        if rc["error"] or rm["error"] or rc["decoded_frames"] != rm["decoded_frames"] or not rc["frames_ok"]:
            rep["problems"].append(f"{k}: error or frame count"); continue
        for t, fc in rc["frames"].items():
            fm = rm["frames"][t]
            rep["frames"] += 1
            if fc["ids"] != fm["ids"] or len(fc["boxes"]) != len(fm["boxes"]):
                rep["ids_mismatch_frames"] += 1; continue
            for bc, bm in zip(fc["boxes"], fm["boxes"]):
                rep["max_box_diff"] = max(rep["max_box_diff"], max(abs(x - y) for x, y in zip(bc, bm)))
            for pc, pm in zip(fc["probs"], fm["probs"]):
                rep["max_prob_diff"] = max(rep["max_prob_diff"], abs(pc - pm))
    rep["passed"] = (rep["pairs"] > 0 and not rep["problems"] and rep["ids_mismatch_frames"] == 0
                     and rep["max_box_diff"] <= 1e-3 and rep["max_prob_diff"] <= 1e-3)
    ok = ok and rep["passed"]
    report[ctl_p] = rep
if os.path.exists(LONG):
    r = [json.loads(l) for l in open(LONG) if l.strip()]
    report[LONG] = [{"video": x["video"], "decoded_frames": x["decoded_frames"], "frames_ok": x["frames_ok"],
                     "error": x["error"], "peak_gb": x.get("peak_gb")} for x in r]
else:
    report[LONG] = "missing"
print(json.dumps(report, indent=1))
print("EVICT_CONTROL_PASSED" if ok else "EVICT_CONTROL_FAILED")
json.dump({"passed": ok, "report": report}, open("results/e40/evict_control.json", "w"), indent=1)
sys.exit(0 if ok else 1)
