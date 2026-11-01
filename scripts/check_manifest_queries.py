#!/usr/bin/env python3
"""Control for D32: does csv parsing of the file-order manifests reproduce
the query text in the archived E7 records exactly, on every row?

The Qwen3-VL baseline originally read the manifests with a plain
split("\t"), which left CSV quoting in the query string and so in the
prompt sent to the model. This script compares both parsings against the
archived E7 B0 records, row by row, and reports every row on which each
parsing differs. It also confirms the index sequence and reports the
ref_id column, which later stages need for cluster-level statistics.

Usage:
  python scripts/check_manifest_queries.py
"""
import csv
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
E7 = REPO / "results" / "phase2a_e7" / "records"

SETS = [
    ("refcoco",  "eval/sample_ids/refcoco_testA_full_fileorder.tsv",  "e7_modern_b0_refcoco"),
    ("refcocop", "eval/sample_ids/refcocop_testA_full_fileorder.tsv", "e7_modern_b0_refcocop"),
    ("refcocog", "eval/sample_ids/refcocog_test_full_fileorder.tsv",  "e7_modern_b0_refcocog"),
]


def main():
    grand_old = grand_new = 0
    for ds, manifest, tag in SETS:
        mpath = REPO / manifest
        with open(mpath, newline="") as fh:
            rows_new = list(csv.reader(fh, delimiter="\t"))
        header, rows_new = rows_new[0], rows_new[1:]
        with open(mpath) as fh:
            rows_old = [l.rstrip("\n").split("\t") for l in fh][1:]

        e7 = [json.loads(l) for l in open(E7 / f"{tag}_records.jsonl")]
        e7q = {int(r["index"]): r["query"] for r in e7}

        print(f"\n=== {ds}")
        print(f"  manifest header: {header}")
        print(f"  manifest rows: {len(rows_new)}   e7 records: {len(e7)}")
        if len(rows_new) != len(e7):
            print("  WARNING: row count differs from E7 record count")
        if len(rows_old) != len(rows_new):
            print(f"  WARNING: old parsing yields {len(rows_old)} rows, csv yields {len(rows_new)}")

        bad_old, bad_new = [], []
        for ro, rn in zip(rows_old, rows_new):
            idx = int(rn[0])
            ref = e7q.get(idx)
            if ref is None:
                print(f"  WARNING: index {idx} absent from E7 records")
                continue
            if ro[2] != ref:
                bad_old.append((idx, ro[2], ref))
            if rn[2] != ref:
                bad_new.append((idx, rn[2], ref))

        print(f"  split('\\t') parsing : {len(bad_old)} rows differ from E7")
        print(f"  csv.reader parsing : {len(bad_new)} rows differ from E7")
        for idx, got, ref in bad_old[:6]:
            print(f"    [old] index {idx}\n      manifest: {got!r}\n      e7      : {ref!r}")
        for idx, got, ref in bad_new[:6]:
            print(f"    [csv] index {idx}\n      manifest: {got!r}\n      e7      : {ref!r}")
        grand_old += len(bad_old)
        grand_new += len(bad_new)

    print(f"\nTOTAL: split parsing differs on {grand_old} rows, "
          f"csv parsing differs on {grand_new} rows")
    print("csv parsing must differ on 0 rows for the targeted re-run to be valid")


if __name__ == "__main__":
    main()
