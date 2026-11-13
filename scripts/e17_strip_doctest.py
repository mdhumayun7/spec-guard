#!/usr/bin/env python
"""E17 post hoc analysis (amendment 3): remove doctest prompt markers from programs.

Some generated programs repeat the ">>> " marker that the prompt's examples carry, which
makes them invalid Python. This script applies one mechanical rule to every line of every
program: a leading ">>>" followed by at most one space is removed. Nothing else changes;
no ground truth or execution result is read. The output is a new programs file, so the
pre-registered run on the unmodified programs stays as it is.

  python scripts/e17_strip_doctest.py --programs results/e17/s4_programs/<tag>_programs.jsonl
"""
import argparse, ast, json, re
from pathlib import Path

MARK = re.compile(r"^>>> ?")


def strip(program):
    return "\n".join(MARK.sub("", ln) for ln in program.split("\n"))


def parses(code):
    try:
        ast.parse(code); return True
    except SyntaxError:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--programs", required=True)
    a = ap.parse_args()
    src = Path(a.programs)
    dst = src.with_name(src.name.replace("_programs.jsonl", "_dedoctest_programs.jsonl"))
    n = changed = before = after = 0
    with open(dst, "w") as fh:
        for line in open(src):
            r = json.loads(line)
            new = strip(r["program"])
            n += 1
            changed += new != r["program"]
            before += parses(r["program"])
            after += parses(new)
            r["program_original_parses"] = parses(r["program"])
            r["program"] = new
            r["parses"] = parses(new)
            r["repair"] = "strip leading '>>> ?' per line (E17 amendment 3)"
            fh.write(json.dumps(r) + "\n")
    print(f"{src.name}: n={n} programs_changed={changed} parses_before={before} parses_after={after}")
    print(f"written {dst}")


if __name__ == "__main__":
    main()
