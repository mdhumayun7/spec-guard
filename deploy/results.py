"""Results served to the demo interface, read from archived JSON only (project convention: no typed
numbers in figures or tables). Sources: results/e24, e25, e27, e28, e29 and deploy/published_2026.json
(numbers other papers report, each with its source). The interface draws every chart and table from
the dictionary returned by summary(); nothing is recomputed here.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _j(rel):
    p = REPO / rel
    return json.load(open(p)) if p.exists() else None


def summary():
    R = {e: _j(f"results/{e}/{e}_results.json") for e in ("e24", "e25", "e27", "e28", "e29")}
    e28, e29, e27 = R["e28"], R["e29"], R["e27"]
    out = {"sources": {e: f"results/{e}/{e}_results.json" for e, v in R.items() if v}}
    if e28:
        t, p = e28["f1_template"], e28["f1_paraphrase"]
        out["headline"] = {
            "router_all": t["Router"]["all"], "s1_all": t["S1 Qwen3-VL-8B"]["all"],
            "router_minus_s1_all": e28["comparisons"]["Router minus S1, all template rows"],
            "router_minus_c5g_para": e28["comparisons"]["Router minus C5-G, ordinal paraphrase"],
            "router_para": p["Router"], "c5g_para": p["C5-G Qwen"], "s1_para": p["S1 Qwen3-VL-8B"],
            "router_ordinal": t["Router"]["ordinal"], "s1_ordinal": t["S1 Qwen3-VL-8B"]["ordinal"],
            "n_all": e28["comparisons"]["Router minus S1, all template rows"]["n"],
        }
        series = [("Router (E28)", "Router"), ("Generated programs, C5-G", "C5-G Qwen"), ("Qwen3-VL-8B, S1", "S1 Qwen3-VL-8B")]
        out["by_type"] = {
            "groups": [["ordinal", "Ordinal"], ["para", "Ordinal, paraphrased"], ["multi", "Multi-target"],
                       ["single", "Single-target"], ["all", "All"]],
            "series": [{"name": n, "values": {**{g: t[k][g] for g in ("ordinal", "multi", "single", "all")}, "para": p[k]}}
                       for n, k in series],
            "source": "results/e28/e28_results.json"}
        rows = []
        for name, key, src, exp in [("Router, Qwen2.5-Coder-7B", "Router", e28, "E28"),
                                    ("Router, DeepSeek-Coder-V2-Lite", "Router DeepSeek", e29, "E29"),
                                    ("Generated programs, C5-G Qwen", "C5-G Qwen", e28, "E25, E27"),
                                    ("Generated programs, C5-G DeepSeek", "C5-G DeepSeek", e29, "E25, E27"),
                                    ("Qwen3-VL-8B, S1 prompt", "S1 Qwen3-VL-8B", e28, "E17, E27")]:
            if src and key in src["f1_template"]:
                v = src["f1_template"][key]
                rows.append({"system": name, "exp": exp, "ordinal": v["ordinal"], "para": src["f1_paraphrase"].get(key),
                             "multi": v["multi"], "single": v["single"], "all": v["all"]})
        rows.append({"system": "Rule only, S3", "exp": "E17", "ordinal": t["S3 rule"]["ordinal"], "para": None,
                     "multi": None, "single": None, "all": None, "note": "cannot read paraphrases"})
        if e27:
            rows.append({"system": "Normaliser plus rule, S3-N", "exp": "E27", "ordinal": None,
                         "para": e27["f1_paraphrase_mean"].get("S3-N normaliser + rule"), "multi": None, "single": None, "all": None})
        out["main_table"] = rows
        out["oracle_bound_not_accuracy"] = e28["oracle_upper_bound_not_accuracy"]
        out["latency_s"] = e28["latency_s_descriptive"]
        out["route_share"] = e28["route_T_share"]
    comps = []
    for e in ("e28", "e29"):
        for k, v in ((R[e] or {}).get("comparisons") or {}).items():
            if not k.startswith("As registered"):
                comps.append({"exp": e.upper(), "name": k, **v})
    out["comparisons"] = comps
    hyps = []
    for e in ("e24", "e25", "e27", "e28", "e29"):
        for k, v in ((R[e] or {}).get("hypotheses") or {}).items():
            if isinstance(v, bool):
                hyps.append({"exp": e.upper(), "name": k, "holds": v})
    out["hypotheses"] = hyps
    if R["e24"]:
        rc = []
        for ds in ("refcoco", "refcoco+"):
            d = R["e24"].get(ds)
            for cell, v in (d or {}).get("cells", {}).items():
                if v.get("evaluable"):
                    rc.append({"setting": f"{ds} testB, {cell}", **v["acc"], "b0": d["b0"], "n": d["n"]})
        out["refcoco"] = rc
    out["published"] = _j("deploy/published_2026.json")
    return out
