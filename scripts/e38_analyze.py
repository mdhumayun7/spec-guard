#!/usr/bin/env python
"""E38 analysis: the frozen E28 router on natural ordinal expressions from RefCOCO testA, RefCOCO val and
RefCOCOg test (eval/sample_ids/e38_natural_ordinal.jsonl, 628 rows). Written before any E38 job.

Systems, per row (one ground-truth box per row):
  Router   route T (amended, E28) -> template program executed with live SAM 3; route P -> the C5-G
           Qwen2.5-Coder-7B program of this experiment. Router as registered (no preservation check)
           is scored as well.
  C5-G     the C5-G Qwen2.5-Coder-7B program on every row (the router's own route P).
  B0       corrected detector top box for the whole expression (E14, archived).
  Descriptive only, on the RefCOCO testA and RefCOCOg rows where archived records exist: Qwen3-VL-8B (E9)
  and the post-fix C5 programs of both generators (E7 after D34).
Metrics: Acc@0.5 of the first returned box (primary; an empty answer scores 0) and OpenRef per-sample F1
(scripts/openref_score.score_sample). Paired differences, referent cluster bootstrap (split and ref_id),
10,000 draws, seed 4.
Control (run first; no hypothesis is read unless every part passes):
  (a) manifest: 628 rows, per-split counts 147 / 421 / 60, unique ids;
  (b) the normaliser answered every row and every row has a route;
  (c) template execution: one record per row routed T as registered, tau 0.40, primitives grouping;
  (d) C5-G programs and executions: one per row;
  (e) B0 joins every row by index with the same query and box.
Hypotheses (registered in docs/experiments.md, E38):
  H1 Router - C5-G, Acc@0.5, all rows: lower bound of the 95% interval above zero.
  H2 Router - B0, Acc@0.5, all rows: lower bound above zero.
Output: results/e38/e38_results.json.
"""
import glob
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from openref_score import clip, iou, score_sample  # noqa: E402

MAN = REPO / "eval/sample_ids/e38_natural_ordinal.jsonl"
COUNTS = {"refcoco_testA": 147, "refcoco_val": 421, "refcocog_test": 60}
B0F = {"refcoco_testA": "e14_modern_refcoco_test", "refcoco_val": "e14_modern_refcoco_val",
       "refcocog_test": "e14_modern_refcocog_test"}
ARCH = {"refcoco_testA": "refcoco", "refcocog_test": "refcocog"}


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def one(pattern):
    f = sorted(glob.glob(str(REPO / pattern)))
    assert len(f) == 1, f"expected one file for {pattern}, found {f}"
    return Path(f[0])


def ci(diff, cl, draws=10000, seed=4):
    g = {}
    for d, c in zip(diff, cl):
        g.setdefault(c, []).append(d)
    keys, rng, ms = list(g), random.Random(seed), []
    for _ in range(draws):
        s = t = 0
        for _ in range(len(keys)):
            x = g[keys[rng.randrange(len(keys))]]
            s += sum(x); t += len(x)
        ms.append(100.0 * s / t)
    ms.sort()
    return [round(100.0 * sum(diff) / len(diff), 2), round(ms[int(0.025 * draws)], 2),
            round(ms[int(0.975 * draws)], 2)]


def hit(row, boxes):
    if not boxes:
        return 0
    W, H = row["width"], row["height"]
    return int(iou(clip(row["gt"][0], W, H), clip(boxes[0], W, H)) >= 0.5)


def pct(v):
    return round(100.0 * sum(v) / len(v), 2) if v else None


