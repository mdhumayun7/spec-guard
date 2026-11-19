#!/usr/bin/env python
"""E19 second coding, step 1: a blind coding package for an independent second coder.

Reads only the sample files results/e19/taxonomy/{7B,DS}_sample.txt (never the *_codes.tsv files),
pools the 80 programs, shuffles them with random.Random(19) and numbers them 1 to 80 without the
generator name. Writes, in results/e19/second_coder/:
  reading.txt      the 80 programs in shuffled order (expression, parse, error field, program)
  sheet.tsv        item, code, also, note: code and also are left empty for the coder
  definitions.txt  the registered code definitions, copied from docs/experiments.md (E19)
  key.json         item -> generator and sample id; contains no codes
Refuses to overwrite an existing package. Usage: python scripts/e19_second_coder_sheet.py
"""
import json
import random
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TAX = REPO / "results/e19/taxonomy"
OUT = REPO / "results/e19/second_coder"


def blocks(path):
    text = path.read_text()
    parts = re.split(r"^===== (\d+)/(\d+)\s+(\S+)\s*$", text, flags=re.M)
    out = []
    for k in range(1, len(parts), 4):
        out.append({"sid": parts[k + 2], "body": parts[k + 3].strip("\n")})
    return out


def definitions():
    lines = (REPO / "docs/experiments.md").read_text().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("Error taxonomy, registered before test results"))
    end = next(i for i in range(start, len(lines)) if lines[i].lstrip().startswith("P  logic correct"))
    return "\n".join(lines[start:end + 1])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert not any(OUT.iterdir()), f"{OUT} is not empty; package not overwritten"
    items = []
    for gen in ("7B", "DS"):
        b = blocks(TAX / f"{gen}_sample.txt")
        assert len(b) == 40, (gen, len(b))
        items += [dict(x, gen=gen) for x in b]
    random.Random(19).shuffle(items)
    key, read, sheet = {}, [], ["item\tcode\talso\tnote"]
    for n, it in enumerate(items, 1):
        key[n] = {"generator": it["gen"], "sample_id": it["sid"]}
        read.append(f"===== ITEM {n} of {len(items)}\n{it['body']}\n")
        sheet.append(f"{n}\t\t\t")
    defs = definitions()
    instr = ("\n\nInstructions\n- Read each item's program against its expression. Give the FIRST applicable code in the\n"
             "  order E, N, A, G, D, B, P in the 'code' column.\n- In 'also', list every other applicable code, "
             "comma separated (E19 amendment 3); leave empty if none.\n- Use the error field; do not run programs "
             "or look at any other file.\n- Do not open results/e19/taxonomy/*_codes.tsv or key.json until coding "
             "is complete.\n")
    (OUT / "reading.txt").write_text("\n".join(read))
    (OUT / "sheet.tsv").write_text("\n".join(sheet) + "\n")
    (OUT / "definitions.txt").write_text(defs + instr)
    json.dump(key, open(OUT / "key.json", "w"), indent=1)
    print(f"package written: {len(items)} items; generators {sum(v['generator'] == '7B' for v in key.values())} "
          f"7B and {sum(v['generator'] == 'DS' for v in key.values())} DS")


if __name__ == "__main__":
    main()
