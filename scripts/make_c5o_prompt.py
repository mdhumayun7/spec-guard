#!/usr/bin/env python
"""Build prompts/api_depth_desc_c5o.prompt (C5-O, E19) from the C5-L prompt.

Two worked examples are inserted inside the Examples section, directly after the existing
"cup behind the bottle" example: one one-clause ordinal and one two-clause ordinal (group
detections into rows by vertical centre, sort, index). Same ">>> " style as C5's own examples,
which never produced doctest markers (E17 amendment 4). Uses only API already in the prompt;
no new primitive and no pixel read (row gap from box extents, not .height). Objects and
wording are hand-written, not taken from the test set. Everything else is byte-identical
to C5-L; the script asserts this.
"""
import difflib, hashlib, sys
from pathlib import Path

SRC = Path("prompts/api_depth_desc_c5l.prompt")
DST = Path("prompts/api_depth_desc_c5o.prompt")

ANCHOR = ">>>     return behind[0] if behind else cup_patches[0]\n"
ADD = (
    "\n"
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


# The cup example appears twice in the prompt; the first occurrence is the one directly
# followed by the "functions are also available" paragraph, inside the Examples section.
CONTEXT = ANCHOR + "\nThe following functions are also available."


def build(src_text):
    if src_text.count(CONTEXT) != 1:
        sys.exit(f"[FATAL] anchor in context found {src_text.count(CONTEXT)} times, expected 1")
    i = src_text.index(CONTEXT) + len(ANCHOR)
    out = src_text[:i] + ADD + src_text[i:]
    assert out[:i] == src_text[:i] and out[i + len(ADD):] == src_text[i:]
    assert out.index("Examples:") < out.index("from left {second} bottle") < out.index("Query: INSERT_QUERY_HERE")
    return out


def main():
    src = SRC.read_text(encoding="utf-8")
    out = build(src)
    DST.write_text(out, encoding="utf-8")
    diff = difflib.unified_diff(src.splitlines(), out.splitlines(),
                                "api_depth_desc_c5l.prompt", "api_depth_desc_c5o.prompt", lineterm="", n=1)
    print("\n".join(diff))
    for p in (SRC, DST):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()[:12]}  {len(p.read_text().splitlines())} lines  {p}")


if __name__ == "__main__":
    main()
