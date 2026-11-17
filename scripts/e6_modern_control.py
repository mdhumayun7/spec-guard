#!/usr/bin/env python
"""E6 control C-mod: after the D35 patch, archived programs re-executed on the modern stack
must reproduce the archived post-D34 outputs (kind, boxes, error) on every sample. Programs
that take an element of a set() of patches (E18, set-order nondeterminism) are listed
separately and not counted as failures.

  python scripts/e6_modern_control.py NEW_exec.jsonl ARCHIVED_exec.jsonl PROGRAMS.jsonl
"""
import json, sys

new = {r["id"]: r for r in map(json.loads, open(sys.argv[1]))}
old = {r["id"]: r for r in map(json.loads, open(sys.argv[2]))}
progs = {r["id"]: r["program"] for r in map(json.loads, open(sys.argv[3]))}
same, diff, setdiff = 0, [], []
for i, r in new.items():
    o = old[i]
    if (r["kind"], r["boxes"], r["error"]) == (o["kind"], o["boxes"], o["error"]):
        same += 1
    elif "set(" in progs[i]:
        setdiff.append(i)
    else:
        diff.append(i)
print(f"compared {len(new)} identical {same} differ {len(diff)} differ_with_set {len(setdiff)}")
for i in diff[:10]:
    print(" DIFF", i, old[i]["kind"], old[i]["boxes"][:2], old[i]["error"], "->",
          new[i]["kind"], new[i]["boxes"][:2], new[i]["error"])
for i in setdiff:
    print(" SET ", i)
print("C-MOD PASSED" if not diff else "C-MOD FAILED")
sys.exit(1 if diff else 0)
