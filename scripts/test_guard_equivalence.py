#!/usr/bin/env python
"""Control for src/specguard/guard/checks.py: G1 and G2 give the same decision and reason as
scripts/specguard_offline.py on every program in every archived program file; G4 unit cases."""
import glob, importlib.util, json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.guard import checks as G  # noqa: E402

spec = importlib.util.spec_from_file_location("sgo", REPO / "scripts/specguard_offline.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

files = sorted(glob.glob(str(REPO / "results/phase1_programs/*.jsonl")))
files += sorted(glob.glob(str(REPO / "outputs/runs/*m1_*_val_*/programs.jsonl")))
n = diff = 0
for f in files:
    for line in open(f):
        if not line.strip():
            continue
        r = json.loads(line)
        p, q = r.get("program", ""), r.get("query", "")
        n += 1
        if G.g1_fires(p) != S.g1_fires(p) or G.g2_fires(p, q) != S.g2_fires(p, q):
            diff += 1
            if diff <= 5:
                print("DIFF", f, q)
assert n > 50000, n
assert diff == 0, f"{diff} of {n} programs differ"
print(f"G1/G2 equivalence: {len(files)} files, {n} programs, 0 differences")

assert G.g4_fires("patch", [0, 0, 640, 480], 640, 480) == (True, "whole image")
assert G.g4_fires("patch", [1, 0.5, 639, 480], 640, 480) == (True, "whole image")
assert G.g4_fires("patch", [0, 0, 600, 480], 640, 480) == (False, "")
assert G.g4_fires("error", None, 640, 480) == (True, "result kind error")
assert G.g4_fires("str", None, 640, 480) == (True, "result kind str")
assert G.g4_fires("patch", None, 640, 480) == (True, "no patch result")
print("G4 unit tests passed")
print("GUARD EQUIVALENCE TESTS PASSED")
