#!/usr/bin/env python
"""Unattended download of Phase 4 assets within a quota reserve.
1) google/gemma-4-12b-it at a pinned revision into HF_HOME, SHA-256 checked against the LFS id (D54 primary judge).
2) UDVideoQA set tars and annotation JSONL (Set_01 upward; Videos_Q_Gen excluded) into data/udvideoqa at a revision
   pinned at start, SHA-256 checked, manifest appended; stops before quota free space would fall below --reserve-gb.
Restartable: verified files are skipped."""
import argparse, csv, hashlib, os, re, subprocess, sys, time
from huggingface_hub import HfApi, hf_hub_download, snapshot_download

def quota_free_gb():
    for line in subprocess.run(["quota", "-w"], capture_output=True, text=True, timeout=30).stdout.splitlines():
        f = line.split()
        if f and f[0].startswith("/dev/"):
            used, limit = int(f[1].rstrip("*")), int(f[3])
            return (limit - used) / 1e6  # KB -> GB
    raise SystemExit("quota not readable")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 24), b""): h.update(b)
    return h.hexdigest()

ap = argparse.ArgumentParser()
ap.add_argument("--gemma-rev", default="43c9d014b231474fa7212dbb48a762566c2b255d")
ap.add_argument("--ud-dir", required=True)
ap.add_argument("--reserve-gb", type=float, default=15.0)
a = ap.parse_args()
api = HfApi()
print(time.strftime("%F %T"), "quota free GB", round(quota_free_gb(), 2), flush=True)

# 1) Gemma
gi = api.model_info("google/gemma-4-12b-it", revision=a.gemma_rev, files_metadata=True)
need = sum(s.size or 0 for s in gi.siblings) / 1e9
p = snapshot_download("google/gemma-4-12b-it", revision=a.gemma_rev)
for s in gi.siblings:
    if s.lfs:
        got = sha256(os.path.join(p, s.rfilename))
        print("GEMMA", s.rfilename, s.size, "sha256", "OK" if got == s.lfs["sha256"] else "MISMATCH " + got, flush=True)
        if got != s.lfs["sha256"]: sys.exit(2)
print("GEMMA DONE", p, flush=True)

# 2) UDVideoQA
rid = "UDVideoQA/Urban_Dynamics_VideoQA_dataset"
di = api.dataset_info(rid, files_metadata=True)
rev = di.sha
files = sorted([s for s in di.siblings if re.match(r"Set_\d+/", s.rfilename)], key=lambda s: (int(re.search(r"Set_(\d+)", s.rfilename).group(1)), s.rfilename))
man = os.path.join(a.ud_dir, "udvideoqa_fetch_manifest.csv")
done = set()
if os.path.exists(man):
    done = {r["file"] for r in csv.DictReader(open(man)) if r["status"] == "ok"}
new = not os.path.exists(man)
with open(man, "a", newline="") as fh:
    w = csv.writer(fh)
    if new: w.writerow(["time", "revision", "file", "size", "sha256", "status"])
    print("UDVideoQA revision", rev, "files", len(files), "already ok", len(done), flush=True)
    for s in files:
        if s.rfilename in done: continue
        size_gb = (s.size or 0) / 1e9
        if quota_free_gb() - size_gb < a.reserve_gb:
            print("STOP reserve: next", s.rfilename, f"{size_gb:.2f} GB; free {quota_free_gb():.2f} GB", flush=True); break
        out = hf_hub_download(rid, s.rfilename, repo_type="dataset", revision=rev, local_dir=a.ud_dir)
        got = sha256(out) if s.lfs else ""
        ok = (not s.lfs) or got == s.lfs["sha256"]
        w.writerow([time.strftime("%F %T"), rev, s.rfilename, s.size, got, "ok" if ok else "sha_mismatch"]); fh.flush()
        print("UD", s.rfilename, f"{size_gb:.2f} GB", "ok" if ok else "SHA MISMATCH", f"free {quota_free_gb():.2f}", flush=True)
print("EXIT 0", flush=True)
