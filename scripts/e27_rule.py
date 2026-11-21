#!/usr/bin/env python
"""E27 rule baselines on the paraphrase manifest, offline (no GPU).

s3   The E17 rule S3, unchanged: the E17 parser reads the expression; if it cannot, the prediction
     is empty. Detections are the archived SAM 3 noun candidates of the original sample
     (results/e17/sam3_pass/<set>_cands.jsonl) at the E17 tau, alpha and duplicate threshold.
s3n  S3 after the LLM normaliser (scripts/e27_normalise.py): the E17 parser reads the normalised
     line. The archived candidates were computed for the template noun, so a normalised line whose
     noun differs from it is scored as an empty prediction and counted as "noun_changed".
     Amendment 1 (before the freeze): when the E17 parser cannot read a normalised line, the
     clauses are read in either order. A line with exactly two "from <side> {<ordinal>}" clauses,
     one naming a row or column, is rewritten with that clause first and parsed again (status
     "reordered"). On dev the normaliser often kept the order of the paraphrase
     ("from top {third} peach from left {second} column") with correct sides, indices and units.
Output: results/e27/<mode>/<stem>_preds.jsonl, one record per manifest row.
Usage: python scripts/e27_rule.py s3 --manifest eval/sample_ids/openref_e27_test.jsonl
       python scripts/e27_rule.py s3n --manifest eval/sample_ids/openref_e27_test.jsonl
"""
import argparse
import collections
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ordinal_template import CLAUSE, parse, select  # noqa: E402
from e17_offline import above, nms  # noqa: E402


def read_normalised(text):
    """Amendment 1: the E17 parser, then the same clauses in either order. Returns (parsed, status)."""
    t = parse(text)
    if t is not None:
        return t, "parsed"
    cl = list(CLAUSE.finditer(text))
    if len(cl) != 2:
        return None, "unparsed"
    noun = text
    for m in cl:
        noun = noun.replace(m.group(0), " ")
    noun = " ".join(noun.split()).strip(" .,")
    unit = [m for m in cl if m.group(3)]
    if len(unit) != 1 or not noun:
        return None, "unparsed"
    member = cl[1] if unit[0] is cl[0] else cl[0]
    t = parse(f"{unit[0].group(0).strip()} {member.group(0).strip()} {noun}")
    return (t, "reordered") if t is not None else (None, "unparsed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["s3", "s3n"])
    ap.add_argument("--manifest", required=True)
    a = ap.parse_args()
    sel = json.load(open(REPO / "results/e17/selection.json"))
    tau, alpha, thr = sel["tau"], sel["alpha"], sel["nms"]
    rows = [json.loads(l) for l in open(a.manifest)]
    set_ = rows[0]["set"]
    assert all(r["set"] == set_ for r in rows)
    cands = {c["id"]: c for c in map(json.loads, open(REPO / f"results/e17/sam3_pass/{set_}_cands.jsonl"))}
    stem = Path(a.manifest).stem.replace("openref_", "")
    text = {r["id"]: r["expression"] for r in rows}
    if a.mode == "s3n":
        norm = {x["id"]: x["normalised"] for x in map(json.loads, open(REPO / f"results/e27/s3n/{stem}_normalised.jsonl"))}
        assert set(norm) == set(text), "normaliser output does not cover the manifest"
        text = norm
    out_dir = REPO / f"results/e27/{a.mode}"
    out_dir.mkdir(parents=True, exist_ok=True)
    stats = collections.Counter()
    with open(out_dir / f"{stem}_preds.jsonl", "w") as fh:
        for r in rows:
            if a.mode == "s3":
                t, how = parse(text[r["id"]]), "parsed"
            else:
                t, how = read_normalised(text[r["id"]])
            c = cands[r["orig_id"]]
            if t is None:
                status, boxes = "unparsed", []
            elif t["noun"] != r["template"]["noun"]:
                status, boxes = "noun_changed", []
            else:
                b = select(t, nms(above(c["noun"], tau), thr), alpha)
                status, boxes = ("selected", [b]) if b is not None else ("no_selection", [])
                if how == "reordered":
                    status += " (reordered)"
            stats[(r["variant"], status)] += 1
            fh.write(json.dumps({"id": r["id"], "orig_id": r["orig_id"], "variant": r["variant"],
                                 "category": "ordinal", "status": status, "boxes": boxes}) + "\n")
    meta = {"mode": a.mode, "manifest": Path(a.manifest).name, "tau": tau, "alpha": alpha, "nms": thr,
            "status": {f"{v} {s}": n for (v, s), n in sorted(stats.items())}}
    json.dump(meta, open(out_dir / f"{stem}_preds_meta.json", "w"), indent=1)
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
