"""Bare-noun statistic on find() arguments in archived programs.

For each programs file: number of find() calls with a string literal argument,
mean words per argument, and share of single-word arguments. Computed two ways
(AST and regex); the method that reproduces the logged reference is used.

Reference (docs/research_log.md, 2026-10-01): Yi-Coder-9B C4 RefCOCO+,
6698 calls, mean 1.06 words, 94.5 percent single word.

Usage: python eval/bare_noun.py <out.json> <programs.jsonl> ...
"""
import ast
import json
import os
import re
import sys

PATTERN = re.compile(r"\.find\(\s*[\"']([^\"']*)[\"']")


def ast_args(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    found = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "find" and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            found.append(node.args[0].value)
    return found


def summarise(args):
    if not args:
        return {"calls": 0, "mean_words": None, "single_word_pct": None}
    words = [len(a.split()) for a in args]
    return {"calls": len(args),
            "mean_words": round(sum(words) / len(words), 2),
            "single_word_pct": round(100 * sum(w == 1 for w in words) / len(words), 2)}


out = {}
for path in sys.argv[2:]:
    with open(path) as fh:
        rows = [json.loads(line) for line in fh]
    a, r = [], []
    for row in rows:
        a += ast_args(row["program"])
        r += PATTERN.findall(row["program"])
    cell = {"n_programs": len(rows), "ast": summarise(a), "regex": summarise(r)}
    out[os.path.basename(path)] = cell
    print(os.path.basename(path), cell)

with open(sys.argv[1], "w") as fh:
    json.dump(out, fh, indent=2)
print("written", sys.argv[1])

