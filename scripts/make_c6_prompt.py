#!/usr/bin/env python
"""E36: build C6 = C5 with the whole-image fallback idiom removed from its worked examples.

C5 (prompts/api_depth_desc.prompt) contains nine example lines of the form
    if not <name>: return image_patch
which teach a program to return the whole image when find() returns nothing. C1, the released
specification, contains none. C6 deletes exactly those nine lines and changes nothing else; the
script asserts both. Output: prompts/api_depth_desc_nofb.prompt.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "prompts/api_depth_desc.prompt"
DST = REPO / "prompts/api_depth_desc_nofb.prompt"
IDIOM = re.compile(r"^\s*>>>\s+if not \w+: return image_patch\s*$")

src = SRC.read_text().split("\n")
keep = [l for l in src if not IDIOM.match(l)]
removed = [l for l in src if IDIOM.match(l)]
assert len(removed) == 9, f"expected 9 idiom lines, found {len(removed)}"
assert len(src) - len(keep) == 9
assert "return image_patch\n" not in "\n".join(keep).replace("return image_patch.", ""), "idiom left behind"
assert sum("return image_patch" == l.strip().split(":")[-1].strip() for l in keep) == 0
DST.write_text("\n".join(keep))
print(f"C6 written: {DST.relative_to(REPO)}; {len(removed)} lines removed; "
      f"{SRC.stat().st_size} -> {DST.stat().st_size} bytes")
sys.exit(0)
