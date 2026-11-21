#!/usr/bin/env python
"""E28: manifests for the router evaluation.

test: every OpenRef test sample of the E17 manifest (1,681, template phrasing, ids unchanged) plus
      the E27 paraphrase rows P1 to P4 (768, ids "<orig>#P<k>"). 2,449 rows.
dev:  the E25 dev rows (first 50 per category of the E17 dev manifest, as openref_codegen.py
      --limit-per-cat 50 selects them; 150) plus the E27 dev paraphrase rows P1 to P4 (160). 310 rows.
Every row is copied unchanged from its source manifest; "source" records which.
Usage: python scripts/e28_manifest.py
"""
import collections
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
S = REPO / "eval/sample_ids"


def first_per_cat(rows, n):
    seen, keep = collections.Counter(), []
    for r in rows:
        if seen[r["category"]] < n:
            keep.append(r); seen[r["category"]] += 1
    return keep


def main():
    for set_ in ("dev", "test"):
        e17 = [json.loads(l) for l in open(S / f"openref_e17_{set_}.jsonl")]
        if set_ == "dev":
            e17 = first_per_cat(e17, 50)
        e27 = [json.loads(l) for l in open(S / f"openref_e27_{set_}.jsonl")]
        rows = [{**r, "source": "e17"} for r in e17] + [{**r, "source": "e27"} for r in e27 if r["variant"] != "P0"]
        ids = [r["id"] for r in rows]
        assert len(ids) == len(set(ids))
        dest = S / f"openref_e28_{set_}.jsonl"
        dest.write_text("".join(json.dumps(r) + "\n" for r in rows))
        c = collections.Counter((r["source"], r["category"]) for r in rows)
        print(f"{set_}: {len(rows)} rows {dict(c)} -> {dest.relative_to(REPO)} "
              f"sha256 {hashlib.sha256(dest.read_bytes()).hexdigest()[:12]}")


if __name__ == "__main__":
    main()
