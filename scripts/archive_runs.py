#!/usr/bin/env python3
"""Archive run outputs into results/ for the permanent paper record.

Run directories under outputs/runs/ are not tracked by git. This script
copies records.jsonl and summary.json out of them into
results/<dest>/{records,summaries}/ under stable tag-based names, and
writes a manifest recording the source directory, timestamp, record
count and SHA-256 of every archived file.

Usage:
  python scripts/archive_runs.py --pattern e7_ --dest phase2a_e7 --dry-run
  python scripts/archive_runs.py --pattern e7_ --dest phase2a_e7
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "outputs" / "runs"
DIR_RE = re.compile(r"^(?P<ts>\d{8}T\d{6})__(?P<git>[^_]+)__m2_(?P<tag>.+)$")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def discover(pattern):
    found = {}
    for d in sorted(RUNS.iterdir()):
        if not d.is_dir():
            continue
        m = DIR_RE.match(d.name)
        if not m or pattern not in m.group("tag"):
            continue
        if not (d / "records.jsonl").exists():
            continue
        found.setdefault(m.group("tag"), []).append((m.group("ts"), m.group("git"), d))
    for tag in found:
        found[tag].sort()
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", required=True, help="substring the run tag must contain")
    ap.add_argument("--dest", required=True, help="directory name under results/")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    found = discover(args.pattern)
    if not found:
        raise SystemExit(f"no run directories matched pattern {args.pattern!r}")

    dest = REPO / "results" / args.dest
    rec_dir, sum_dir = dest / "records", dest / "summaries"

    total = 0
    manifest = {}
    dupes = []
    for tag, runs in sorted(found.items()):
        ts, git, src = runs[-1]
        rec = src / "records.jsonl"
        n = sum(1 for _ in open(rec))
        total += rec.stat().st_size
        if len(runs) > 1:
            dupes.append((tag, [r[0] for r in runs]))
        entry = {
            "source_run_dir": src.name,
            "timestamp": ts,
            "git": git,
            "n_records": n,
            "records_sha256": sha256(rec),
            "superseded_runs": [r[0] for r in runs[:-1]],
        }
        smry = src / "summary.json"
        if smry.exists():
            entry["summary_sha256"] = sha256(smry)
        else:
            entry["summary_sha256"] = None
        manifest[tag] = entry
        print(f"{tag:42s} {ts}  n={n:6d}  {rec.stat().st_size/1048576:7.2f} MB"
              f"{'  [%d runs]' % len(runs) if len(runs) > 1 else ''}")

    print(f"\n{len(manifest)} tags, {total/1048576:.1f} MB of records")
    if dupes:
        print(f"\n{len(dupes)} tags have more than one run; the LATEST is archived "
              f"and the others are listed as superseded_runs in the manifest:")
        for tag, tss in dupes:
            print(f"  {tag}: {', '.join(tss)}")

    if args.dry_run:
        print("\ndry run: nothing written")
        return

    rec_dir.mkdir(parents=True, exist_ok=True)
    sum_dir.mkdir(parents=True, exist_ok=True)
    for tag, entry in manifest.items():
        src = RUNS / entry["source_run_dir"]
        shutil.copy2(src / "records.jsonl", rec_dir / f"{tag}_records.jsonl")
        if entry["summary_sha256"]:
            shutil.copy2(src / "summary.json", sum_dir / f"{tag}_summary.json")
    with open(dest / "RUNS_MANIFEST.json", "w") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
    print(f"\nwritten to {dest.relative_to(REPO)}/")


if __name__ == "__main__":
    main()
