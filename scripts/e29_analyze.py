#!/usr/bin/env python
"""E29: the E28 router with a second program generator (offline, no GPU, no new run).

The E28 routes (amended, frozen) and template executions are reused unchanged. Route-P rows are
answered by the frozen C5-G DeepSeek-Coder-V2-Lite executions (E25 for template rows, E27 for
paraphrase rows, strip rule) instead of Qwen2.5-Coder-7B. Every input was archived before this
registration; their marginal F1 values are known from E25, E27 and E28, so E29 adds paired
intervals for a combination that has not been computed, not a new measurement.

Control C-E29: (a) every reused file has the SHA-256 recorded when it was archived
(results/e25, e27 and e28 test_sha256.txt); (b) the routes are the E28 test routes, 952 rows routed T;
(c) recomputing the E28 Qwen router from the same files reproduces its archived F1 (63.45 on all
template rows, 74.61 on ordinal paraphrases, to 0.01).
Hypotheses (DeepSeek router):
  H1  router minus C5-G DeepSeek on ordinal paraphrases: lower bound above zero.
  H2  router minus C5-G DeepSeek on multi-target and single-target: not below -1 point each.
  H3  router minus S1 on all 1,681 template rows: lower bound above zero.
  H4  router minus S1 on multi-target: lower bound above zero.
Reported, no direction predicted: DeepSeek router minus Qwen router on all template rows and on
ordinal paraphrases. Paired bootstrap over samples, 10,000 draws, seed 4.
Output: results/e29/e29_results.json. Usage: python scripts/e29_analyze.py
"""
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import score_sample  # noqa: E402

DRAWS, SEED = 10000, 4
MAN = REPO / "eval/sample_ids/openref_e28_test.jsonl"
E28 = REPO / "results/e28"
TEX = E28 / "programs/e28_test_template_exec_tau0.40_grp.jsonl"
ROUTES = E28 / "e28_test_routes.jsonl"
GEN = {
    "Qwen": {"e17": REPO / "results/e25/programs/test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl",
             "e27": REPO / "results/e27/programs/e27_test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl"},
    "DeepSeek": {"e17": REPO / "results/e25/programs/test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_exec_tau0.40_grp.jsonl",
                 "e27": REPO / "results/e27/programs/e27_test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_exec_tau0.40_grp.jsonl"},
}
S1 = {"e17": REPO / "results/e17/s1_qwen3vl/test_preds.jsonl", "e27": REPO / "results/e27/s1/e27_test_preds.jsonl"}
SHA_LISTS = [REPO / f"results/{e}/test_sha256.txt" for e in ("e25", "e27", "e28")]
PARA = ["P1", "P2", "P3", "P4"]


def paired(a, b, ids):
    ids = sorted(ids)
    d = [a[i] - b[i] for i in ids]
    n = len(d)
    rng = random.Random(SEED)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(DRAWS))
    return {"n": n, "a": 100 * sum(a[i] for i in ids) / n, "b": 100 * sum(b[i] for i in ids) / n,
            "diff": 100 * sum(d) / n, "ci95": [100 * ms[int(0.025 * DRAWS)], 100 * ms[int(0.975 * DRAWS) - 1]]}


def mean(x, ids):
    ids = list(ids)
    return 100 * sum(x[i] for i in ids) / len(ids)


def boxes(path):
    return {x["id"]: x["boxes"] for x in map(json.loads, open(path))}


