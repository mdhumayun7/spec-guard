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
    out["refcoco"] = refcoco_summary()
    out["by_model"] = best_by_model()
    out["phase2b"] = phase2b_summary()
    return out


SPL = {"refcoco": "RefCOCO testA", "refcocop": "RefCOCO+ testA", "refcocog": "RefCOCOg test"}
GEN = {"ds": "DeepSeek-Coder-V2-Lite", "q7": "Qwen2.5-Coder-7B", "yi": "Yi-Coder-9B"}


def refcoco_summary():
    """RefCOCO family: C5 programs against B0 and Qwen3-VL-8B (E18, E20, E9), the C1 to C5 ladder
    (E18 post-D34 values), and Spec-Guard on testA (E23) and testB (E24). Same sources as
    results/tables/phase2b_main.md."""
    cf = {"modern": _j("results/e20/fallback_counterfactual.json") or {},
          "legacy": _j("results/e20/fallback_counterfactual_legacy.json") or {}}
    vlm = {s: (_j(f"results/phase2a_qwen3vl/qwen3vl_{s}_summary.json") or {}).get("overall_acc_iou50") for s in SPL}
    main, ladder = [], []
    for stack in ("modern", "legacy"):
        pre = "" if stack == "modern" else "legacy_"
        for s in SPL:
            for g in ("ds", "q7", "yi"):
                c5 = _j(f"results/e18_e7/{pre}c5_{g}_{s}_compare.json")
                if c5:
                    f = cf[stack].get(f"c5_{g}_{s}", {})
                    main.append({"stack": stack, "split": SPL[s], "generator": GEN[g], "program": c5["acc_post"],
                                 "program_minus_b0": c5["post_minus_b0"], "whole_image_pct": f.get("whole_image_pct"),
                                 "g4": f.get("acc_counterfactual"), "g4_minus_b0": f.get("cf_minus_b0"),
                                 "b0": c5["acc_corrected_b0"], "qwen3vl": vlm[s]})
                row = {"stack": stack, "split": SPL[s], "generator": GEN[g]}
                for c in ("c1", "c2", "c3", "c4", "c5"):
                    d = _j(f"results/e18_e7/{pre}{c}_{g}_{s}_compare.json")
                    row[c] = d["acc_post"] if d else None
                if any(row[c] is not None for c in ("c1", "c2", "c3", "c4", "c5")):
                    row["b0"] = next((_j(f"results/e18_e7/{pre}{c}_{g}_{s}_compare.json") or {}).get("acc_corrected_b0")
                                     for c in ("c5", "c4", "c2", "c1", "c3") if _j(f"results/e18_e7/{pre}{c}_{g}_{s}_compare.json"))
                    ladder.append(row)
    sg = []
    e23 = _j("results/e23/e23_results.json") or {}
    for ds, lab in (("refcoco", "RefCOCO testA"), ("refcoco+", "RefCOCO+ testA")):
        a = (e23.get(ds) or {}).get("acc")
        if a:
            sg.append({"exp": "E23", "split": lab, "generator": GEN["ds"], "program": a["program"], "rule": a["rule"],
                       "proptest": a["proptest"], "both": a["both"], "b0": a["b0"], "qwen3vl": a.get("qwen3vl_8b_e9"),
                       "both_minus_b0": e23[ds].get("both_minus_b0")})
    e24 = _j("results/e24/e24_results.json") or {}
    for ds, lab in (("refcoco", "RefCOCO testB"), ("refcoco+", "RefCOCO+ testB")):
        d = e24.get(ds) or {}
        for cell, v in d.get("cells", {}).items():
            if v.get("evaluable"):
                c, g = cell.split("_")
                sg.append({"exp": "E24", "split": lab, "generator": f"{GEN[g]}, {c.upper()}", **{k: v["acc"][k] for k in ("program", "rule", "proptest", "both")},
                           "b0": d["b0"], "qwen3vl": None, "both_minus_b0": v.get("both_minus_b0") if isinstance(v.get("both_minus_b0"), list) else None})
    return {"main": main, "ladder": ladder, "specguard": sg,
            "sources": ["results/e18_e7/*_compare.json", "results/e20/fallback_counterfactual*.json",
                        "results/phase2a_qwen3vl/*_summary.json", "results/e23/e23_results.json", "results/e24/e24_results.json"]}


