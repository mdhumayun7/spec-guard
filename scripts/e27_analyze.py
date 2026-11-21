#!/usr/bin/env python
"""E27 analysis: robustness of programs and rules to the phrasing of ordinal expressions.

Samples: the 192 OpenRef test ordinal expressions the E17 parser reads, each as its template (P0)
and four paraphrases (P1 to P4, scripts/e27_paraphrase.py). Unit of analysis: the original sample;
"paraphrase F1" is the mean F1 over P1 to P4 of that sample. Paired bootstrap over the 192 samples,
10,000 draws, seed 4 (as E17 to E25).
Systems: C5-G Qwen2.5-Coder-7B (primary) and DeepSeek-Coder-V2-Lite (stripped), both with the E25
primitives and unchanged prompt; S1 Qwen3-VL-8B direct; S3 the E17 rule; S3-N the LLM normaliser
followed by S3 (no direction predicted).

Control C-E27, before any hypothesis; a failed part stops the hypotheses that depend on it.
  (a) The paraphrase manifest is regenerated and equals the registered file; every paraphrase
      inverse-parses to its template (inside scripts/e27_paraphrase.py).
  (b) P0 reproduces earlier runs: S3 equals the archived E17 S3 on every sample; C5-G Qwen and S1
      are within 3 F1 points of their archived E25 and E17 means on the same 192 samples (bf16
      generation is not bit-reproducible, D28).
  (c) Generation: Qwen parses on at least 99 percent of rows with no marker; DeepSeek on at least
      99 percent after the strip rule; the normaliser answered every row.
  (d) Execution: one record per manifest row, tau 0.40, primitives grouping, manifest e27 test.
Hypotheses (Qwen):
  H1  C5-G paraphrase F1 minus S3 paraphrase F1: lower bound above zero.
  H2  C5-G keeps its accuracy: paraphrase F1 minus P0 F1 not below -10 points (point estimate).
  H3  C5-G paraphrase F1 minus S1 paraphrase F1: lower bound above zero.
  H4  (premise) S3 paraphrase F1 minus S3 P0 F1: upper bound below zero.
  H5  (secondary) H1 for DeepSeek.
Reported with no direction predicted: C5-G minus S3-N on paraphrases, and S3-N paraphrase minus P0.
Descriptive: F1 per variant and system; one-clause and two-clause separately; S3-N parse and noun
status; share of C5-G two-clause programs calling group_lines, per variant.
Output: results/e27/e27_results.json. Usage: python scripts/e27_analyze.py
"""
import ast
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import score_sample  # noqa: E402

DRAWS, SEED = 10000, 4
MAN = REPO / "eval/sample_ids/openref_e27_test.jsonl"
E = REPO / "results/e27"
VARS = ["P0", "P1", "P2", "P3", "P4"]
PARA = VARS[1:]
FILES = {
    "C5-G Qwen": E / "programs/e27_test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl",
    "C5-G DeepSeek": E / "programs/e27_test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_exec_tau0.40_grp.jsonl",
    "S1 Qwen3-VL-8B": E / "s1/e27_test_preds.jsonl",
    "S3 rule": E / "s3/e27_test_preds.jsonl",
    "S3-N normaliser + rule": E / "s3n/e27_test_preds.jsonl",
}
PROGS = {"C5-G Qwen": (E / "programs/e27_test_7B_depth_desc_c5g_greedy_programs.jsonl", None),
         "C5-G DeepSeek": (E / "programs/e27_test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_programs.jsonl",
                           E / "programs/e27_test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_programs.jsonl")}
ARCHIVED = {"C5-G Qwen": REPO / "results/e25/test/test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp_score_per_sample.jsonl",
            "S1 Qwen3-VL-8B": REPO / "results/e17/s1_qwen3vl/test_score_per_sample.jsonl",
            "S3 rule": REPO / "results/e17/s3_rule/test_score_per_sample.jsonl"}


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


