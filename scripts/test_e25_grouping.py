#!/usr/bin/env python
"""E25 control C-E25(a): the grouping primitives reproduce the E17 rule baseline S3 exactly.

For every OpenRef dev ordinal sample with a parsed template, the SAM 3 noun detections of the E17
pass (results/e17/sam3_pass/dev_cands.jsonl) at the frozen tau are turned into ImagePatch-like
objects in the bottom-left origin, in detector order, as find() returns them. A reference program
written only with order_from and group_lines (the way a generated program would call them) selects
one box. It must equal the box S3 selects (scripts/ordinal_template.select after duplicate
suppression) on every sample, including samples where both return nothing. Dev only; test is not
read. Also runs unit checks on hand-built grids. Usage: python scripts/test_e25_grouping.py
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from specguard.api.grouping import group_lines, order_from  # noqa: E402
from ordinal_template import select  # noqa: E402
from e17_offline import above, nms  # noqa: E402


class P:
    """Minimal patch in the ImagePatch convention (bottom-left origin)."""
    def __init__(self, x0, y0, x1, y1, H):
        self.left, self.right = x0, x1
        self.lower, self.upper = H - y1, H - y0
        self.horizontal_center = (self.left + self.right) / 2
        self.vertical_center = (self.lower + self.upper) / 2
        self.H = H

    def box(self):
        return [self.left, self.H - self.upper, self.right, self.H - self.lower]


def reference(parsed, patches):
    """What a correct generated program does with the two primitives."""
    cl = parsed["clauses"]
    if len(cl) == 1:
        side, k, unit = cl[0]
        if unit is None:
            seq = order_from(patches, side)
            return seq[k - 1] if 1 <= k <= len(seq) else None
        lines = group_lines(patches, side)
        if not 1 <= k <= len(lines):
            return None
        within = "top" if side in ("left", "right") else "left"
        return order_from(lines[k - 1], within)[0]
    (s1, k1, _), (s2, k2, _) = cl
    if (s1 in ("left", "right")) == (s2 in ("left", "right")):
        return None
    lines = group_lines(patches, s1)
    if not 1 <= k1 <= len(lines):
        return None
    seq = order_from(lines[k1 - 1], s2)
    return seq[k2 - 1] if 1 <= k2 <= len(seq) else None


def unit_checks():
    H = 100
    # 3 rows x 4 columns, top-left origin boxes 10 wide, 10 high
    grid = [[x * 20, y * 30, x * 20 + 10, y * 30 + 10] for y in range(3) for x in range(4)]
    ps = [P(*b, H) for b in grid]
    rows = group_lines(ps, "top")
    assert len(rows) == 3 and all(len(r) == 4 for r in rows)
    assert all(p.box()[1] == 0 for p in rows[0]), "top row first"
    assert all(p.box()[1] == 60 for p in group_lines(ps, "bottom")[0]), "bottom row first"
    cols = group_lines(ps, "left")
    assert len(cols) == 4 and cols[0][0].box()[0] == 0 and group_lines(ps, "right")[0][0].box()[0] == 60
    assert order_from(rows[0], "left")[2].box() == [40, 0, 50, 10]
    assert order_from(cols[1], "top")[0].box() == [20, 0, 30, 10]
    assert order_from(cols[1], "bottom")[0].box() == [20, 60, 30, 70]
    dup = ps + [P(0, 0, 10, 10, H)]
    assert len(order_from(dup, "left")) == 12, "duplicate merged"
    assert group_lines([], "top") == [] and order_from([], "left") == []
    try:
        order_from(ps, "middle")
        raise AssertionError("bad side accepted")
    except ValueError:
        pass
    return 9


def main():
    sel = json.load(open(REPO / "results/e17/selection.json"))
    tau, alpha, thr = sel["tau"], sel["alpha"], sel["nms"]
    from specguard.api import grouping
    assert (grouping.ALPHA, grouping.DUP_IOU) == (alpha, thr), "primitive settings differ from E17 selection"
    n_unit = unit_checks()
    n = agree = both_none = 0
    by_clauses = {1: [0, 0], 2: [0, 0]}
    bad = []
    for line in open(REPO / "results/e17/sam3_pass/dev_cands.jsonl"):
        c = json.loads(line)
        if c["category"] != "ordinal" or not c.get("template"):
            continue
        H = c["H"]
        boxes = above(c["noun"], tau)                      # detector order, as find() returns them
        s3 = select(c["template"], nms(boxes, thr), alpha)
        ref = reference(c["template"], [P(*b, H) for b in boxes])
        ok = (s3 is None and ref is None) or (s3 is not None and ref is not None
                                              and all(abs(u - v) < 1e-6 for u, v in zip(s3, ref.box())))
        n += 1
        agree += ok
        both_none += s3 is None and ref is None
        by_clauses[len(c["template"]["clauses"])][0] += 1
        by_clauses[len(c["template"]["clauses"])][1] += ok
        if not ok and len(bad) < 5:
            bad.append((c["id"], s3, ref.box() if ref else None))
    print(f"unit checks passed: {n_unit}")
    print(f"dev ordinal samples: {n}; reference program equals S3 on {agree} "
          f"(both empty on {both_none}); one-clause {by_clauses[1][1]}/{by_clauses[1][0]}, "
          f"two-clause {by_clauses[2][1]}/{by_clauses[2][0]}")
    for b in bad:
        print("  mismatch", b)
    assert agree == n, "C-E25(a) failed"
    print("C-E25(a) passed")


if __name__ == "__main__":
    main()