# ---------------------------------------------------------------------------- models
MODELS = [
    {"id": "qwen_coder", "name": "Qwen2.5-Coder-7B-Instruct", "hf": "Qwen/Qwen2.5-Coder-7B-Instruct", "family": "Code model",
     "role": "Writes programs (C1 to C5, C5-G) and the normaliser line of the OpenRef router.", "used": "Phase 1, E7, E18, E24, E25, E27, E28"},
    {"id": "ds_coder", "name": "DeepSeek-Coder-V2-Lite-Instruct", "hf": "deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct", "family": "Code model",
     "role": "Writes programs (C1 to C5, C5-G) and every property test of Spec-Guard on RefCOCO.", "used": "Phase 1, E7, E18, E22 to E25, E27, E29"},
    {"id": "yi_coder", "name": "Yi-Coder-9B-Chat", "hf": "01-ai/Yi-Coder-9B-Chat", "family": "Code model",
     "role": "Third program writer of the E7 grid (RefCOCO testA on both stacks, RefCOCO+ testA on the legacy stack).", "used": "Phase 1, E7, E18"},
    {"id": "qwen3vl", "name": "Qwen3-VL-8B-Instruct", "hf": "Qwen/Qwen3-VL-8B-Instruct", "family": "Vision-language model",
     "role": "End-to-end baseline: answers the expression directly with boxes (frozen S1 prompt on OpenRef, E9 on RefCOCO).", "used": "E9, E17, E27, E28"},
    {"id": "sam3", "name": "SAM 3", "hf": "facebook/sam3", "family": "Detector, modern stack",
     "role": "find() and exists() inside programs; alone, the corrected detector-only baseline B0. D25 planned SAM 3.1, but facebook/sam3.1 is the video checkpoint with no transformers weights, so every image run used facebook/sam3 (decisions, 2026-11-18).", "used": "E7 to E29"},
    {"id": "glip", "name": "GLIP-L", "hf": "GLIP-L (ViperGPT release)", "family": "Detector, legacy stack",
     "role": "find() of the original ViperGPT tools; alone, the legacy B0.", "used": "Phase 1, E7, E14, E18"},
    {"id": "siglip2", "name": "SigLIP 2 So400m patch14-384", "hf": "google/siglip2-so400m-patch14-384", "family": "Attribute model, modern stack",
     "role": "verify_property(), best_text_match(); runs every property test check.", "used": "E7 onward", "component": True},
    {"id": "dav2", "name": "Depth Anything V2 Large", "hf": "depth-anything/Depth-Anything-V2-Large-hf", "family": "Depth model, modern stack",
     "role": "compute_depth() for near and far relations. D26 revision: Depth Anything 3 was rejected before any run because its package cannot share the execution environment.", "used": "E7 onward", "component": True},
    {"id": "clip", "name": "CLIP ViT-L/14", "hf": "openai/clip-vit-large-patch14", "family": "Attribute model, legacy stack",
     "role": "verify_property() and matching on the legacy stack.", "used": "Phase 1, E7", "component": True},
    {"id": "midas", "name": "MiDaS DPT hybrid", "hf": "Intel/dpt-hybrid-midas", "family": "Depth model, legacy stack",
     "role": "compute_depth() on the legacy stack.", "used": "Phase 1, E7", "component": True},
]
COLS = [("openref_all", "OpenRef, all", "F1"), ("openref_ordinal", "OpenRef, ordinal", "F1"), ("openref_para", "OpenRef, paraphrased", "F1"),
        ("refcoco", "RefCOCO testA", "Acc"), ("refcocop", "RefCOCO+ testA", "Acc"), ("refcocog", "RefCOCOg test", "Acc"),
        ("refcoco_testB", "RefCOCO testB", "Acc"), ("refcocop_testB", "RefCOCO+ testB", "Acc")]