def parses(code):
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def main():
    man = [json.loads(l) for l in open(MAN)]
    rows = {r["id"]: r for r in man}
    origs = sorted({r["orig_id"] for r in man})
    two = [o for o in origs if len(rows[f"{o}#P0"]["template"]["clauses"]) == 2]
    one = [o for o in origs if len(rows[f"{o}#P0"]["template"]["clauses"]) == 1]
    out = {"n": {"samples": len(origs), "rows": len(man), "two_clause": len(two), "one_clause": len(one)},
           "control": {}}

    # (a) regenerate the manifest and compare
    before = hashlib.sha256(MAN.read_bytes()).hexdigest()
    r = subprocess.run([sys.executable, str(REPO / "scripts/e27_paraphrase.py")], capture_output=True, text=True)
    after = hashlib.sha256(MAN.read_bytes()).hexdigest()
    out["control"]["a_paraphrases"] = {"passed": r.returncode == 0 and "C-E27(a) passed" in r.stdout and before == after,
                                       "sha256": after}

    # per-row F1 for every system
    f1 = {}
    for s, path in FILES.items():
        preds = {x["id"]: x["boxes"] for x in map(json.loads, open(path))}
        assert set(preds) == set(rows), f"{s}: predictions do not cover the manifest"
        f1[s] = {i: score_sample(rows[i], preds[i])["f1"] for i in rows}
    per = {s: {v: {o: f1[s][f"{o}#{v}"] for o in origs} for v in VARS} for s in f1}
    para = {s: {o: sum(f1[s][f"{o}#{v}"] for v in PARA) / len(PARA) for o in origs} for s in f1}
    p0 = {s: per[s]["P0"] for s in f1}

    # (b) P0 reproduces earlier runs
    b = {}
    for s, path in ARCHIVED.items():
        arch = {x["id"]: x["f1"] for x in map(json.loads, open(path))}
        a_mean, n_mean = mean(arch, origs), mean(p0[s], origs)
        exact = all(abs(arch[o] - p0[s][o]) < 1e-9 for o in origs)
        ok = exact if s == "S3 rule" else abs(a_mean - n_mean) <= 3.0
        b[s] = {"passed": ok, "archived": a_mean, "p0": n_mean, "identical_per_sample": exact}
    out["control"]["b_p0_reproduces"] = b

    # (c) generation and normaliser; (d) execution
    for s, (raw_p, strip_p) in PROGS.items():
        raw = [json.loads(l) for l in open(raw_p)]
        src = [json.loads(l) for l in open(strip_p)] if strip_p else raw
        n_parse = sum(parses(x["program"]) for x in src)
        n_mark = sum(">>>" in x["program"] for x in raw)
        meta = json.load(open(str(FILES[s]).replace(".jsonl", "_meta.json")))
        out["control"][f"c_generation {s}"] = {"passed": len(src) == len(man) and n_parse >= 0.99 * len(man)
                                               and (strip_p is not None or n_mark == 0),
                                               "n": len(src), "parse": n_parse, "marker": n_mark}
        out["control"][f"d_execution {s}"] = {"passed": meta["tau"] == 0.4 and meta.get("primitives") == "grouping"
                                              and meta.get("manifest") == MAN.name and meta["stack"] == "modern",
                                              "kinds": meta.get("return_kinds_this_run")}
        txt = {x["id"]: x["program"] for x in src}
        out[f"group_lines_two_clause {s}"] = {v: sum("group_lines(" in txt[f"{o}#{v}"] for o in two) for v in VARS}
    norm = [json.loads(l) for l in open(E / "s3n/e27_test_normalised.jsonl")]
    out["control"]["c_normaliser"] = {"passed": {x["id"] for x in norm} == set(rows), "n": len(norm)}
    s3n_meta = json.load(open(E / "s3n/e27_test_preds_meta.json"))
    out["s3n_status"] = s3n_meta["status"]

    ok = lambda k: out["control"][k]["passed"]
    base_ok = ok("a_paraphrases") and b["S3 rule"]["passed"]
    q_ok = base_ok and b["C5-G Qwen"]["passed"] and ok("c_generation C5-G Qwen") and ok("d_execution C5-G Qwen")
    ds_ok = base_ok and ok("c_generation C5-G DeepSeek") and ok("d_execution C5-G DeepSeek")
    s1_ok = b["S1 Qwen3-VL-8B"]["passed"]
    out["control_passed"] = q_ok and s1_ok and ok("c_normaliser")

    out["f1_by_variant"] = {s: {v: mean(per[s][v], origs) for v in VARS} for s in f1}
    out["f1_paraphrase_mean"] = {s: mean(para[s], origs) for s in f1}
    out["f1_two_clause"] = {s: {"P0": mean(p0[s], two), "paraphrase": mean(para[s], two)} for s in f1}
    out["f1_one_clause"] = {s: {"P0": mean(p0[s], one), "paraphrase": mean(para[s], one)} for s in f1}
    q, d, s1, s3, s3n = (para[k] for k in FILES)
    cmp_ = {
        "C5-G Qwen minus S3, paraphrase": paired(q, s3, origs),
        "C5-G Qwen paraphrase minus P0": paired(q, p0["C5-G Qwen"], origs),
        "C5-G Qwen minus S1, paraphrase": paired(q, s1, origs),
        "S3 paraphrase minus P0": paired(s3, p0["S3 rule"], origs),
        "C5-G DeepSeek minus S3, paraphrase": paired(d, s3, origs),
        "C5-G Qwen minus S3-N, paraphrase (no direction predicted)": paired(q, s3n, origs),
        "S3-N paraphrase minus P0 (no direction predicted)": paired(s3n, p0["S3-N normaliser + rule"], origs),
        "S1 paraphrase minus P0": paired(s1, p0["S1 Qwen3-VL-8B"], origs),
        "C5-G Qwen minus S3-N, two-clause paraphrase": paired(q, s3n, two),
    }
    out["comparisons"] = cmp_
    H = {}
    if q_ok and s1_ok:
        H["H1_c5g_above_s3_paraphrase"] = cmp_["C5-G Qwen minus S3, paraphrase"]["ci95"][0] > 0
        H["H2_c5g_keeps_within_10"] = cmp_["C5-G Qwen paraphrase minus P0"]["diff"] >= -10
        H["H3_c5g_above_s1_paraphrase"] = cmp_["C5-G Qwen minus S1, paraphrase"]["ci95"][0] > 0
    if base_ok:
        H["H4_s3_falls_on_paraphrase"] = cmp_["S3 paraphrase minus P0"]["ci95"][1] < 0
    if ds_ok:
        H["H5_ds_above_s3_paraphrase"] = cmp_["C5-G DeepSeek minus S3, paraphrase"]["ci95"][0] > 0
    out["hypotheses"] = H
    json.dump(out, open(E / "e27_results.json", "w"), indent=1)
    print("control", {k: v["passed"] if "passed" in v else {kk: vv["passed"] for kk, vv in v.items()}
                      for k, v in out["control"].items()})
    for s in f1:
        print(f"{s:24s} " + "  ".join(f"{v} {out['f1_by_variant'][s][v]:.2f}" for v in VARS)
              + f"  para {out['f1_paraphrase_mean'][s]:.2f}")
    for k, x in cmp_.items():
        print(f"{k}: {x['diff']:+.2f} ({x['ci95'][0]:+.2f}, {x['ci95'][1]:+.2f}) n {x['n']}")
    print("HYPOTHESES", H)
    return 0 if out["control_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
