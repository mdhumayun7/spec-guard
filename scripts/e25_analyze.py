#!/usr/bin/env python
"""E25 analysis (docs/experiments.md, E25 pre-registration, tag e25-registered).

Question: does one API primitive for line grouping, derived from the E19 error taxonomy, repair
two-clause ordinal composition on OpenRef test? Condition C5-G (prompts/api_depth_desc_c5g.prompt,
executor with --primitives grouping) against C5-O (E19, archived) on the same 1,681 test samples,
same generators, decoding, tau (0.40) and executor.

Control C-E25 runs first; if any part fails for a generator, no hypothesis of that generator is
evaluated.
  (a) The primitives reproduce the E17 rule baseline S3 on all OpenRef dev ordinal samples
      (scripts/test_e25_grouping.py; dev only).
  (b) The analysis reproduces the archived E19 Qwen C5-O numbers: ordinal F1 19.49, two-clause
      4.64 (n 151), and C5-O minus S1 on ordinal exactly as in results/e19/paired/7B_vs_S1_ordinal.json.
  (c) Generation, test: Qwen C5-G programs parse on at least 99 percent of samples and none carries
      the doctest marker ">>>"; DeepSeek C5-G programs after the E17 strip rule parse on at least
      99 percent (the E19 regime, amendment 1).
  (d) Execution: one record per manifest sample, tau 0.40, primitives "grouping", stack modern.
Primary hypotheses (Qwen2.5-Coder-7B; paired bootstrap over samples, 10,000 draws, seed 4):
  H1: two-clause ordinal F1, C5-G minus C5-O, above zero (lower bound above zero).
  H2: two-clause ordinal F1 of C5-G above 20 (the E19 H1 threshold, which C5-O failed).
  H3: ordinal F1 (n 195), C5-G minus S1 (Qwen3-VL-8B direct), above zero (lower bound above zero).
  H4: multi and single F1, C5-G minus C5-O, not below -2 points (point estimate; E19 H4 rule).
Expected, reported: H5: ordinal F1 of C5-G below S3 (upper bound below zero).
Secondary: H6: H1 for DeepSeek-Coder-V2-Lite with the strip rule (post hoc regime of E19).
Descriptive: one-clause ordinal F1; share of two-clause programs that call group_lines and whose
first group_lines side matches the template's first clause; execution errors; the share of the
C5-O to S3 ordinal gap that C5-G closes.
Output: results/e25/e25_results.json and per-sample score files in results/e25/test/.
Usage: python scripts/e25_analyze.py
"""
import ast
import json
import random
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import score_sample  # noqa: E402
from ordinal_template import parse  # noqa: E402

DRAWS, SEED = 10000, 4
MAN = REPO / "eval/sample_ids/openref_e17_test.jsonl"
PRG = REPO / "results/e25/programs"
OUT = REPO / "results/e25"
GEN = {
    "7B": {"programs": PRG / "test_7B_depth_desc_c5g_greedy_programs.jsonl",
           "exec": PRG / "test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl",
           "c5o": REPO / "results/e19/test/test_7B_depth_desc_c5o_greedy_score_per_sample.jsonl",
           "strip": False},
    "DS": {"programs": PRG / "test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_programs.jsonl",
           "stripped": PRG / "test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_programs.jsonl",
           "exec": PRG / "test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_exec_tau0.40_grp.jsonl",
           "c5o": REPO / "results/e19/test/test_DeepSeek-Coder-V2-Lite_depth_desc_c5o_greedy_dedoctest_score_per_sample.jsonl",
           "strip": True},
}
S1 = REPO / "results/e17/s1_qwen3vl/test_score_per_sample.jsonl"
S3 = REPO / "results/e17/s3_rule/test_score_per_sample.jsonl"


def per_sample(path):
    return {r["id"]: r["f1"] for r in map(json.loads, open(path))}


