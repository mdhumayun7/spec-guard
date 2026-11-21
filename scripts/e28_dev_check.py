#!/usr/bin/env python
"""E28 dev control (310 dev rows), before the freeze and the test run. No F1 is computed.

Checks: the normaliser answered every row; every row has a route; the template execution has one
record per route-T row with tau 0.40, primitives grouping and the E28 manifest; control C-E28 (a)
passes. Reports the route-T share per category and paraphrase variant (amended and as registered, E28
amendment 1), and template execution kinds.
Usage: python scripts/e28_dev_check.py
"""
import collections
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
E = REPO / "results/e28"
MAN = REPO / "eval/sample_ids/openref_e28_dev.jsonl"


def main():
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(MAN)}
    norm = {json.loads(l)["id"] for l in open(E / "norm/e28_dev_normalised.jsonl")}
    routes = {x["id"]: x for x in map(json.loads, open(E / "e28_dev_routes.jsonl"))}
    ex = {json.loads(l)["id"] for l in open(E / "programs/e28_dev_template_exec_tau0.40_grp.jsonl")}
    meta = json.load(open(E / "programs/e28_dev_template_exec_tau0.40_grp_meta.json"))
    t_ids = {i for i, x in routes.items() if x["route_registered"] == "T"}
    share = collections.defaultdict(lambda: [0, 0])
    for i, x in routes.items():
        k = f"{x['category']} {x['variant']}"
        share[k][0] += x["route"] == "T"
        share[k][1] += 1
        share[k + " (as registered)"][0] += x["route_registered"] == "T"
        share[k + " (as registered)"][1] += 1
    r = subprocess.run([sys.executable, str(REPO / "scripts/test_e28_template.py")], capture_output=True, text=True)
    checks = {"normaliser": norm == set(rows), "routes": set(routes) == set(rows),
              "template_exec": ex == t_ids and meta["tau"] == 0.4 and meta.get("primitives") == "grouping"
              and meta.get("manifest") == MAN.name,
              "C-E28(a)": r.returncode == 0 and "C-E28(a) passed" in r.stdout}
    print("route T share", dict(sorted(share.items())))
    print("template exec kinds", meta.get("return_kinds_this_run"))
    print("checks", checks)
    ok = all(checks.values())
    print("E28 dev control", "passed" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
