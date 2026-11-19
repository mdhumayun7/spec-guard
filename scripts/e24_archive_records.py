#!/usr/bin/env python
"""E24 step after execution: archive the testB programs and execution records of each cell.

For each cell in configs/e24_cells.txt, copies the newest generation programs.jsonl matching the
cell's glob to results/e24/programs/<tag>_programs.jsonl and the newest execution records
(outputs/runs/*e7_modern_<tag>/records.jsonl, whose summary.json must exist) to
results/e24/records/<tag>_records.jsonl. Both must have the split's count (RefCOCO testB 5095,
RefCOCO+ testB 4889). Writes results/e24/records/MANIFEST.json with source, copy, SHA-256 and line
count. Refuses to overwrite an existing copy. Cells not yet executed are reported and skipped;
run again when they are. Usage: python scripts/e24_archive_records.py
"""
import glob
import hashlib
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REC = REPO / "results/e24/records"
PRG = REPO / "results/e24/programs"
COUNT = {"refcoco": 5095, "refcoco+": 4889}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def lines(p):
    return sum(1 for _ in open(p))


def newest(pattern):
    hits = sorted(glob.glob(str(REPO / pattern)))
    return Path(hits[-1]) if hits else None


def copy(src, dst, want):
    assert lines(src) == want, (src, lines(src), want)
    if dst.exists():
        assert sha(dst) == sha(src), f"{dst} exists and differs from {src}; not overwritten"
        return "kept"
    shutil.copyfile(src, dst)
    assert sha(src) == sha(dst), (src, dst)
    return "copied"


def main():
    REC.mkdir(parents=True, exist_ok=True)
    PRG.mkdir(parents=True, exist_ok=True)
    mf = REC / "MANIFEST.json"
    man = json.load(open(mf)) if mf.exists() else {}
    for line in open(REPO / "configs/e24_cells.txt"):
        if not line.strip() or line.startswith("#"):
            continue
        ds, split, prog_glob, tag = line.split()
        want = COUNT[ds]
        prog = newest(prog_glob)
        run = newest(f"outputs/runs/*e7_modern_{tag}/records.jsonl")
        if prog is None or run is None or not (run.parent / "summary.json").exists():
            print(f"{tag}: not ready (programs {prog is not None}, executed {run is not None})")
            continue
        sp = copy(prog, PRG / f"{tag}_programs.jsonl", want)
        sr = copy(run, REC / f"{tag}_records.jsonl", want)
        dst = REC / f"{tag}_records.jsonl"
        man[tag] = {"source": str(run), "copy": str(dst.relative_to(REPO)), "sha256": sha(dst),
                    "lines": want, "programs_source": str(prog),
                    "programs_copy": str((PRG / f"{tag}_programs.jsonl").relative_to(REPO)),
                    "programs_sha256": sha(PRG / f"{tag}_programs.jsonl")}
        print(f"{tag}: programs {sp}, records {sr}, {want} lines, sha256 {man[tag]['sha256'][:12]}")
    json.dump(man, open(mf, "w"), indent=1)
    print(f"manifest: {len(man)} of 6 cells")


if __name__ == "__main__":
    main()
