#!/usr/bin/env python
"""Build prompts/api_depth_desc_c5g.prompt (C5-G, E25) from the C5-O prompt (E19).

Two changes, nothing else (the script asserts this):
1. The two ordinal worked examples of C5-O are rewritten to call the E25 primitives
   (order_from for the one-clause example, group_lines then order_from for the two-clause
   example). Same queries, same objects, same indices; the hand-written row-building loop is
   replaced by one call.
2. The two primitives are documented in the "The following functions are also available"
   section, directly before "More examples:", in the style of the depth functions. The
   group_lines docstring shows a column call, so the documented semantics cover rows and
   columns. Objects and wording are hand-written, not taken from test.
The executor exposes the primitives only with scripts/openref_execute.py --primitives grouping.
Usage: python scripts/make_c5g_prompt.py
"""
import difflib
import hashlib
import sys
from pathlib import Path

SRC = Path("prompts/api_depth_desc_c5o.prompt")
DST = Path("prompts/api_depth_desc_c5g.prompt")

OLD_EX = (
    ">>> # Query: from left {second} bottle\n"
    ">>> def execute_command(image) -> ImagePatch:\n"
    ">>>     image_patch = ImagePatch(image)\n"
    ">>>     bottles = image_patch.find(\"bottle\")\n"
    ">>>     if not bottles: return image_patch\n"
    ">>>     bottles.sort(key=lambda p: p.horizontal_center)\n"
    ">>>     return bottles[min(1, len(bottles) - 1)]\n"
    "\n"
    ">>> # Query: from top {first} row from left {third} chair\n"
    ">>> def execute_command(image) -> ImagePatch:\n"
    ">>>     image_patch = ImagePatch(image)\n"
    ">>>     chairs = image_patch.find(\"chair\")\n"
    ">>>     if not chairs: return image_patch\n"
    ">>>     # group into rows from the top: a new row starts at a large vertical gap\n"
    ">>>     chairs.sort(key=lambda p: -p.vertical_center)\n"
    ">>>     gap = 0.5 * sum(p.upper - p.lower for p in chairs) / len(chairs)\n"
    ">>>     rows, row = [], [chairs[0]]\n"
    ">>>     for p in chairs[1:]:\n"
    ">>>         if row[-1].vertical_center - p.vertical_center > gap:\n"
    ">>>             rows.append(row)\n"
    ">>>             row = [p]\n"
    ">>>         else:\n"
    ">>>             row.append(p)\n"
    ">>>     rows.append(row)\n"
    ">>>     top_row = sorted(rows[0], key=lambda p: p.horizontal_center)\n"
    ">>>     return top_row[min(2, len(top_row) - 1)]\n"
)
NEW_EX = (
    ">>> # Query: from left {second} bottle\n"
    ">>> def execute_command(image) -> ImagePatch:\n"
    ">>>     image_patch = ImagePatch(image)\n"
    ">>>     bottles = image_patch.find(\"bottle\")\n"
    ">>>     if not bottles: return image_patch\n"
    ">>>     ordered = order_from(bottles, \"left\")\n"
    ">>>     return ordered[min(1, len(ordered) - 1)]\n"
    "\n"
    ">>> # Query: from top {first} row from left {third} chair\n"
    ">>> def execute_command(image) -> ImagePatch:\n"
    ">>>     image_patch = ImagePatch(image)\n"
    ">>>     chairs = image_patch.find(\"chair\")\n"
    ">>>     if not chairs: return image_patch\n"
    ">>>     rows = group_lines(chairs, \"top\")\n"
    ">>>     row = order_from(rows[min(0, len(rows) - 1)], \"left\")\n"
    ">>>     return row[min(2, len(row) - 1)]\n"
)
DOC_ANCHOR = "\nMore examples:\n"
DOC = (
    "\n"
    "def order_from(patches: List[ImagePatch], side: str) -> List[ImagePatch]:\n"
    "    \"\"\"Returns the patches ordered starting from side: \"left\", \"right\", \"top\" or \"bottom\".\n"
    "    Use it for ordinal words. order_from(cups, \"left\")[0] is the leftmost cup;\n"
    "    order_from(cups, \"top\")[2] is the third cup from the top.\"\"\"\n"
    "\n"
    "def group_lines(patches: List[ImagePatch], from_side: str) -> List[List[ImagePatch]]:\n"
    "    \"\"\"Groups the patches into ROWS (from_side \"top\" or \"bottom\") or COLUMNS (from_side\n"
    "    \"left\" or \"right\") and returns the lines numbered from that side. Use it when the query\n"
    "    names a row or a column; then order the patches inside the chosen line with order_from.\n"
    "    Examples\n"
    "    --------\n"
    "    >>> # Query: from right {second} column from bottom {first} bottle\n"
    "    >>> #     columns = group_lines(bottles, \"right\")\n"
    "    >>> #     column = order_from(columns[min(1, len(columns) - 1)], \"bottom\")\n"
    "    >>> #     return column[0]\n"
    "    \"\"\"\n"
)


def build(src):
    if src.count(OLD_EX) != 1:
        sys.exit(f"[FATAL] C5-O ordinal examples found {src.count(OLD_EX)} times, expected 1")
    if src.count(DOC_ANCHOR) != 1:
        sys.exit(f"[FATAL] '{DOC_ANCHOR.strip()}' found {src.count(DOC_ANCHOR)} times, expected 1")
    out = src.replace(OLD_EX, NEW_EX)
    i = out.index(DOC_ANCHOR)
    out = out[:i] + DOC + out[i:]
    # nothing else changed: undo both edits and compare
    assert out.replace(DOC, "", 1).replace(NEW_EX, OLD_EX) == src
    assert out.index("Examples:") < out.index("order_from(bottles") < out.index("def order_from(") \
        < out.index("More examples:") < out.index("Query: INSERT_QUERY_HERE")
    return out


def main():
    src = SRC.read_text(encoding="utf-8")
    out = build(src)
    DST.write_text(out, encoding="utf-8")
    diff = difflib.unified_diff(src.splitlines(), out.splitlines(),
                                SRC.name, DST.name, lineterm="", n=0)
    print("\n".join(diff))
    for p in (SRC, DST):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()[:12]}  {len(p.read_text().splitlines())} lines  {p}")


if __name__ == "__main__":
    main()
