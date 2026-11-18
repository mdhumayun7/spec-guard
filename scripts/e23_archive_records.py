#!/usr/bin/env python
"""E23 step 1: copy the archived E18 modern C5-DeepSeek testA records into results/e23/records.

Sources are the post_run paths in results/e18_e7/c5_ds_{refcoco,refcocop}_compare.json (registered
in docs/experiments.md, E23). Writes a manifest with SHA-256 of source and copy and the line count.
Refuses to overwrite an existing copy. Usage: python scripts/e23_archive_records.py
"""
import hashlib
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/e23/records"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = {}
    for short in ("refcoco", "refcocop"):
        src = Path(json.load(open(REPO / f"results/e18_e7/c5_ds_{short}_compare.json"))["post_run"])
        dst = OUT / f"e23_c5_ds_{short}_testA_records.jsonl"
        assert src.exists(), src
        assert not dst.exists(), f"{dst} exists; not overwritten"
        shutil.copyfile(src, dst)
        s1, s2 = sha(src), sha(dst)
        assert s1 == s2, (src, dst)
        n = sum(1 for _ in open(dst))
        man[short] = {"source": str(src), "copy": str(dst.relative_to(REPO)), "sha256": s2, "lines": n}
        print(short, n, s2)
    json.dump(man, open(OUT / "MANIFEST.json", "w"), indent=1)
    print("manifest written")


if __name__ == "__main__":
    main()
