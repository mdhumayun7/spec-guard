"""Line-grouping primitives for ordinal composition (E25).

E19 found that generated programs fail on two-clause ordinal expressions ("from top {first} row
from left {third} chair") because they build rows and columns wrongly: they compare edges, slice
by count, or sort against the bottom-left origin (taxonomy codes G, N and D). These two functions
move that geometry into the API. They implement the grouping of the E17 rule baseline S3
(scripts/ordinal_template.py) with the settings chosen on OpenRef dev in E17
(results/e17/selection.json: alpha 0.3, duplicate suppression at IoU 0.5); nothing is tuned for
E25.

ImagePatch coordinates use a bottom-left origin (larger vertical_center is higher). Both
functions hide that convention: sides are named as a reader names them.

Exposed to generated programs only when the executor is run with the E25 primitives enabled
(scripts/openref_execute.py --primitives grouping); every earlier run is unchanged.
"""
from __future__ import annotations

ALPHA = 0.3      # E17 selection (S3): a new line starts when the centre gap exceeds ALPHA x median extent
DUP_IOU = 0.5    # E17 selection (S3): near-duplicate detections suppressed at this IoU

_SIDES = ("left", "right", "top", "bottom")


def _iou(a, b):
    ix = max(0.0, min(a.right, b.right) - max(a.left, b.left))
    iy = max(0.0, min(a.upper, b.upper) - max(a.lower, b.lower))
    inter = ix * iy
    ua = (a.right - a.left) * (a.upper - a.lower) + (b.right - b.left) * (b.upper - b.lower) - inter
    return inter / ua if ua > 0 else 0.0


def _dedup(patches):
    """Greedy duplicate suppression in input order (find() returns detections best first)."""
    keep = []
    for p in patches:
        if all(_iou(p, k) < DUP_IOU for k in keep):
            keep.append(p)
    return keep


def _side(side):
    s = str(side).strip().lower()
    if s not in _SIDES:
        raise ValueError(f"side must be one of {_SIDES}, got {side!r}")
    return s


def order_from(patches, side):
    """Return the patches ordered starting from `side`: "left", "right", "top" or "bottom".
    order_from(cars, "left")[0] is the leftmost car; order_from(cars, "top")[2] is the third
    from the top. Near-duplicate detections are merged first."""
    s = _side(side)
    ps = _dedup(list(patches))
    if s in ("left", "right"):
        return sorted(ps, key=lambda p: p.horizontal_center, reverse=(s == "right"))
    return sorted(ps, key=lambda p: p.vertical_center, reverse=(s == "top"))


def group_lines(patches, from_side):
    """Group the patches into lines and return the lines numbered from `from_side`.
    from_side "top" or "bottom" gives ROWS (first element = top or bottom row);
    from_side "left" or "right" gives COLUMNS (first element = leftmost or rightmost column).
    Each line is a list of patches. Near-duplicate detections are merged first.
    A new line starts where the gap between neighbouring centres exceeds 0.3 times the median
    patch extent along that axis."""
    s = _side(from_side)
    ps = _dedup(list(patches))
    if not ps:
        return []
    if s in ("left", "right"):
        centre = lambda p: p.horizontal_center
        extent = lambda p: p.right - p.left
    else:
        # bottom-left origin: smaller vertical_center is lower, i.e. further from the top
        centre = lambda p: -p.vertical_center
        extent = lambda p: p.upper - p.lower
    order = sorted(ps, key=centre)
    ext = sorted(extent(p) for p in ps)
    med = ext[len(ext) // 2] or 1.0
    lines, cur = [], [order[0]]
    for p in order[1:]:
        if centre(p) - centre(cur[-1]) > ALPHA * med:
            lines.append(cur)
            cur = [p]
        else:
            cur.append(p)
    lines.append(cur)
    if s in ("right", "bottom"):
        lines.reverse()
    return lines