def best_by_model():
    """For every model, its best archived result on each split and the configuration that reached it.
    A code model's configurations are its programs alone (any prompt, either stack), the OpenRef router
    it writes for, and Spec-Guard built on its programs. Every value is read from an archived file."""
    cand = {m["id"]: {c: [] for c, _, _ in COLS} for m in MODELS}
    add = lambda mid, col, v, how, src: v is not None and cand[mid][col].append({"value": v, "config": how, "source": src})  # noqa: E731
    e28, e29, e27 = _j("results/e28/e28_results.json"), _j("results/e29/e29_results.json"), _j("results/e27/e27_results.json")
    if e28:
        t, p = e28["f1_template"], e28["f1_paraphrase"]
        for col, k in (("openref_all", "all"), ("openref_ordinal", "ordinal")):
            add("qwen_coder", col, t["Router"][k], "Router (E28): normaliser and route-P programs", "results/e28")
            add("qwen_coder", col, t["C5-G Qwen"][k], "Programs alone, prompt C5-G (E25)", "results/e28")
            add("qwen3vl", col, t["S1 Qwen3-VL-8B"][k], "Frozen S1 prompt (E17)", "results/e28")
        add("qwen_coder", "openref_para", p["Router"], "Router (E28)", "results/e28")
        add("qwen_coder", "openref_para", p["C5-G Qwen"], "Programs alone, C5-G (E27)", "results/e28")
        add("qwen3vl", "openref_para", p["S1 Qwen3-VL-8B"], "Frozen S1 prompt (E27)", "results/e28")
    if e29:
        t, p = e29["f1_template"], e29["f1_paraphrase"]
        for col, k in (("openref_all", "all"), ("openref_ordinal", "ordinal")):
            add("ds_coder", col, t["Router DeepSeek"][k], "Router with DeepSeek on route P (E29)", "results/e29")
            add("ds_coder", col, t["C5-G DeepSeek"][k], "Programs alone, prompt C5-G (E25)", "results/e29")
        add("ds_coder", "openref_para", p["Router DeepSeek"], "Router with DeepSeek on route P (E29)", "results/e29")
        add("ds_coder", "openref_para", p["C5-G DeepSeek"], "Programs alone, C5-G (E27)", "results/e29")
    s2 = REPO / "results/e17/s2_b0_all/test_score_per_sample.jsonl"
    if s2.exists():
        rows = [json.loads(l) for l in open(s2)]
        add("sam3", "openref_all", 100 * sum(r["f1"] for r in rows) / len(rows), "Detector alone, every box above tau 0.40 (S2, E17)", "results/e17/s2_b0_all")
        o = [r for r in rows if r["category"] == "ordinal"]
        add("sam3", "openref_ordinal", 100 * sum(r["f1"] for r in o) / len(o), "Detector alone (S2, E17)", "results/e17/s2_b0_all")
    gen = {"q7": "qwen_coder", "ds": "ds_coder", "yi": "yi_coder"}
    cond = {"c1": "C1", "c2": "C2", "c3": "C3", "c4": "C4", "c5": "C5"}
    for stack in ("modern", "legacy"):
        pre = "" if stack == "modern" else "legacy_"
        for s in ("refcoco", "refcocop", "refcocog"):
            b0 = None
            for c in cond:
                for g, mid in gen.items():
                    d = _j(f"results/e18_e7/{pre}{c}_{g}_{s}_compare.json")
                    if d:
                        add(mid, s, d["acc_post"], f"Program alone, {cond[c]}, {stack} stack (E18, after D34)", f"results/e18_e7/{pre}{c}_{g}_{s}_compare.json")
                        b0 = d["acc_corrected_b0"]
            if b0 is not None:
                add("sam3" if stack == "modern" else "glip", s, b0, "Detector alone, corrected B0 (E14)", "results/e18_e7")
    for s, short in (("refcoco", "refcoco"), ("refcoco+", "refcocop")):
        q = _j(f"results/phase2a_qwen3vl/qwen3vl_{short}_summary.json")
        if q:
            add("qwen3vl", short, q["overall_acc_iou50"], "Direct answer (E9)", f"results/phase2a_qwen3vl/qwen3vl_{short}_summary.json")
        a = ((_j("results/e23/e23_results.json") or {}).get(s) or {}).get("acc")
        if a:
            add("ds_coder", short, a["both"], "Spec-Guard on C5 programs: rule and property test, B0 fallback (E23)", "results/e23")
    q = _j("results/phase2a_qwen3vl/qwen3vl_refcocog_summary.json")
    if q:
        add("qwen3vl", "refcocog", q["overall_acc_iou50"], "Direct answer (E9)", "results/phase2a_qwen3vl/qwen3vl_refcocog_summary.json")
    e24 = _j("results/e24/e24_results.json") or {}
    for s, col in (("refcoco", "refcoco_testB"), ("refcoco+", "refcocop_testB")):
        d = e24.get(s) or {}
        if d:
            add("sam3", col, d["b0"], "Detector alone, corrected B0 (E14, D38)", "results/e24")
        for cell, v in (d.get("cells") or {}).items():
            if not v.get("evaluable"):
                continue
            c, g = cell.split("_")
            add(gen[g], col, v["acc"]["program"], f"Program alone, {cond[c]}, modern stack (E24)", "results/e24")
            if v["acc"]["program"] > 0:   # C1 programs all fail, so Spec-Guard on C1 is the detector itself: not a coder result
                add(gen[g], col, v["acc"]["both"], f"Spec-Guard on {cond[c]} programs (E24)", "results/e24")
    out = []
    for m in MODELS:
        best = {}
        for col, _, _ in COLS:
            lst = cand[m["id"]][col]
            if lst:
                b = max(lst, key=lambda x: x["value"])
                best[col] = {**b, "n_configs": len(lst)}
        out.append({**m, "best": best})
    colmax = {col: max((x["best"][col]["value"] for x in out if col in x["best"]), default=None) for col, _, _ in COLS}
    return {"columns": [{"id": c, "label": l, "metric": m} for c, l, m in COLS], "models": out, "column_max": colmax}


