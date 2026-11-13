"""Parser for OpenRef ordinal templates, used by E17 system S3 (rule baseline).

Dev templates inspected so far have one or two clauses, each "from <side> {<ordinal>}",
optionally followed by "row" or "column", and end with the object noun:
  "from left {fourth} person"
  "from top {first} row from left {ninth} person"
  "from left {fifth} column from top {first} person"
parse() returns {"noun": str, "clauses": [(side, k, unit), ...]} with k 1-based and unit in
{"row", "column", None}, or None when the text does not fit the grammar.
"""
import re

_UNITS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth",
          "ninth", "tenth", "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth",
          "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth"]
ORD = {w: i + 1 for i, w in enumerate(_UNITS)}
ORD.update({"twenty-first": 21, "twenty-second": 22, "twenty-third": 23, "twenty-fourth": 24,
            "twenty-fifth": 25, "thirtieth": 30})
# Spellings found in OpenRef templates on dev ("{nineth}", "{eight}"), and cardinal forms.
ORD.update({"nineth": 9, "twelveth": 12, "fiveth": 5})
ORD.update({w: i + 1 for i, w in enumerate(
    ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
     "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
     "eighteen", "nineteen", "twenty"])})

CLAUSE = re.compile(r"from\s+(left|right|top|bottom)\s*\{\s*([a-z0-9\-]+)\s*\}\s*(row|column)?",
                    re.IGNORECASE)


def ordinal_value(tok):
    t = tok.lower().strip()
    if t in ORD:
        return ORD[t]
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)?", t)
    return int(m.group(1)) if m else None


def parse(expr):
    s = " ".join(expr.strip().split())
    pos, clauses = 0, []
    for m in CLAUSE.finditer(s):
        if s[pos:m.start()].strip():
            return None              # unexpected text between clauses
        k = ordinal_value(m.group(2))
        if k is None:
            return None
        unit = m.group(3).lower() if m.group(3) else None
        clauses.append((m.group(1).lower(), k, unit))
        pos = m.end()
    noun = s[pos:].strip(" .,")
    if not clauses or not noun or len(clauses) > 2:
        return None
    return {"noun": noun, "clauses": clauses}


def _centre(b, axis):
    return (b[0] + b[2]) / 2 if axis == "x" else (b[1] + b[3]) / 2


def _size(b, axis):
    return (b[2] - b[0]) if axis == "x" else (b[3] - b[1])


def group_lines(boxes, axis, alpha):
    """Cluster boxes into lines along `axis` ("y" gives rows, "x" gives columns).
    A new line starts when the gap between consecutive centres exceeds alpha times the
    median box extent along that axis. Lines are returned in increasing coordinate."""
    if not boxes:
        return []
    order = sorted(boxes, key=lambda b: _centre(b, axis))
    ext = sorted(_size(b, axis) for b in boxes)
    med = ext[len(ext) // 2] or 1.0
    lines, cur = [], [order[0]]
    for b in order[1:]:
        if _centre(b, axis) - _centre(cur[-1], axis) > alpha * med:
            lines.append(cur); cur = [b]
        else:
            cur.append(b)
    lines.append(cur)
    return lines


def _pick(seq, side, k):
    """seq is ordered in increasing coordinate; side left/top counts from the start."""
    if k < 1 or k > len(seq):
        return None
    return seq[k - 1] if side in ("left", "top") else seq[-k]


AXIS = {"left": "x", "right": "x", "top": "y", "bottom": "y"}


def select(parsed, boxes, alpha):
    """boxes: [x0, y0, x1, y1] top-left origin. Returns one box or None."""
    cl = parsed["clauses"]
    if len(cl) == 1:
        side, k, unit = cl[0]
        ax = AXIS[side]
        if unit is None:
            seq = sorted(boxes, key=lambda b: _centre(b, ax))
            return _pick(seq, side, k)
        # "from left {k} column <noun>" alone: the k-th column; ambiguous inside it,
        # so take its member nearest the column's top (rows) or left (columns).
        lines = group_lines(boxes, ax, alpha)
        line = _pick(lines, side, k)
        if line is None:
            return None
        other = "y" if ax == "x" else "x"
        return sorted(line, key=lambda b: _centre(b, other))[0]
    (s1, k1, u1), (s2, k2, u2) = cl
    ax1, ax2 = AXIS[s1], AXIS[s2]
    if ax1 == ax2:
        return None
    # The first clause names a line (row if it counts along y, column if along x).
    lines = group_lines(boxes, ax1, alpha)
    line = _pick(lines, s1, k1)
    if line is None:
        return None
    seq = sorted(line, key=lambda b: _centre(b, ax2))
    return _pick(seq, s2, k2)
