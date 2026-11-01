#!/usr/bin/env python3
"""Audit every archived generated-program file for text that cannot execute.

A markdown code fence left at the start of the generated text makes the
program fail to compile on line 1, which the executor records as a
SyntaxError and scores as a miss. That is a harness defect, not a property
of the generator or of the prompt condition, so its extent has to be known
before any accuracy difference involving the affected cells is reported.

For each file this reports how many programs start with a fence, how many
compile, how many define execute_command after the fence is stripped, and
what the generation harness itself recorded in its `parses` field.

Usage:
  python scripts/audit_program_text.py
"""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROGS = REPO / "results" / "phase1_programs"
FENCE = re.compile(r"^\s*```")


def strip_fence(src):
    lines = src.split("\n")
    if lines and FENCE.match(lines[0]):
        lines = lines[1:]
    while lines and not FENCE.match(lines[-1]) and lines[-1].strip() == "":
        lines.pop()
    if lines and FENCE.match(lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines)


def compiles(src):
    try:
        compile(src, "<p>", "exec")
        return True
    except SyntaxError:
        return False


def main():
    files = sorted(PROGS.glob("*.jsonl"))
    print(f"{len(files)} program files\n")
    hdr = (f"{'file':62s} {'n':>5s} {'fence':>6s} {'comp':>6s} "
           f"{'comp_s':>7s} {'exec_cmd_s':>11s} {'parses=T':>9s}")
    print(hdr)
    print("-" * len(hdr))
    totals = {"n": 0, "fence": 0, "comp": 0, "comp_s": 0, "exec_s": 0}
    flagged = []
    for f in files:
        recs = [json.loads(l) for l in open(f)]
        n = len(recs)
        fence = comp = comp_s = exec_s = 0
        parses_true = 0
        for r in recs:
            src = str(r.get("program", ""))
            if FENCE.match(src.split("\n")[0] if src else ""):
                fence += 1
            if compiles(src):
                comp += 1
            s = strip_fence(src)
            if compiles(s):
                comp_s += 1
                if "def execute_command" in s:
                    exec_s += 1
            if r.get("parses") is True:
                parses_true += 1
        name = f.name
        short = name[name.find("m1_") + 3:].replace("_greedy.jsonl", "") if "m1_" in name else name
        print(f"{short:62s} {n:5d} {100*fence/n:5.1f}% {100*comp/n:5.1f}% "
              f"{100*comp_s/n:6.1f}% {100*exec_s/n:10.1f}% {100*parses_true/n:8.1f}%")
        totals["n"] += n; totals["fence"] += fence; totals["comp"] += comp
        totals["comp_s"] += comp_s; totals["exec_s"] += exec_s
        if fence > 0.01 * n:
            flagged.append((short, n, fence, comp, comp_s, exec_s))

    t = totals
    print(f"\nall files: n={t['n']}  fence={100*t['fence']/t['n']:.1f}%  "
          f"compiles={100*t['comp']/t['n']:.1f}%  "
          f"compiles after strip={100*t['comp_s']/t['n']:.1f}%  "
          f"defines execute_command after strip={100*t['exec_s']/t['n']:.1f}%")

    print(f"\n{len(flagged)} files have a fence on more than 1 percent of programs:")
    for short, n, fence, comp, comp_s, exec_s in flagged:
        print(f"  {short}")
        print(f"    n={n}  fence={fence}  compiles={comp}  "
              f"compiles_stripped={comp_s}  defines_execute_command_stripped={exec_s}")


if __name__ == "__main__":
    main()