def phase2b_summary():
    """Phase 2B comparison with 2026 systems (E30 to E33), Spec-Guard components and selective prediction
    (A2, E24 Note A), cost (descriptive), the registered hypotheses and the limits, and the pipeline
    walkthrough. Every number is read from an archived result file; none is computed here except the
    walkthrough's box conversion and IoU (the registered scorer's IoU). gRefCOCO and Ref-Adv-s rows,
    images and expressions are not included: their annotation licences are not confirmed, so only
    aggregate numbers are served (docs/licences.md, D40)."""
    out = {"sources": {}}
    g = {s: _j(f"results/e32/e32_e33_{s}_results.json") for s in ("testA", "testB", "conf")}
    if all(g.values()):
        out["grefcoco"] = {s: {"n": {k: v["n"] for k, v in g[s]["scores"]["router"].items()},
                               "scores": {k: g[s]["scores"][k] for k in ("router", "vlm", "vlm_e") if k in g[s]["scores"]},
                               "router_empty_rate": g[s].get("router_empty_rate"), "role": g[s].get("role")}
                           for s in g}
        out["sources"]["grefcoco"] = "results/e32/e32_e33_{testA,testB,conf}_results.json"
    hyp = []
    for f, sp in (("results/e30/e30_testA_results.json", "gRefCOCO testA"), ("results/e30/e30_testB_results.json", "gRefCOCO testB"),
                  ("results/e32/e32_e33_testA_results.json", "gRefCOCO testA"), ("results/e32/e32_e33_conf_results.json", "gRefCOCO train sample (untouched)"),
                  ("results/e31/e31_results.json", "Ref-Adv-s")):
        r = _j(f)
        if not r:
            continue
        exp = "E31" if "e31" in f else "E30" if "e30_" in f else None
        for k, v in r["hypotheses"].items():
            if "holds" not in v or "reported" in k:
                continue
            e = exp or k.split()[0]
            name = k if exp else " ".join(k.split()[1:])
            hyp.append({"exp": e, "name": name, "split": sp, "diff": v["diff"], "ci95": v["ci95"], "holds": v["holds"],
                        "post_hoc": bool(r.get("role")) and "post hoc" in r["role"] and e == "E32"})
    out["hypotheses"] = hyp
    e31 = _j("results/e31/e31_results.json")
    if e31:
        out["refadv"] = {"scores": e31["scores"], "fallback_rate": e31.get("fallback_rate")}
        out["sources"]["refadv"] = "results/e31/e31_results.json"
    a = _j("results/analysis/a1_a2.json")
    if a:
        A2 = a["A2"]
        names = {"refcoco_testB/c5_ds": "RefCOCO testB", "refcocop_testB/c5_ds": "RefCOCO+ testB", "refadv_s/c5_ds": "Ref-Adv-s"}
        cell = lambda k: A2[k]  # noqa: E731
        out["components"] = [{"setting": n, "n": cell(k)["n"], "accuracy": cell(k)["accuracy"],
                              "coverage": {v: cell(k)[f"{v}_coverage_pct"] for v in ("whole_image_only", "test_only", "both")},
                              "accepted_acc": {v: cell(k)[f"{v}_accepted_program_acc"] for v in ("whole_image_only", "test_only", "both")},
                              "both_minus_program": cell(k).get("both_minus_program")} for k, n in names.items()]
        out["router_rejections"] = {s: a["A1"][s]["A1.1"]["false_rejection (target present, router empty)"].get("exec_error_pct")
                                    for s in ("testA", "testB", "conf") if s in a["A1"]}
        out["sources"]["components"] = "results/analysis/a1_a2.json (post hoc, descriptive)"
    e24 = _j("results/e24/e24_results.json")
    if e24:
        out["note_a"] = {"RefCOCO testB": e24["refcoco"]["selective_c5_ds"], "RefCOCO+ testB": e24["refcoco+"]["selective_c5_ds"]}
        out["sources"]["note_a"] = "results/e24/e24_results.json, selective_c5_ds"
    cost = _j("results/analysis/cost_accuracy.json")
    if cost:
        out["cost"] = cost["settings"]
        out["sources"]["cost"] = "results/analysis/cost_accuracy.json (descriptive)"
    out["walkthrough"] = walkthrough_cases()
    out["figures"] = public_figures()
    return out