def paired(A, B, ids):
    """Identical to scripts/e17_paired.py (control C-E25 (b) checks this)."""
    ids = sorted(ids)
    d = [A[i] - B[i] for i in ids]
    n = len(d)
    rng = random.Random(SEED)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(DRAWS))
    lo, hi = ms[int(0.025 * DRAWS)], ms[int(0.975 * DRAWS) - 1]
    return {"n": n, "a": 100 * sum(A[i] for i in ids) / n, "b": 100 * sum(B[i] for i in ids) / n,
            "diff": 100 * sum(d) / n, "ci95": [100 * lo, 100 * hi]}


def mean(A, ids):
    ids = list(ids)
    return 100 * sum(A[i] for i in ids) / len(ids)


def parses(code):
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


GL = re.compile(r"group_lines\(\s*[^,()]+(?:\([^()]*\))?\s*,\s*[\"'](\w+)[\"']")


def main():
    man = [json.loads(l) for l in open(MAN)]
    rows = {m["id"]: m for m in man}
    ordinal = [m["id"] for m in man if m["category"] == "ordinal"]
    tmpl = {i: parse(rows[i]["expression"]) for i in ordinal}
    two = [i for i in ordinal if tmpl[i] and len(tmpl[i]["clauses"]) == 2]
    one = [i for i in ordinal if tmpl[i] and len(tmpl[i]["clauses"]) == 1]
    cats = {c: [m["id"] for m in man if m["category"] == c] for c in ("ordinal", "multi", "single")}
    out = {"control": {}, "n": {"ordinal": len(ordinal), "two_clause": len(two), "one_clause": len(one),
                                "multi": len(cats["multi"]), "single": len(cats["single"])}}

    # (a) primitives equal S3 on dev
    r = subprocess.run([sys.executable, str(REPO / "scripts/test_e25_grouping.py")], capture_output=True, text=True)
    out["control"]["a_equivalence_dev"] = {"passed": r.returncode == 0 and "C-E25(a) passed" in r.stdout,
                                           "stdout": r.stdout.strip().splitlines()[-3:]}
    # (b) reproduce E19
    c5o7, s1, s3 = per_sample(GEN["7B"]["c5o"]), per_sample(S1), per_sample(S3)
    ref = json.load(open(REPO / "results/e19/paired/7B_vs_S1_ordinal.json"))
    p = paired(c5o7, s1, ordinal)
    b_ok = (round(mean(c5o7, ordinal), 2) == 19.49 and round(mean(c5o7, two), 2) == 4.64 and len(two) == 151
            and abs(p["diff"] - ref["diff"]) < 1e-9 and all(abs(x - y) < 1e-9 for x, y in zip(p["ci95"], ref["ci95"])))
    out["control"]["b_e19_reproduced"] = {"passed": b_ok, "c5o_ordinal": mean(c5o7, ordinal),
                                          "c5o_two_clause": mean(c5o7, two), "c5o_minus_s1": [p["diff"]] + p["ci95"]}
    all_ok = out["control"]["a_equivalence_dev"]["passed"] and b_ok
    (OUT / "test").mkdir(parents=True, exist_ok=True)

    res = {}
    for g, cfg in GEN.items():
        progs = [json.loads(l) for l in open(cfg["programs"])]
        src = [json.loads(l) for l in open(cfg["stripped"])] if cfg["strip"] else progs
        n_parse = sum(parses(x["program"]) for x in src)
        n_mark = sum(">>>" in x["program"] for x in progs)
        c_ok = (len(src) == len(man) and n_parse >= 0.99 * len(man)
                and (cfg["strip"] or n_mark == 0))
        ex = [json.loads(l) for l in open(cfg["exec"])]
        meta = json.load(open(str(cfg["exec"]).replace(".jsonl", "_meta.json")))
        d_ok = (sorted(x["id"] for x in ex) == sorted(rows) and meta["tau"] == 0.4
                and meta.get("primitives") == "grouping" and meta["stack"] == "modern" and meta["set"] == "test")
        out["control"][f"c_generation_{g}"] = {"passed": c_ok, "n": len(src), "parse": n_parse, "marker": n_mark}
        out["control"][f"d_execution_{g}"] = {"passed": d_ok, "n": len(ex), "tau": meta["tau"],
                                              "primitives": meta.get("primitives"), "kinds": meta.get("return_kinds_this_run")}
        boxes = {x["id"]: x["boxes"] for x in ex}
        per = [score_sample(rows[i], boxes[i]) for i in sorted(rows)]
        with open(OUT / f"test/{cfg['exec'].stem}_score_per_sample.jsonl", "w") as f:
            for q in per:
                f.write(json.dumps(q) + "\n")
        c5g = {q["id"]: q["f1"] for q in per}
        c5o = per_sample(cfg["c5o"])
        text = {x["id"]: x["program"] for x in src}
        used = [i for i in two if "group_lines(" in text[i]]
        side_ok = 0
        for i in used:
            m = GL.search(text[i])
            side_ok += bool(m) and m.group(1).lower() == tmpl[i]["clauses"][0][0]
        errors = sum(1 for x in ex if x["kind"] == "error")
        r = {"evaluable": c_ok and d_ok and all_ok,
             "f1": {"ordinal": mean(c5g, ordinal), "two_clause": mean(c5g, two), "one_clause": mean(c5g, one),
                    "multi": mean(c5g, cats["multi"]), "single": mean(c5g, cats["single"])},
             "c5o_f1": {"ordinal": mean(c5o, ordinal), "two_clause": mean(c5o, two), "one_clause": mean(c5o, one),
                        "multi": mean(c5o, cats["multi"]), "single": mean(c5o, cats["single"])},
             "two_clause_minus_c5o": paired(c5g, c5o, two),
             "ordinal_minus_c5o": paired(c5g, c5o, ordinal),
             "ordinal_minus_s1": paired(c5g, s1, ordinal),
             "ordinal_minus_s3": paired(c5g, {i: s3.get(i, 0.0) for i in ordinal}, ordinal),
             "multi_minus_c5o": paired(c5g, c5o, cats["multi"]),
             "single_minus_c5o": paired(c5g, c5o, cats["single"]),
             "two_clause_using_group_lines": [len(used), len(two)],
             "group_lines_first_side_matches_template": [side_ok, len(used)],
             "execution_errors": errors}
        gap = mean(s3, ordinal) - r["c5o_f1"]["ordinal"]
        r["share_of_c5o_to_s3_gap_closed"] = (r["f1"]["ordinal"] - r["c5o_f1"]["ordinal"]) / gap if gap else None
        res[g] = r
        print(g, json.dumps({k: r[k] for k in ("evaluable", "f1", "c5o_f1")}), flush=True)
    out.update(res)
    out["control_passed"] = all_ok and res["7B"]["evaluable"]

    H = {}
    q, d = res["7B"], res["DS"]
    if q["evaluable"]:
        H["H1_two_clause_above_c5o"] = q["two_clause_minus_c5o"]["ci95"][0] > 0
        H["H2_two_clause_above_20"] = q["f1"]["two_clause"] > 20
        H["H3_ordinal_above_s1"] = q["ordinal_minus_s1"]["ci95"][0] > 0
        H["H4_multi_single_not_below_minus_2"] = (q["multi_minus_c5o"]["diff"] >= -2 and q["single_minus_c5o"]["diff"] >= -2)
        H["H5_ordinal_below_s3"] = q["ordinal_minus_s3"]["ci95"][1] < 0
    if d["evaluable"]:
        H["H6_ds_two_clause_above_c5o"] = d["two_clause_minus_c5o"]["ci95"][0] > 0
    out["hypotheses"] = H
    json.dump(out, open(OUT / "e25_results.json", "w"), indent=1)
    print("control", {k: v["passed"] for k, v in out["control"].items()})
    print("HYPOTHESES", H)
    return 0 if out["control_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
