#!/usr/bin/env python
"""E27 dev control (OpenRef dev, 40 samples x P0 to P4 = 200 rows), before the freeze and the test run.

Per system: rows written, program parse rate (DeepSeek after the strip rule), doctest markers,
execution records, two-clause programs calling group_lines per variant, S1 records, and the share
of normalised lines the E17 parser reads (S3-N). No F1 is computed on dev.
Pass rule (registered): Qwen parses >= 99 percent with no marker; DeepSeek >= 99 percent after
stripping; every execution, S1 and normaliser record exists; executor meta names the E27 manifest
and primitives grouping. Usage: python scripts/e27_dev_check.py
"""
import ast
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ordinal_template import parse  # noqa: E402

E = REPO / "results/e27"
MAN = REPO / "eval/sample_ids/openref_e27_dev.jsonl"


def ok(code):
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def main():
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(MAN)}
    n = len(rows)
    passed = True
    for short, strip in (("7B", False), ("DeepSeek-Coder-V2-Lite", True)):
        base = f"e27_dev_{short}_depth_desc_c5g_greedy"
        raw = [json.loads(l) for l in open(E / f"programs/{base}_programs.jsonl")]
        src = [json.loads(l) for l in open(E / f"programs/{base}_dedoctest_programs.jsonl")] if strip else raw
        exn = f"{base}{'_dedoctest' if strip else ''}_exec_tau0.40_grp"
        ex = [json.loads(l) for l in open(E / f"programs/{exn}.jsonl")]
        meta = json.load(open(E / f"programs/{exn}_meta.json"))
        n_parse = sum(ok(x["program"]) for x in src)
        n_mark = sum(">>>" in x["program"] for x in raw)
        gl = {}
        for x in src:
            r = rows[x["id"]]
            if len(r["template"]["clauses"]) == 2:
                gl.setdefault(r["variant"], [0, 0])
                gl[r["variant"]][0] += "group_lines(" in x["program"]
                gl[r["variant"]][1] += 1
        g_ok = (len(src) == n and n_parse >= 0.99 * n and (strip or n_mark == 0) and len(ex) == n
                and meta.get("primitives") == "grouping" and meta.get("manifest") == MAN.name)
        passed &= g_ok
        print(f"C5-G {short}: rows {len(src)}/{n}, parse {n_parse}, marker {n_mark}, exec {len(ex)}, "
              f"two-clause group_lines by variant {gl}, kinds {meta.get('return_kinds_this_run')}, "
              f"control {'passed' if g_ok else 'FAILED'}")
    s1 = [json.loads(l) for l in open(E / "s1/e27_dev_preds.jsonl")]
    s1_ok = {x["id"] for x in s1} == set(rows)
    norm = [json.loads(l) for l in open(E / "s3n/e27_dev_normalised.jsonl")]
    n_read = {}
    for x in norm:
        v = rows[x["id"]]["variant"]
        n_read.setdefault(v, [0, 0])
        n_read[v][0] += parse(x["normalised"]) is not None
        n_read[v][1] += 1
    n_ok = {x["id"] for x in norm} == set(rows)
    passed &= s1_ok and n_ok
    print(f"S1: records {len(s1)}/{n}, control {'passed' if s1_ok else 'FAILED'}")
    print(f"S3-N normaliser: records {len(norm)}/{n}, parsed by the E17 parser per variant {n_read}, "
          f"control {'passed' if n_ok else 'FAILED'}")
    print("E27 dev control", "passed" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