def walkthrough_cases():
    """The pipeline walkthrough (results/walkthrough/walkthrough.json), the cases whose images are public:
    route T on OpenRef and the two Spec-Guard cases on RefCOCO testB. Boxes are converted from the module
    bus (left, lower, right, upper; y from the bottom) to image pixels; the route-T grouping is recomputed
    with the API's own group_lines and order_from and must return the recorded answer."""
    w = _j("results/walkthrough/walkthrough.json")
    if not w:
        return []
    import sys
    sys.path.insert(0, str(REPO / "src"))
    sys.path.insert(0, str(REPO / "scripts"))
    from specguard.api.grouping import group_lines, order_from
    from e30_e31_analyze import iou

    class P:
        def __init__(self, b, i):
            self.left, self.lower, self.right, self.upper = b
            self.horizontal_center, self.vertical_center = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            self.i = i
    out = []
    for c in w["cases"]:
        if c["key"] not in ("T", "A", "F"):
            continue
        r = c["response"]
        W, H = c["image_size"]
        xy = lambda b: [b[0], H - b[3], b[2], H - b[1]]  # noqa: E731
        n = len(r.get("trace") or [])
        calls = c["calls"]
        exe, test = calls[:n], (calls[n:-1] if c["mode"] == "refcoco" else [])
        finds = [{"arg": e["argument"], "n": e["n_out"], "boxes": [xy(b) for b in e["boxes_bus"]]}
                 for e in exe if e["call"] == "find" and e["image_hw"] == [H, W]]
        grouping = None
        if c["key"] == "T":
            (s1, i1, _), (s2, i2, _) = r["template"]["clauses"]
            ps = [P(b, k) for k, b in enumerate(exe[0]["boxes_bus"])]
            lines = group_lines(ps, s1)
            pick = order_from(lines[i1 - 1], s2)[i2 - 1]
            got = xy([pick.left, pick.lower, pick.right, pick.upper])
            assert all(abs(x - y) <= 1 for x, y in zip(got, r["answer_boxes"][0])), "grouping does not reproduce the answer"
            grouping = {"lines": len(lines), "line_index": i1, "line": [xy([p.left, p.lower, p.right, p.upper]) for p in lines[i1 - 1]],
                        "pick": got, "side1": s1, "side2": s2, "k": i2}
        vb = (r.get("vlm") or {}).get("boxes") or []
        best = lambda bs: max((iou(b, g) for b in bs for g in c["gt"]), default=0.0)  # noqa: E731
        out.append({"key": c["key"], "path": c["path"], "mode": c["mode"], "id": c["id"], "query": c["query"],
                    "image_size": [W, H], "gt": c["gt"], "normalised": r.get("normalised"), "route": r.get("route"),
                    "route_reason": r.get("route_reason"), "program": r.get("program"), "program_source": r.get("program_source"),
                    "finds": finds, "depth_calls": sum(e["call"] == "compute_depth" for e in exe), "grouping": grouping,
                    "spec_guard": r.get("spec_guard"), "property_test": (r.get("property_test") or {}).get("code"),
                    "test_outcome": (r.get("property_test") or {}).get("outcome"),
                    "test_finds": [{"arg": e["argument"], "n": e["n_out"]} for e in test if e["call"] == "find"],
                    "program_box": r.get("program_box"), "b0_box": r.get("b0_box"), "answer": r["answer_boxes"], "vlm": vb,
                    "iou_system": round(best(r["answer_boxes"]), 2), "iou_vlm": round(best(vb), 2),
                    "control": c["control"], "run_commit": w.get("commit")})
    return out


