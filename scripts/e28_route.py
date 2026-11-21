#!/usr/bin/env python
"""E28 router, step 2 (no GPU): decide the route of every row and write the template programs.

Decidable rule, applied to the normaliser's line only (no label, no answer):
  route T  the line is read by the E17 parser, directly or with the clauses in either order
           (scripts/e27_rule.read_normalised, E27 amendment 1). The row is answered by a
           deterministic program built from the parsed template (template_program below), executed
           with live SAM 3 and the E25 primitives. No language model writes this program.
  route P  otherwise. The row is answered by the frozen C5-G Qwen2.5-Coder-7B program (E25 for
           template phrasing, E27 for paraphrases); its archived execution is reused.
Amendment 1 (before the freeze, no F1 seen): route T also requires a query-preservation check,
preserved() below. On dev the normaliser wrote "from left {first} <noun>" for 29 of 50 multi-target
and 26 of 50 single-target expressions that state no ordinal ("black car"). Each clause of the
parsed template must be stated in the original expression: its side word, its index (an ordinal
word, misspelling or number read by the E17 ordinal_value, or for index 1 a superlative such as
"leftmost" or "top row"), and for a line clause its unit word. The routes file keeps the route as
registered ("route_registered") beside the amended one ("route"); template programs are written
for every row routed T as registered, a superset, so both routers are scored from one run.
The template program implements the E17 rule S3 with the primitives, exactly as the reference
program of control C-E25 (a) (scripts/test_e25_grouping.py), and returns None (an empty
prediction) where S3 selects nothing.
Outputs: results/e28/<stem>_routes.jsonl and results/e28/programs/<stem>_template_programs.jsonl.
Usage: python scripts/e28_route.py --manifest eval/sample_ids/openref_e28_test.jsonl
"""
import argparse
import collections
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from e27_rule import read_normalised  # noqa: E402
from ordinal_template import ordinal_value  # noqa: E402
import re  # noqa: E402

HORIZONTAL = ("left", "right")


def template_program(t):
    """Program text for a parsed template {"noun", "clauses": [(side, k, unit), ...]}."""
    noun = json.dumps(t["noun"])
    head = ("def execute_command(image) -> ImagePatch:\n"
            "    image_patch = ImagePatch(image)\n"
            f"    patches = image_patch.find({noun})\n")
    cl = t["clauses"]
    if len(cl) == 1:
        side, k, unit = cl[0]
        if unit is None:
            return head + (f"    seq = order_from(patches, {json.dumps(side)})\n"
                           f"    return seq[{k - 1}] if len(seq) >= {k} else None\n")
        within = "top" if side in HORIZONTAL else "left"
        return head + (f"    lines = group_lines(patches, {json.dumps(side)})\n"
                       f"    if len(lines) < {k}:\n        return None\n"
                       f"    return order_from(lines[{k - 1}], {json.dumps(within)})[0]\n")
    (s1, k1, _), (s2, k2, _) = cl
    if (s1 in HORIZONTAL) == (s2 in HORIZONTAL):
        return head + "    return None\n"
    return head + (f"    lines = group_lines(patches, {json.dumps(s1)})\n"
                   f"    if len(lines) < {k1}:\n        return None\n"
                   f"    seq = order_from(lines[{k1 - 1}], {json.dumps(s2)})\n"
                   f"    return seq[{k2 - 1}] if len(seq) >= {k2} else None\n")


def preserved(expression, t):
    """Amendment 1: every clause of the template is stated in the original expression."""
    text = expression.lower().replace("{", " ").replace("}", " ")
    toks = re.findall(r"[a-z0-9\-]+", text)
    for side, k, unit in t["clauses"]:
        if not re.search(rf"\b{side}(most)?\b", text):
            return False
        stated = any(ordinal_value(w) == k for w in toks)
        if not stated and k == 1:
            stated = bool(re.search(rf"\b{side}most\b", text) or
                          (unit and re.search(rf"\b{side}(most)? {unit}\b", text)))
        if not stated or (unit and not re.search(rf"\b{unit}s?\b", text)):
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.manifest)]
    stem = Path(a.manifest).stem.replace("openref_", "")
    norm = {x["id"]: x["normalised"] for x in map(json.loads, open(REPO / f"results/e28/norm/{stem}_normalised.jsonl"))}
    assert set(norm) == {r["id"] for r in rows}, "normaliser output does not cover the manifest"
    out = REPO / "results/e28"
    (out / "programs").mkdir(parents=True, exist_ok=True)
    stats = collections.Counter()
    with open(out / f"{stem}_routes.jsonl", "w") as fr, \
            open(out / f"programs/{stem}_template_programs.jsonl", "w") as fp:
        for r in rows:
            t, how = read_normalised(norm[r["id"]])
            route_reg = "T" if t is not None else "P"
            route = "T" if t is not None and preserved(r["expression"], t) else "P"
            key = r.get("variant", "P0") if r["source"] == "e27" else "P0"
            stats[(r["category"], key, f"registered {route_reg}, amended {route}")] += 1
            fr.write(json.dumps({"id": r["id"], "category": r["category"], "source": r["source"], "variant": key,
                                 "route": route, "route_registered": route_reg, "read": how, "normalised": norm[r["id"]],
                                 "template": t and {"noun": t["noun"], "clauses": [list(c) for c in t["clauses"]]}}) + "\n")
            if route_reg == "T":
                fp.write(json.dumps({"id": r["id"], "category": r["category"], "query": r["expression"],
                                     "program": template_program(t)}) + "\n")
    summary = {f"{c} {v} {rt}": n for (c, v, rt), n in sorted(stats.items())}
    json.dump({"manifest": Path(a.manifest).name, "routes": summary}, open(out / f"{stem}_routes_meta.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
