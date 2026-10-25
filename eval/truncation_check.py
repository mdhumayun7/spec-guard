"""Token-limit check for archived programs. Login node, no GPU.

For each programs file: how many programs reach the D19 threshold, how many
parse failures fall among them, and (with a records file) accuracy split by
that flag.

Usage:
  python eval/truncation_check.py <tokenizer id> <out.json> <programs.jsonl>:<records.jsonl> ...
"""
import json
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
from transformers import AutoTokenizer  # noqa: E402

LIMIT = 315  # D19 threshold (max_new_tokens 320)


def correct(rec):
    return rec["iou"] is not None and rec["iou"] >= 0.5


tok = AutoTokenizer.from_pretrained(sys.argv[1], trust_remote_code=True)
out = {"tokenizer": sys.argv[1], "limit": LIMIT, "cells": {}}
for arg in sys.argv[3:]:
    prog, _, rec = arg.partition(":")
    with open(prog) as fh:
        rows = [json.loads(line) for line in fh]
    flags = [len(tok(r["program"], add_special_tokens=False)["input_ids"]) >= LIMIT
             for r in rows]
    cell = {"n": len(rows), "at_limit": sum(flags),
            "parse_fail": sum(not r["parses"] for r in rows),
            "parse_fail_at_limit": sum((not r["parses"]) and f for r, f in zip(rows, flags))}
    if rec:
        with open(rec) as fh:
            recs = {x["index"]: x for x in (json.loads(line) for line in fh)}
        assert len(recs) == len(rows)
        for i, r in enumerate(rows):
            assert recs[i]["query"] == r["query"], i
        cell["acc_all"] = round(100 * sum(correct(x) for x in recs.values()) / len(rows), 2)
        for name, want in (("acc_at_limit", True), ("acc_below_limit", False)):
            idx = [i for i, f in enumerate(flags) if f == want]
            cell[name] = (round(100 * sum(correct(recs[i]) for i in idx) / len(idx), 2)
                          if idx else None)
    out["cells"][os.path.basename(prog)] = cell
    print(os.path.basename(prog), cell)

with open(sys.argv[2], "w") as fh:
    json.dump(out, fh, indent=2)
print("written", sys.argv[2])
