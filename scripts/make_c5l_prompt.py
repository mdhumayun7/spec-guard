#!/usr/bin/env python
"""Build prompts/api_depth_desc_c5l.prompt (C5-L) from the C5 prompt.

Exactly one paragraph changes: the return-type contract, which in C5 forbids a list.
One multi-target example is added directly after it. No ordinal example is added,
by design (E17): an ordinal example would hand the program the rule that S3 encodes.
Everything else is byte-identical to C5; the script asserts this.
"""
import difflib, hashlib, sys
from pathlib import Path

SRC = Path("prompts/api_depth_desc.prompt")
DST = Path("prompts/api_depth_desc_c5l.prompt")

OLD = (
    "This is a VISUAL GROUNDING task. The function must return the single\n"
    "ImagePatch that the query refers to. It must NOT return a string, a bool, or a list.\n"
    "Resolve every spatial relation in the query; do not drop it.\n"
)
NEW = (
    "This is a VISUAL GROUNDING task. The query may refer to one object or to several\n"
    "objects. If it refers to one object, return that single ImagePatch. If it refers to\n"
    "several, return a List[ImagePatch] containing every referred object. It must NOT\n"
    "return a string or a bool. Resolve every spatial relation in the query; do not drop it.\n"
    "\n"
    ">>> # Query: the white cars parked along the road\n"
    ">>> def execute_command(image) -> List[ImagePatch]:\n"
    ">>>     image_patch = ImagePatch(image)\n"
    ">>>     car_patches = image_patch.find(\"white car\")\n"
    ">>>     return car_patches\n"
)


def build(src_text):
    if src_text.count(OLD) != 1:
        sys.exit(f"[FATAL] C5 return-type paragraph found {src_text.count(OLD)} times, expected 1")
    out = src_text.replace(OLD, NEW)
    # Byte-identity of everything outside the replaced block.
    i = src_text.index(OLD)
    assert out[:i] == src_text[:i]
    assert out[i + len(NEW):] == src_text[i + len(OLD):]
    assert "INSERT_QUERY_HERE" in out and "ordinal" not in out.lower()
    return out


def main():
    src = SRC.read_text(encoding="utf-8")
    out = build(src)
    DST.write_text(out, encoding="utf-8")
    diff = list(difflib.unified_diff(src.splitlines(), out.splitlines(),
                                     "api_depth_desc.prompt", "api_depth_desc_c5l.prompt", lineterm="", n=1))
    print("\n".join(diff))
    for p in (SRC, DST):
        print(f"{hashlib.sha256(p.read_bytes()).hexdigest()[:12]}  {len(p.read_text().splitlines())} lines  {p}")


if __name__ == "__main__":
    main()