def main():
    rows = jl(MAN)
    ids = [r["id"] for r in rows]
    R = {r["id"]: r for r in rows}
    ctl = {}
    per = {s: sum(r["split"] == s for r in rows) for s in COUNTS}
    ctl["a_manifest"] = {"passed": len(rows) == 628 and per == COUNTS and len(set(ids)) == 628, "counts": per}

    routes = {x["id"]: x for x in jl(REPO / "results/e28/e38_natural_ordinal_routes.jsonl")}
    norm = {x["id"] for x in jl(REPO / "results/e28/norm/e38_natural_ordinal_normalised.jsonl")}
    ctl["b_routes"] = {"passed": set(routes) == set(ids) and norm == set(ids)}

    tpath = one("results/e28/programs/e38_natural_ordinal_template_exec_tau*_grp.jsonl")
    tex = {x["id"]: x for x in jl(tpath)}
    tmeta = json.load(open(str(tpath).replace(".jsonl", "_meta.json")))
    t_reg = {i for i, x in routes.items() if x["route_registered"] == "T"}
    t_amd = {i for i, x in routes.items() if x["route"] == "T"}
    ctl["c_template_exec"] = {"passed": set(tex) == t_reg and t_amd <= t_reg and tmeta["tau"] == 0.4
                              and tmeta["primitives"] == "grouping", "n": len(tex), "tau": tmeta["tau"]}

    gprog = jl(one("results/e38/programs/e38_natural_ordinal_7B_depth_desc_c5g_greedy_programs.jsonl"))
    gpath = one("results/e38/programs/e38_natural_ordinal_7B_depth_desc_c5g_greedy_exec_tau*_grp.jsonl")
    gex = {x["id"]: x for x in jl(gpath)}
    ctl["d_c5g"] = {"passed": {p["id"] for p in gprog} == set(ids) and set(gex) == set(ids),
                    "programs": len(gprog), "executions": len(gex)}

    b0 = {}
    ok_b0 = True
    for s, stem in B0F.items():
        e14 = {x["index"]: x for x in jl(REPO / f"results/phase2a_e14/{stem}.jsonl")}
        for r in rows:
            if r["split"] != s:
                continue
            x = e14.get(r["index"])
            if x is None or x["query"] != r["expression"] or x["ref_id"] != r["ref_id"]:
                ok_b0 = False; continue
            b0[r["id"]] = [x["top1_pred"]] if x["top1_pred"] is not None else []
    ctl["e_b0_join"] = {"passed": ok_b0 and set(b0) == set(ids)}
    res = {"control": ctl, "control_passed": all(v["passed"] for v in ctl.values())}
    if not res["control_passed"]:
        print(json.dumps(res, indent=1)); print("CONTROL FAILED: no hypothesis is read")
        (REPO / "results/e38").mkdir(parents=True, exist_ok=True)
        (REPO / "results/e38/e38_results.json").write_text(json.dumps(res, indent=1))
        return 1

    def router(i, amended=True):
        t = t_amd if amended else t_reg
        return tex[i]["boxes"] if i in t else gex[i]["boxes"]

    systems = {"Router": {i: router(i) for i in ids}, "Router as registered": {i: router(i, False) for i in ids},
               "C5-G Qwen": {i: gex[i]["boxes"] for i in ids}, "B0": b0}
    cl = [f"{R[i]['split'].split('_')[0]}:{R[i]['ref_id']}" for i in ids]
    acc = {s: {i: hit(R[i], b[i]) for i in ids} for s, b in systems.items()}
    f1 = {s: {i: score_sample(R[i], b[i])["f1"] for i in ids} for s, b in systems.items()}
    subsets = {"all": ids, **{s: [i for i in ids if R[i]["split"] == s] for s in COUNTS},
               "route T": [i for i in ids if i in t_amd], "route P": [i for i in ids if i not in t_amd]}
    res["route_T_share"] = {s: [sum(i in t_amd for i in v), len(v)] for s, v in subsets.items() if s in COUNTS or s == "all"}
    res["route_T_share_as_registered"] = {s: [sum(i in t_reg for i in v), len(v)] for s, v in subsets.items()
                                          if s in COUNTS or s == "all"}
    res["acc50"] = {sub: {s: pct([acc[s][i] for i in v]) for s in systems} for sub, v in subsets.items() if v}
    res["f1"] = {sub: {s: pct([f1[s][i] for i in v]) for s in systems} for sub, v in subsets.items() if v}
    res["paired_acc50"] = {}
    for sub in ("all", "route T", "route P"):
        v = subsets[sub]
        if not v:
            continue
        c = [cl[ids.index(i)] for i in v]
        for a, b in (("Router", "C5-G Qwen"), ("Router", "B0"), ("C5-G Qwen", "B0")):
            res["paired_acc50"][f"{a} minus {b}, {sub}"] = ci([acc[a][i] - acc[b][i] for i in v], c)

    # descriptive: archived systems on the rows where they exist (same index, same query)
    desc = {}
    for s, ds in ARCH.items():
        v = subsets[s]
        arch = {"Qwen3-VL-8B": f"results/phase2a_qwen3vl/qwen3vl_{ds}_records.jsonl",
                "C5 Qwen2.5-Coder-7B": f"results/e18_e7/records/e7_modern_d34_c5_q7_{ds}_records.jsonl",
                "C5 DeepSeek-Coder-V2-Lite": f"results/e18_e7/records/e7_modern_d34_c5_ds_{ds}_records.jsonl"}
        for name, f in arch.items():
            recs = {x["index"]: x for x in jl(REPO / f)}
            hits = []
            for i in v:
                x = recs[R[i]["index"]]
                assert x["query"] == R[i]["expression"], f"{f}: query differs at {R[i]['index']}"
                hits.append(int((x.get("iou") or 0.0) >= 0.5))
            desc.setdefault(name, {})[s] = pct(hits)
        for name in ("Router", "C5-G Qwen", "B0"):
            desc.setdefault(name, {})[s] = res["acc50"][s][name]
    res["descriptive_archived_acc50"] = desc
    pa = res["paired_acc50"]
    res["hypotheses"] = {"H1_router_above_c5g": pa["Router minus C5-G Qwen, all"][1] > 0,
                         "H2_router_above_b0": pa["Router minus B0, all"][1] > 0}
    (REPO / "results/e38").mkdir(parents=True, exist_ok=True)
    (REPO / "results/e38/e38_results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
