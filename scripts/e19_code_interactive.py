#!/usr/bin/env python
"""E19 second coding, interactive: shows one item at a time from the blind package and records codes.

Reads results/e19/second_coder/{definitions.txt,reading.txt,sheet.tsv}; never reads key.json or the
*_codes.tsv files. Saves sheet.tsv after every item, so coding can stop and resume. Commands at the
prompt: a code letter (E N A G D B P), 'd' to show the definitions again, 'b' to go back one item,
'q' to save and quit. Usage: python scripts/e19_code_interactive.py
"""
import csv
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SC = REPO / "results/e19/second_coder"
CODES = "ENAGDBP"


def load_items():
    parts = re.split(r"^===== ITEM (\d+) of \d+\s*$", (SC / "reading.txt").read_text(), flags=re.M)
    return {int(parts[k]): parts[k + 1].strip("\n") for k in range(1, len(parts), 2)}


def load_sheet():
    with open(SC / "sheet.tsv") as f:
        return {int(r["item"]): r for r in csv.DictReader(f, delimiter="\t")}


def save_sheet(rows):
    with open(SC / "sheet.tsv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item", "code", "also", "note"], delimiter="\t", lineterminator="\n")
        w.writeheader()
        for i in sorted(rows):
            w.writerow({k: rows[i].get(k, "") or "" for k in ("item", "code", "also", "note")})


def main():
    defs = (SC / "definitions.txt").read_text()
    items, rows = load_items(), load_sheet()
    assert sorted(items) == sorted(rows), "reading.txt and sheet.tsv disagree"
    print(defs)
    order = sorted(items)
    pos = next((k for k, i in enumerate(order) if not (rows[i]["code"] or "").strip()), len(order))
    while pos < len(order):
        i = order[pos]
        done = sum(1 for r in rows.values() if (r["code"] or "").strip())
        print("\n" + "=" * 78 + f"\nITEM {i}   ({done} of {len(order)} coded)\n" + "=" * 78)
        print(items[i])
        if (rows[i]["code"] or "").strip():
            print(f"[current: code={rows[i]['code']} also={rows[i]['also']}]")
        ans = input("\nprimary code (E N A G D B P), d=definitions, b=back, q=quit: ").strip().upper()
        if ans == "Q":
            break
        if ans == "D":
            print(defs); continue
        if ans == "B":
            pos = max(0, pos - 1); continue
        if len(ans) != 1 or ans not in CODES:
            print("not a valid code"); continue
        also = input("other applicable codes, comma separated (Enter for none): ").strip().upper().replace(" ", "")
        bad = [c for c in also.split(",") if c and c not in CODES]
        if bad:
            print(f"invalid in 'also': {bad}; item not saved"); continue
        note = input("note (optional, Enter to skip): ").strip().replace("\t", " ")
        rows[i].update(code=ans, also=also, note=note)
        save_sheet(rows)
        pos += 1
    save_sheet(rows)
    done = sum(1 for r in rows.values() if (r["code"] or "").strip())
    print(f"\nsaved: {done} of {len(order)} items coded" + ("; run python scripts/e19_agreement.py" if done == len(order) else ""))


if __name__ == "__main__":
    main()
