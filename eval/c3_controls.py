"""Phase 1 C3 controls. Login node, no GPU. Reads archived files only.

1. Share of programs that call a depth function, by spatial flag, C3 vs C4,
   for Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite on RefCOCO and RefCOCO+.
2. DeepSeek C2 -> C3 accuracy difference, split by whether the C2 program
   reached the generation token limit (D19).

Usage: python eval/c3_controls.py <deepseek tokenizer id>
Writes results/phase1_stats/c3_controls.json
"""
import glob
import json
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

P = "results/phase1_programs/"
R = "results/phase1_records/"
LIMIT = 315  # D19 threshold (max_new_tokens 320)
EXPECT_AT_LIMIT = {"refcoco": 513, "refcocop": 564}  # D19 measured counts
EXPECT_ACC = {"refcoco": (30.65, 42.32), "refcocop": (25.31, 36.13)}


def one(pattern):
    hits = glob.glob(pattern)
    assert len(hits) == 1, (pattern, hits)
    return hits[0]


def load(path):
    with open(path) as fh:
        return [json.loads(line) for line in fh]


def correct(rec):
    return rec["iou"] is not None and rec["iou"] >= 0.5


out = {"depth_call_share": {}, "ds_c2_vs_c3_by_limit": {}}

# 1. Depth-call share
programs = {
    "q7_refcoco_c3": "*m1_refcoco_testA_7B_depth_greedy.jsonl",
    "q7_refcoco_c4": "*m1_refcoco_testA_7B_depth_cond_greedy.jsonl",
    "q7_refcocop_c3": "*m1_refcoco+_testA_7B_depth_greedy.jsonl",
    "q7_refcocop_c4": "*m1_refcoco+_testA_7B_depth_cond_greedy.jsonl",
    "ds_refcoco_c3": "*m1_refcoco_testA_DeepSeek-Coder-V2-Lite_depth_greedy.jsonl",
    "ds_refcoco_c4": "*m1_refcoco_testA_DeepSeek-Coder-V2-Lite_depth_cond_greedy.jsonl",
    "ds_refcocop_c3": "*m1_refcoco+_testA_DeepSeek-Coder-V2-Lite_depth_greedy.jsonl",
    "ds_refcocop_c4": "*m1_refcoco+_testA_DeepSeek-Coder-V2-Lite_depth_cond_greedy.jsonl",
}
for key, pattern in programs.items():
    rows = load(one(P + pattern))
    cell = {}
    for name, flag in (("spatial", True), ("non_spatial", False)):
        sub = [r for r in rows if r["is_spatial"] == flag]
        hit = sum(any("depth" in c.lower() for c in (r.get("calls") or [])) for r in sub)
        cell[name] = {"n": len(sub), "depth_call": hit,
                      "share_pct": round(100 * hit / len(sub), 2)}
    out["depth_call_share"][key] = cell
    print("depth", key, cell)

# 2. DeepSeek C2 -> C3 split by token limit
from transformers import AutoTokenizer  # noqa: E402

tok = AutoTokenizer.from_pretrained(sys.argv[1], trust_remote_code=True)
splits = (
    ("refcoco", "*m1_refcoco_testA_DeepSeek-Coder-V2-Lite_grounding_greedy.jsonl"),
    ("refcocop", "*m1_refcoco+_testA_DeepSeek-Coder-V2-Lite_grounding_greedy.jsonl"),
)
for ds, prog_pattern in splits:
    progs = load(one(P + prog_pattern))
    c2 = {r["index"]: r for r in load(one(R + "*__m2_ds_%s_c2_testA_full.jsonl" % ds))}
    c3 = {r["index"]: r for r in load(one(R + "*__m2_ds_%s_c3_testA_full.jsonl" % ds))}
    assert len(progs) == len(c2) == len(c3)
    for i, p in enumerate(progs):
        assert p["query"] == c2[i]["query"] == c3[i]["query"], i
    at_limit = [len(tok(p["program"], add_special_tokens=False)["input_ids"]) >= LIMIT
                for p in progs]
    n = len(progs)
    acc2 = round(100 * sum(correct(c2[i]) for i in range(n)) / n, 2)
    acc3 = round(100 * sum(correct(c3[i]) for i in range(n)) / n, 2)
    cell = {"n": n, "n_at_limit": sum(at_limit),
            "expected_at_limit": EXPECT_AT_LIMIT[ds],
            "acc_c2": acc2, "acc_c3": acc3, "expected_acc": EXPECT_ACC[ds]}
    for name, flag in (("at_limit", True), ("below_limit", False)):
        idx = [i for i in range(n) if at_limit[i] == flag]
        a2 = 100 * sum(correct(c2[i]) for i in idx) / len(idx)
        a3 = 100 * sum(correct(c3[i]) for i in idx) / len(idx)
        cell[name] = {"n": len(idx), "acc_c2": round(a2, 2), "acc_c3": round(a3, 2),
                      "diff": round(a3 - a2, 2),
                      "contribution_to_total_diff": round((a3 - a2) * len(idx) / n, 2)}
    gates = (cell["n_at_limit"] == EXPECT_AT_LIMIT[ds]
             and abs(acc2 - EXPECT_ACC[ds][0]) < 0.01
             and abs(acc3 - EXPECT_ACC[ds][1]) < 0.01)
    cell["gates_passed"] = gates
    out["ds_c2_vs_c3_by_limit"][ds] = cell
    print("limit", ds, cell)

with open("results/phase1_stats/c3_controls.json", "w") as fh:
    json.dump(out, fh, indent=2)
print("written results/phase1_stats/c3_controls.json")
