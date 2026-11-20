#!/usr/bin/env python
"""E25 dev control (OpenRef dev, 50 samples per category), run before the test run and the freeze.

Reports, per generator: programs, parse rate (DeepSeek after the E17 strip rule), programs carrying
the doctest marker ">>>", the share of two-clause ordinal programs that call group_lines, the share
whose first group_lines side matches the template's first clause, and execution return kinds.
No F1 is computed: dev serves only to check that the prompt and the executor work.
Pass rule (registered): Qwen parses >= 99 percent with no marker; DeepSeek parses >= 99 percent
after stripping; every execution record exists. Usage: python scripts/e25_dev_check.py
"""
import ast
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ordinal_template import parse  # noqa: E402

P = REPO / "results/e25/programs"
GL = re.compile(r"group_lines\(\s*[^,()]+(?:\([^()]*\))?\s*,\s*[\"'](\w+)[\"']")


def ok(code):
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def main():
    passed = True
    for g, strip in (("7B", False), ("DeepSeek-Coder-V2-Lite", True)):
        raw = [json.loads(l) for l in open(P / f"dev_lim50_{g}_depth_desc_c5g_greedy_programs.jsonl")]
        src = ([json.loads(l) for l in open(P / f"dev_lim50_{g}_depth_desc_c5g_greedy_dedoctest_programs.jsonl")]
               if strip else raw)
        ex_name = f"dev_lim50_{g}_depth_desc_c5g_greedy{'_dedoctest' if strip else ''}_exec_tau0.40_grp"
        ex = [json.loads(l) for l in open(P / f"{ex_name}.jsonl")]
        meta = json.load(open(P / f"{ex_name}_meta.json"))
        n, n_parse = len(src), sum(ok(r["program"]) for r in src)
        n_mark = sum(">>>" in r["program"] for r in raw)
        two = [r for r in src if r["category"] == "ordinal" and (t := parse(r["query"])) and len(t["clauses"]) == 2]
        used = [r for r in two if "group_lines(" in r["program"]]
        side = sum(1 for r in used if (m := GL.search(r["program"]))
                   and m.group(1).lower() == parse(r["query"])["clauses"][0][0])
        g_ok = (n_parse >= 0.99 * n and (strip or n_mark == 0) and len(ex) == n
                and meta.get("primitives") == "grouping")
        passed &= g_ok
        print(f"{g}: programs {n}, parse {n_parse}, marker {n_mark}, two-clause {len(two)}, "
              f"call group_lines {len(used)}, first side matches {side}, kinds {meta.get('return_kinds_this_run')}, "
              f"control {'passed' if g_ok else 'FAILED'}")
    print("E25 dev control", "passed" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
