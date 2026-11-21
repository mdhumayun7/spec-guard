#!/usr/bin/env python
"""E28 analysis: a decidable router between the specified-format path and the program.

Rows: eval/sample_ids/openref_e28_test.jsonl = 1,681 OpenRef test samples in template phrasing
(E17 manifest) and 768 E27 paraphrase rows (192 ordinal samples x P1 to P4).
Router: route T (normaliser line read by the E17 parser, either clause order) -> template program,
live SAM 3 (results/e28/programs/e28_test_template_exec_tau0.40_grp.jsonl); route P -> the frozen
C5-G Qwen2.5-Coder-7B execution (E25 for template rows, E27 for paraphrases).
Comparators on the same rows: C5-G Qwen alone, S1 Qwen3-VL-8B (E17, E27), S3 (E17, template
ordinals), S3-N (E27, offline, ordinals). Per-sample F1 at IoU 0.5; paired bootstrap over samples
(paraphrase F1 = mean over P1 to P4 of each sample), 10,000 draws, seed 4.

Control C-E28, before any hypothesis:
  (a) The manifest regenerates identically, and the template program equals S3 on all 776 dev
      ordinal templates with archived detections (scripts/test_e28_template.py).
  (b) Every reused file (C5-G and S1 of E25, E17 and E27) has the SHA-256 recorded when it was
      archived.
  (c) The normaliser answered every row and every row has a route.
  (d) Template execution: one record per route-T row, tau 0.40, primitives grouping, E28 manifest.
  (e) The live template path reproduces S3: on template-phrased ordinal rows routed T whose parsed
      template equals the E17 template, F1 equals archived S3 on at least 95 percent of rows.
Hypotheses:
  H1  Router minus C5-G, ordinal paraphrase F1: lower bound above zero.
  H2  Router minus C5-G on multi-target and on single-target (template): not below -1 point each
      (point estimate).
  H3  Router minus S1 on ordinals, template (n 195) and paraphrase (n 192): both lower bounds above zero.
  H4  Router minus S1 on multi-target: lower bound above zero.
  H5  Router minus S1 on all 1,681 template rows: lower bound above zero.
Amendment 1 (before the freeze): the router is the amended one (query-preservation check,
scripts/e28_route.preserved); the router as registered is scored on the same rows and reported
with the same comparisons. Also descriptive: mean latency per row (normaliser share, template or
program, S1) and an oracle bound that picks the better of template and program per row (an upper
bound, never an accuracy).
Reported, no direction predicted: router minus S3-N on ordinal paraphrases; router minus S1 on
single-target; router minus C5-G on template ordinals. Descriptive: route-T share per category and
variant; F1 of misrouted multi-target and single-target rows.
Output: results/e28/e28_results.json. Usage: python scripts/e28_analyze.py
"""
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import score_sample  # noqa: E402
from ordinal_template import parse  # noqa: E402

DRAWS, SEED = 10000, 4
MAN = REPO / "eval/sample_ids/openref_e28_test.jsonl"
E = REPO / "results/e28"
C5G = {"e17": REPO / "results/e25/programs/test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl",
       "e27": REPO / "results/e27/programs/e27_test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl"}
S1 = {"e17": REPO / "results/e17/s1_qwen3vl/test_preds.jsonl", "e27": REPO / "results/e27/s1/e27_test_preds.jsonl"}
S3 = REPO / "results/e17/s3_rule/test_score_per_sample.jsonl"
S3N = REPO / "results/e27/s3n/e27_test_preds.jsonl"
SHA_LISTS = [REPO / "results/e25/test_sha256.txt", REPO / "results/e27/test_sha256.txt"]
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


def recorded_sha():
    out = {}
    for f in SHA_LISTS:
        for line in open(f):
            h, p = line.split(maxsplit=1)
            out[p.strip()] = h
    return out