def main():
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(MAN)}
    rec = {}
    for f in SHA_LISTS:
        for line in open(f):
            h, p = line.split(maxsplit=1)
            rec[p.strip()] = h
    used = [TEX, ROUTES] + [p for g in GEN.values() for p in g.values()] + [S1["e27"]]
    bad = [str(p.relative_to(REPO)) for p in used
           if rec.get(str(p.relative_to(REPO))) != hashlib.sha256(p.read_bytes()).hexdigest()]
    out = {"control": {"a_reused_files": {"passed": not bad, "mismatch": bad}}}
    routes = {x["id"]: x for x in map(json.loads, open(ROUTES))}
    t_ids = {i for i, x in routes.items() if x["route"] == "T"}
    out["control"]["b_routes"] = {"passed": set(routes) == set(rows) and len(t_ids) == 952, "n_T": len(t_ids)}

    tex = boxes(TEX)
    s1 = {**boxes(S1["e17"]), **boxes(S1["e27"])}
    tmpl = {c: [i for i, r in rows.items() if r["source"] == "e17" and r["category"] == c] for c in ("ordinal", "multi", "single")}
    all_t = [i for i, r in rows.items() if r["source"] == "e17"]
    origs = sorted({r["orig_id"] for r in rows.values() if r["source"] == "e27"})
    f = {"S1 Qwen3-VL-8B": {i: score_sample(rows[i], s1[i])["f1"] for i in rows}}
    for g, files in GEN.items():
        prog = {**boxes(files["e17"]), **boxes(files["e27"])}
        f[f"C5-G {g}"] = {i: score_sample(rows[i], prog[i])["f1"] for i in rows}
        f[f"Router {g}"] = {i: score_sample(rows[i], tex[i] if i in t_ids else prog[i])["f1"] for i in rows}
    para = {s: {o: sum(f[s][f"{o}#{v}"] for v in PARA) / 4 for o in origs} for s in f}
    q_all, q_para = mean(f["Router Qwen"], all_t), mean(para["Router Qwen"], origs)
    out["control"]["c_e28_reproduced"] = {"passed": abs(q_all - 63.45) < 0.01 and abs(q_para - 74.61) < 0.01,
                                          "router_qwen_all": q_all, "router_qwen_paraphrase": q_para}
    out["control_passed"] = all(v["passed"] for v in out["control"].values())

    out["f1_template"] = {s: {**{c: mean(f[s], ids) for c, ids in tmpl.items()}, "all": mean(f[s], all_t)} for s in f}
    out["f1_paraphrase"] = {s: mean(para[s], origs) for s in para}
    R, C, V, RQ = f["Router DeepSeek"], f["C5-G DeepSeek"], f["S1 Qwen3-VL-8B"], f["Router Qwen"]
    cmp_ = {
        "Router DeepSeek minus C5-G DeepSeek, ordinal paraphrase": paired(para["Router DeepSeek"], para["C5-G DeepSeek"], origs),
        "Router DeepSeek minus C5-G DeepSeek, multi": paired(R, C, tmpl["multi"]),
        "Router DeepSeek minus C5-G DeepSeek, single": paired(R, C, tmpl["single"]),
        "Router DeepSeek minus S1, all template rows": paired(R, V, all_t),
        "Router DeepSeek minus S1, multi": paired(R, V, tmpl["multi"]),
        "Router DeepSeek minus Router Qwen, all template rows (no direction)": paired(R, RQ, all_t),
        "Router DeepSeek minus Router Qwen, ordinal paraphrase (no direction)": paired(para["Router DeepSeek"], para["Router Qwen"], origs),
    }
    out["comparisons"] = cmp_
    H = {}
    if out["control_passed"]:
        H["H1_router_ds_above_c5g_ds_paraphrase"] = cmp_["Router DeepSeek minus C5-G DeepSeek, ordinal paraphrase"]["ci95"][0] > 0
        H["H2_router_ds_not_below_c5g_ds_multi_single"] = (cmp_["Router DeepSeek minus C5-G DeepSeek, multi"]["diff"] >= -1
                                                          and cmp_["Router DeepSeek minus C5-G DeepSeek, single"]["diff"] >= -1)
        H["H3_router_ds_above_s1_all"] = cmp_["Router DeepSeek minus S1, all template rows"]["ci95"][0] > 0
        H["H4_router_ds_above_s1_multi"] = cmp_["Router DeepSeek minus S1, multi"]["ci95"][0] > 0
    out["hypotheses"] = H
    (REPO / "results/e29").mkdir(parents=True, exist_ok=True)
    json.dump(out, open(REPO / "results/e29/e29_results.json", "w"), indent=1)
    print("control", {k: v["passed"] for k, v in out["control"].items()})
    print("F1 template", json.dumps({s: {k: round(v, 2) for k, v in d.items()} for s, d in out["f1_template"].items()}))
    print("F1 paraphrase", {s: round(v, 2) for s, v in out["f1_paraphrase"].items()})
    for k, x in cmp_.items():
        print(f"{k}: {x['diff']:+.2f} ({x['ci95'][0]:+.2f}, {x['ci95'][1]:+.2f}) n {x['n']}")
    print("HYPOTHESES", H)
    return 0 if out["control_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
