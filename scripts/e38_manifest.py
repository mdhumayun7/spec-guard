#!/usr/bin/env python
"""E38 manifest: natural ordinal expressions from three RefCOCO-family splits, in the OpenRef manifest format.

Selection (registered, applied to the expression text only; no prediction or label is read):
  the lower-cased expression contains an ordinal word (first to tenth, 1st to 10th) or a superlative side word
  (leftmost, rightmost, topmost, bottommost), AND a side word (left, right, top, bottom, or its -most form).
Splits: RefCOCO testA (UNC), RefCOCO val (UNC), RefCOCOg test (UMD). RefCOCO+ forbids location words and has
no rows; RefCOCO testB is excluded because it is the held-back split used once in E24.
Rows are read from the corrected-baseline files of E14 (index, ref_id, query, gt_xyxy, W, H), which follow the
same order as every archived program and record file; the COCO file name is joined from the REFER annotations
(specguard.eval.execute_refcoco.load_refcoco) with a query and box equality check.
Expected counts, fixed at registration: 147, 421 and 60 (628 rows).

  python scripts/e38_manifest.py            -> eval/sample_ids/e38_natural_ordinal.jsonl (cluster, CPU)
  python scripts/e38_manifest.py --dry-run  -> counts only, no REFER files needed
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

ORDW = re.compile(r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|1st|2nd|3rd|[4-9]th|10th"
                  r"|(left|right|top|bottom)most)\b")
SIDE = re.compile(r"\b(left|right|top|bottom)(most)?\b")
SPLITS = [  # (label, e14 file stem, REFER version, split, expected rows)
    ("refcoco_testA", "e14_modern_refcoco_test", "refcoco", "testA", 147),
    ("refcoco_val", "e14_modern_refcoco_val", "refcoco", "val", 421),
    ("refcocog_test", "e14_modern_refcocog_test", "refcocog", "test", 60),
]


def selected(q):
    q = q.lower()
    return bool(ORDW.search(q) and SIDE.search(q))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--data-root", default=os.path.expanduser("~/hpc-prog/humayun/vipergpt_store/data"))
    a = ap.parse_args()
    out = []
    for label, stem, version, split, want in SPLITS:
        rows = [json.loads(l) for l in open(REPO / f"results/phase2a_e14/{stem}.jsonl")]
        sel = [r for r in rows if selected(r["query"])]
        print(f"{label}: {len(rows)} rows, {len(sel)} selected (expected {want})")
        assert len(sel) == want, f"{label}: selection count {len(sel)} != registered {want}"
        if a.dry_run:
            continue
        from specguard.eval.execute_refcoco import load_refcoco
        gt = load_refcoco(a.data_root, version, split)
        assert len(gt) == len(rows), f"{label}: REFER has {len(gt)} rows, E14 file {len(rows)}"
        for r in sel:
            g = gt[r["index"]]
            assert g["query"] == r["query"], f"{label} {r['index']}: query differs"
            assert all(abs(u - v) < 0.02 for u, v in zip(g["gt_xyxy"], r["gt_xyxy"])), f"{label} {r['index']}: box differs"
            out.append({"id": f"{label}:{r['index']:05d}", "set": "test", "source": "e38", "category": "natural_ordinal",
                        "split": label, "index": r["index"], "ref_id": r["ref_id"],
                        "image": f"coco/train2014/{g['file']}", "width": r["W"], "height": r["H"],
                        "expression": r["query"], "bbox_num": 1, "gt": [list(r["gt_xyxy"])]})
    if a.dry_run:
        return 0
    dest = REPO / "eval/sample_ids/e38_natural_ordinal.jsonl"
    dest.write_text("".join(json.dumps(x) + "\n" for x in out))
    print(f"wrote {len(out)} rows to {dest}; sha256 {hashlib.sha256(dest.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