# Paper figures shown on the Findings page. Figures that contain gRefCOCO or Ref-Adv-s images
# (fig_qualitative_v2, fig_walkthrough_router) are not served: their annotation licences are not confirmed.
PUBLIC_FIGURES = [
    ("fig_walkthrough_specguard", "Spec-Guard on two queries over one RefCOCO testB image: accept, and fall back to B0"),
    ("fig_router", "The decidable router"),
    ("fig_no_target", "No-target accuracy on gRefCOCO: router, Qwen3-VL-8B with S1 and with S1E"),
    ("fig_risk_coverage", "Accuracy of the programs the checks accept, against coverage"),
    ("fig_components", "Spec-Guard components on three benchmarks"),
    ("fig_cost_accuracy", "Accuracy against seconds per query, same rows"),
    ("fig_gap", "Programs minus the detector they call, both perception stacks"),
    ("fig_rescue", "Share of Qwen3-VL-8B errors the programs answer correctly"),
    ("fig_val", "Recovery on unseen validation splits"),
    ("fig_openref", "OpenRef F1 by query category"),
    ("fig_qualitative", "RefCOCO testA examples, four categories chosen by a fixed rule"),
]


def public_figures():
    return [{"name": n, "title": t} for n, t in PUBLIC_FIGURES if (REPO / f"results/figures/{n}.png").exists()]
