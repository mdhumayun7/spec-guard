#!/usr/bin/env python
"""E17 analysis: ordinal test F1 by template shape, for every system with a score file.

Template shape comes from scripts/ordinal_template.parse (frozen): one clause
("from left {k} noun") or two clauses (a row or column, then a position in it); templates
that do not parse form their own group. For program systems the execution records are
also summarised per shape: return kinds and the leading error types. Analysis only; it
reads archived per-sample scores and changes no result.

  python scripts/e17_ordinal_breakdown.py
"""
import collections, glob, json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ordinal_template import parse  # noqa: E402

E = REPO / "results" / "e17"


def shape(expr):
    p = parse(expr)
    if p is None:
        return "unparsed"
    return "one_clause" if len(p["clauses"]) == 1 else "two_clause"


def main():
    man = {}
    for l in open(REPO / "eval/sample_ids/openref_e17_test.jsonl"):
        r = json.loads(l)
        if r["category"] == "ordinal":
            man[r["id"]] = shape(r["expression"])
    shapes = ["one_clause", "two_clause", "unparsed"]
    n = collections.Counter(man.values())
    out = {"n": dict(n), "systems": {}, "programs": {}}
    print("ordinal test samples by shape:", dict(n))
    print(f"\n{'system':62s} " + " ".join(f"{s:>12s}" for s in shapes) + f" {'all':>8s}")
    for f in sorted(glob.glob(str(E / "**" / "*score_per_sample.jsonl"), recursive=True)):
        if "/dev" in f or "dev_" in Path(f).name:
            continue
        acc = collections.defaultdict(list)
        for l in open(f):
            r = json.loads(l)
            if r["id"] in man:
                acc[man[r["id"]]].append(r["f1"]); acc["all"].append(r["f1"])
        if len(acc["all"]) != len(man):
            continue
        name = str(Path(f).relative_to(E)).replace("_score_per_sample.jsonl", "")
        row = {s: (100 * sum(acc[s]) / len(acc[s]) if acc[s] else None) for s in shapes + ["all"]}
        out["systems"][name] = row
        print(f"{name[-62:]:62s} " + " ".join(f"{row[s]:12.2f}" if row[s] is not None else f"{'-':>12s}"
                                                for s in shapes) + f" {row['all']:8.2f}")
    for f in sorted(glob.glob(str(E / "s4_programs" / "test_*_exec_tau*.jsonl"))):
        if "_score" in Path(f).name:
            continue
        kinds = collections.defaultdict(collections.Counter)
        errs = collections.defaultdict(collections.Counter)
        for l in open(f):
            r = json.loads(l)
            if r["id"] in man:
                kinds[man[r["id"]]][r["kind"]] += 1
                if r["error"]:
                    errs[man[r["id"]]][r["error"][:70]] += 1
        name = Path(f).name.replace(".jsonl", "")
        out["programs"][name] = {s: {"kinds": dict(kinds[s]), "errors": dict(errs[s].most_common(5))} for s in shapes}
        print(f"\n{name}")
        for s in shapes:
            print(f"  {s:11s} kinds {dict(kinds[s])}")
            for k, v in errs[s].most_common(4):
                print(f"      {v:4d}  {k}")
    (E / "analysis").mkdir(exist_ok=True)
    json.dump(out, open(E / "analysis" / "ordinal_breakdown.json", "w"), indent=1)
    print(f"\nwritten {E / 'analysis' / 'ordinal_breakdown.json'}")


if __name__ == "__main__":
    main()
