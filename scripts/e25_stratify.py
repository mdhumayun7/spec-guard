#!/usr/bin/env python
"""E25 post hoc descriptive analysis (deviation D39, added after the E25 test result).

Two-clause ordinal test samples (n 151) are stratified, and every number here is descriptive:
1. Template type: "column" (the first clause names a column) or "row".
2. Grid regularity, from the SAM 3 noun candidates the rule S3 uses (tau, alpha and duplicate
   suppression from results/e17/selection.json). A sample is "regular" when the literal reading
   (line from clause 1, member from clause 2, as S3 reads it) and the transposed reading (line
   from clause 2, member from clause 1) select the same box; "irregular" when they select
   different boxes; "undefined" when either reading selects nothing.
3. Program decomposition of each C5-G program: "literal" (group_lines side and line index from
   clause 1, order_from side and member index from clause 2), "transposed" (the reverse), or
   "other" (any other side or index, or no group_lines call).
Per stratum: n and mean F1 of C5-G (Qwen, DeepSeek), C5-O (Qwen, E19), S3 and S1 (E17), with a
95 percent bootstrap interval over samples (10,000 draws, seed 4) where n >= 10.
No hypothesis is tested. Output: results/e25/d39_stratification.json.
Usage: python scripts/e25_stratify.py
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ordinal_template import select  # noqa: E402
from e17_offline import above, nms  # noqa: E402
from openref_score import bootstrap_mean  # noqa: E402

E25 = REPO / "results/e25"
SCORES = {
    "C5-G Qwen": E25 / "test/test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp_score_per_sample.jsonl",
    "C5-G DeepSeek": E25 / "test/test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_exec_tau0.40_grp_score_per_sample.jsonl",
    "C5-O Qwen": REPO / "results/e19/test/test_7B_depth_desc_c5o_greedy_score_per_sample.jsonl",
    "S3 rule": REPO / "results/e17/s3_rule/test_score_per_sample.jsonl",
    "S1 Qwen3-VL-8B": REPO / "results/e17/s1_qwen3vl/test_score_per_sample.jsonl",
}
PROGRAMS = {
    "C5-G Qwen": E25 / "programs/test_7B_depth_desc_c5g_greedy_programs.jsonl",
    "C5-G DeepSeek": E25 / "programs/test_DeepSeek-Coder-V2-Lite_depth_desc_c5g_greedy_dedoctest_programs.jsonl",
}
GL = re.compile(r"group_lines\([^,\n]+,\s*[\"'](\w+)[\"']\s*\)")
OF = re.compile(r"order_from\([^\n]*?,\s*[\"'](\w+)[\"']\s*\)")
IDX = re.compile(r"\[\s*min\(\s*(\d+)\s*,")


def decomposition(program, cl):
    (s1, k1, _), (s2, k2, _) = cl
    g, idx = GL.search(program), IDX.findall(program)
    o = OF.search(program, g.end()) if g else None
    if not g or not o or len(idx) < 2:
        return "other"
    got = (g.group(1).lower(), int(idx[0]), o.group(1).lower(), int(idx[1]))
    if got == (s1, k1 - 1, s2, k2 - 1):
        return "literal"
    if got == (s2, k2 - 1, s1, k1 - 1):
        return "transposed"
    return "other"


def summary(vals):
    if not vals:
        return {"n": 0}
    out = {"n": len(vals), "f1": round(100 * sum(vals) / len(vals), 2)}
    if len(vals) >= 10:
        lo, hi = bootstrap_mean(vals)
        out["ci95"] = [round(100 * lo, 2), round(100 * hi, 2)]
    return out


def main():
    sel = json.load(open(REPO / "results/e17/selection.json"))
    tau, alpha, thr = sel["tau"], sel["alpha"], sel["nms"]
    f1 = {k: {r["id"]: r["f1"] for r in map(json.loads, open(p))} for k, p in SCORES.items()}
    prog = {k: {r["id"]: r["program"] for r in map(json.loads, open(p))} for k, p in PROGRAMS.items()}
    strata = {}
    for line in open(REPO / "results/e17/sam3_pass/test_cands.jsonl"):
        c = json.loads(line)
        t = c.get("template")
        if c["category"] != "ordinal" or not t or len(t["clauses"]) != 2:
            continue
        cl = [tuple(x) for x in t["clauses"]]
        boxes = nms(above(c["noun"], tau), thr)
        lit = select({"noun": t["noun"], "clauses": cl}, boxes, alpha)
        tr = select({"noun": t["noun"], "clauses": cl[::-1]}, boxes, alpha)
        reg = ("undefined" if lit is None or tr is None
               else "regular" if all(abs(a - b) < 1e-6 for a, b in zip(lit, tr)) else "irregular")
        strata[c["id"]] = {"type": cl[0][2] or "none", "regularity": reg,
                           **{k: decomposition(prog[k][c["id"]], cl) for k in PROGRAMS}}
    assert len(strata) == 151, f"expected 151 two-clause test samples, found {len(strata)}"

    out = {"deviation": "D39", "note": "post hoc, descriptive; no hypothesis tested", "n": len(strata),
           "tau": tau, "alpha": alpha, "nms": thr}
    groups = defaultdict(list)
    for i, s in strata.items():
        groups[("all",)].append(i)
        groups[("type", s["type"])].append(i)
        groups[("regularity", s["regularity"])].append(i)
        groups[("type x regularity", s["type"], s["regularity"])].append(i)
    out["by_stratum"] = {" / ".join(k): {sys_: summary([f1[sys_].get(i, 0.0) for i in ids]) for sys_ in SCORES}
                         for k, ids in sorted(groups.items())}
    for k in PROGRAMS:
        dec = defaultdict(list)
        for i, s in strata.items():
            dec[(s["type"], s[k])].append(i)
        out[f"decomposition {k}"] = {f"{t} / {d}": summary([f1[k][i] for i in ids])
                                     for (t, d), ids in sorted(dec.items())}
    (E25 / "d39_stratification.json").write_text(json.dumps(out, indent=1))
    for key, val in out["by_stratum"].items():
        print(f"{key:40s} " + "  ".join(f"{s}: {v.get('f1', '-')} (n {v['n']})" for s, v in val.items()))
    for k in PROGRAMS:
        print(f"== decomposition {k}")
        for key, v in out[f"decomposition {k}"].items():
            print(f"  {key:28s} n {v['n']:3d}  F1 {v.get('f1', '-')}  {v.get('ci95', '')}")


if __name__ == "__main__":
    main()