def main():
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(MAN)}
    out = {"control": {}}
    before = hashlib.sha256(MAN.read_bytes()).hexdigest()
    r1 = subprocess.run([sys.executable, str(REPO / "scripts/e28_manifest.py")], capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, str(REPO / "scripts/test_e28_template.py")], capture_output=True, text=True)
    out["control"]["a_manifest_and_template"] = {
        "passed": r1.returncode == 0 and before == hashlib.sha256(MAN.read_bytes()).hexdigest()
        and r2.returncode == 0 and "C-E28(a) passed" in r2.stdout, "manifest_sha256": before}

    rec = recorded_sha()
    reused = [C5G["e17"], C5G["e27"], S1["e27"], S3N]
    bad = [str(p.relative_to(REPO)) for p in reused
           if rec.get(str(p.relative_to(REPO))) != hashlib.sha256(p.read_bytes()).hexdigest()]
    out["control"]["b_reused_files"] = {"passed": not bad, "mismatch": bad,
                                        "note": "E17 S1 and S3 files predate the sha lists; checked by E25 and E27 controls"}

    routes = {x["id"]: x for x in map(json.loads, open(E / "e28_test_routes.jsonl"))}
    norm = {x["id"] for x in map(json.loads, open(E / "norm/e28_test_normalised.jsonl"))}
    out["control"]["c_routes"] = {"passed": set(routes) == set(rows) and norm == set(rows)}
    tpath = E / "programs/e28_test_template_exec_tau0.40_grp.jsonl"
    tex = boxes(tpath)
    meta = json.load(open(str(tpath).replace(".jsonl", "_meta.json")))
    t_ids = {i for i, x in routes.items() if x["route"] == "T"}
    t_reg = {i for i, x in routes.items() if x["route_registered"] == "T"}
    out["control"]["d_template_exec"] = {"passed": set(tex) == t_reg and t_ids <= t_reg and meta["tau"] == 0.4
                                         and meta.get("primitives") == "grouping" and meta.get("manifest") == MAN.name,
                                         "n_T": len(t_ids), "n_T_registered": len(t_reg), "kinds": meta.get("return_kinds_this_run")}

    c5g = {**boxes(C5G["e17"]), **boxes(C5G["e27"])}
    s1 = {**boxes(S1["e17"]), **boxes(S1["e27"])}
    f = {}
    f["Router"] = {i: score_sample(rows[i], tex[i] if i in t_ids else c5g[i])["f1"] for i in rows}
    f["C5-G Qwen"] = {i: score_sample(rows[i], c5g[i])["f1"] for i in rows}
    f["Router as registered"] = {i: score_sample(rows[i], tex[i] if i in t_reg else c5g[i])["f1"] for i in rows}
    f["S1 Qwen3-VL-8B"] = {i: score_sample(rows[i], s1[i])["f1"] for i in rows}
    s3 = {x["id"]: x["f1"] for x in map(json.loads, open(S3))}
    s3n_b = boxes(S3N)

    tmpl = {c: [i for i, r in rows.items() if r["source"] == "e17" and r["category"] == c] for c in ("ordinal", "multi", "single")}
    all_t = [i for i, r in rows.items() if r["source"] == "e17"]
    origs = sorted({r["orig_id"] for r in rows.values() if r["source"] == "e27"})
    para = {s: {o: sum(f[s][f"{o}#{v}"] for v in PARA) / 4 for o in origs} for s in f}
    para["S3-N"] = {o: sum(score_sample(rows[f"{o}#{v}"], s3n_b[f"{o}#{v}"])["f1"] for v in PARA) / 4 for o in origs}

    same = [i for i in tmpl["ordinal"] if i in t_ids and parse(rows[i]["expression"]) is not None
            and routes[i]["template"] == {"noun": parse(rows[i]["expression"])["noun"],
                                          "clauses": [list(c) for c in parse(rows[i]["expression"])["clauses"]]}]
    eq = sum(abs(f["Router"][i] - s3[i]) < 1e-9 for i in same)
    out["control"]["e_live_template_equals_s3"] = {"passed": len(same) > 0 and eq >= 0.95 * len(same),
                                                   "rows": len(same), "identical": eq}
    ok = lambda k: out["control"][k]["passed"]
    out["control_passed"] = all(ok(k) for k in out["control"])

    out["f1_template"] = {s: {**{c: mean(f[s], ids) for c, ids in tmpl.items()}, "all": mean(f[s], all_t)} for s in f}
    out["f1_template"]["S3 rule"] = {"ordinal": mean({i: s3.get(i, 0.0) for i in tmpl["ordinal"]}, tmpl["ordinal"])}
    out["f1_paraphrase"] = {s: mean(para[s], origs) for s in para}
    out["route_T_share"] = {}
    for c in ("ordinal", "multi", "single"):
        ids = tmpl[c]
        out["route_T_share"][f"{c} template"] = [sum(i in t_ids for i in ids), len(ids)]
        out["route_T_share"][f"{c} template, as registered"] = [sum(i in t_reg for i in ids), len(ids)]
    for v in PARA:
        ids = [f"{o}#{v}" for o in origs]
        out["route_T_share"][f"ordinal {v}"] = [sum(i in t_ids for i in ids), len(ids)]
    mis = [i for c in ("multi", "single") for i in tmpl[c] if i in t_ids]
    out["misrouted_non_ordinal"] = {"n": len(mis), "router_f1": mean(f["Router"], mis) if mis else None,
                                    "c5g_f1": mean(f["C5-G Qwen"], mis) if mis else None}
    R, C, V = f["Router"], f["C5-G Qwen"], f["S1 Qwen3-VL-8B"]
    cmp_ = {
        "Router minus C5-G, ordinal paraphrase": paired(para["Router"], para["C5-G Qwen"], origs),
        "Router minus C5-G, multi": paired(R, C, tmpl["multi"]),
        "Router minus C5-G, single": paired(R, C, tmpl["single"]),
        "Router minus S1, ordinal template": paired(R, V, tmpl["ordinal"]),
        "Router minus S1, ordinal paraphrase": paired(para["Router"], para["S1 Qwen3-VL-8B"], origs),
        "Router minus S1, multi": paired(R, V, tmpl["multi"]),
        "Router minus S1, all template rows": paired(R, V, all_t),
        "Router minus S3-N, ordinal paraphrase (no direction predicted)": paired(para["Router"], para["S3-N"], origs),
        "Router minus S1, single (no direction predicted)": paired(R, V, tmpl["single"]),
        "Router minus C5-G, ordinal template (no direction predicted)": paired(R, C, tmpl["ordinal"]),
        "As registered minus C5-G, ordinal paraphrase": paired(para["Router as registered"], para["C5-G Qwen"], origs),
        "As registered minus C5-G, multi": paired(f["Router as registered"], C, tmpl["multi"]),
        "As registered minus C5-G, single": paired(f["Router as registered"], C, tmpl["single"]),
        "As registered minus S1, all template rows": paired(f["Router as registered"], V, all_t),
    }
    tf = {i: score_sample(rows[i], tex[i])["f1"] for i in t_reg}
    orc = {i: max(tf.get(i, 0.0), C[i]) for i in rows}
    out["oracle_upper_bound_not_accuracy"] = {"all_template_rows": mean(orc, all_t),
                                              "ordinal_paraphrase": mean({o: sum(orc[f"{o}#{v}"] for v in PARA) / 4 for o in origs}, origs)}
    lat = {}
    for name, path, key in (("template exec", tpath, "exec_latency_s"), ("C5-G exec, template rows", C5G["e17"], "exec_latency_s"),
                            ("S1, template rows", S1["e17"], "latency_s")):
        v = [x[key] for x in map(json.loads, open(path)) if x.get(key) is not None]
        lat[name] = round(sum(v) / len(v), 3) if v else None
    gen = [x["gen_latency_s"] for x in map(json.loads, open(REPO / "results/e25/programs/test_7B_depth_desc_c5g_greedy_programs.jsonl"))]
    lat["C5-G generation, template rows"] = round(sum(gen) / len(gen), 3)
    nm = json.load(open(E / "norm/e28_test_normalised_meta.json"))
    lat["normaliser per row (elapsed / rows, batch 8)"] = round(nm["elapsed_s_this_run"] / len(rows), 3)
    out["latency_s_descriptive"] = lat
    out["comparisons"] = cmp_
    H = {}
    if out["control_passed"]:
        H["H1_router_above_c5g_paraphrase"] = cmp_["Router minus C5-G, ordinal paraphrase"]["ci95"][0] > 0
        H["H2_router_not_below_c5g_multi_single"] = (cmp_["Router minus C5-G, multi"]["diff"] >= -1
                                                     and cmp_["Router minus C5-G, single"]["diff"] >= -1)
        H["H3_router_above_s1_ordinal"] = (cmp_["Router minus S1, ordinal template"]["ci95"][0] > 0
                                           and cmp_["Router minus S1, ordinal paraphrase"]["ci95"][0] > 0)
        H["H4_router_above_s1_multi"] = cmp_["Router minus S1, multi"]["ci95"][0] > 0
        H["H5_router_above_s1_all"] = cmp_["Router minus S1, all template rows"]["ci95"][0] > 0
    out["hypotheses"] = H
    json.dump(out, open(E / "e28_results.json", "w"), indent=1)
    print("control", {k: v["passed"] for k, v in out["control"].items()})
    print("F1 template", json.dumps({s: {k: round(v, 2) for k, v in d.items()} for s, d in out["f1_template"].items()}))
    print("F1 paraphrase", {s: round(v, 2) for s, v in out["f1_paraphrase"].items()})
    print("route T share", out["route_T_share"], "misrouted", out["misrouted_non_ordinal"])
    for k, x in cmp_.items():
        print(f"{k}: {x['diff']:+.2f} ({x['ci95'][0]:+.2f}, {x['ci95'][1]:+.2f}) n {x['n']}")
    print("HYPOTHESES", H)
    return 0 if out["control_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
