"""Download the MSAD videos needed for the SurveillanceVQA-589K test split from the official gated release.

Input is the mapping manifest written by msad_map.py (rows with needed_for_test True). Each file is downloaded at a
pinned revision with the user's own token (HF_TOKEN in the environment; the shared token file is not touched), then
checked against the release metadata: size in bytes and SHA-256 of the LFS object. A file is accepted only if both
match; it is written through a .part name and renamed. The run is restartable: files already accepted are skipped
after re-checking their size. Results are appended to a download manifest. Data stay under --dest (chmod 700 tree).
"""
import argparse, csv, hashlib, os, shutil, sys, time


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--repo", default="Liyun1009/MSAD")
    ap.add_argument("--revision", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not os.environ.get("HF_TOKEN"):
        sys.exit("[FATAL] HF_TOKEN is not set in this shell (read -s HF_TOKEN; export HF_TOKEN)")
    from huggingface_hub import HfApi, hf_hub_download

    need = sorted({r["release_path"] for r in csv.DictReader(open(a.map)) if r["needed_for_test"] == "True"})
    info = HfApi().dataset_info(a.repo, revision=a.revision, files_metadata=True)
    meta = {s.rfilename: s for s in info.siblings}
    missing = [p for p in need if p not in meta or meta[p].lfs is None]
    if missing:
        sys.exit(f"[FATAL] {len(missing)} needed files absent or not LFS at this revision, e.g. {missing[:3]}")
    total = sum(meta[p].size for p in need)
    print(f"revision {info.sha}; files {len(need)}; total {total / 1e9:.2f} GB", flush=True)
    if info.sha != a.revision:
        sys.exit(f"[FATAL] resolved revision {info.sha} differs from requested {a.revision}")
    if a.dry_run:
        free = shutil.disk_usage(a.dest).free if os.path.exists(a.dest) else None
        print(f"dry run: nothing downloaded; filesystem free bytes {free}")
        return

    done = set()
    if os.path.exists(a.manifest):
        for r in csv.DictReader(open(a.manifest)):
            if r["status"] == "ok":
                done.add(r["release_path"])
    new = not os.path.exists(a.manifest)
    mf = open(a.manifest, "a", newline="")
    w = csv.DictWriter(mf, fieldnames=["release_path", "bytes", "sha256", "status", "seconds", "utc"])
    if new:
        w.writeheader()
    cache = os.path.join(a.dest, ".hfcache")
    ok = bad = skipped = 0
    for i, p in enumerate(need, 1):
        out = os.path.join(a.dest, p)
        m = meta[p]
        if p in done and os.path.exists(out) and os.path.getsize(out) == m.size:
            skipped += 1
            continue
        t0 = time.time()
        status, digest = "FAIL", ""
        try:
            got = hf_hub_download(a.repo, p, repo_type="dataset", revision=a.revision, cache_dir=cache)
            digest = sha256(got)
            if os.path.getsize(got) == m.size and digest == m.lfs.sha256:
                os.makedirs(os.path.dirname(out), exist_ok=True)
                shutil.copyfile(got, out + ".part")
                os.replace(out + ".part", out)
                status = "ok"
            else:
                status = "MISMATCH"
        except Exception as e:  # recorded, not fatal: the run continues and can be restarted
            status = "FAIL:" + type(e).__name__
        finally:
            shutil.rmtree(cache, ignore_errors=True)
        ok += status == "ok"
        bad += status != "ok"
        w.writerow(dict(release_path=p, bytes=m.size, sha256=digest, status=status, seconds=round(time.time() - t0, 1),
                        utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
        mf.flush()
        print(f"{status} {i}/{len(need)} {p} {m.size / 1e6:.1f} MB", flush=True)
    mf.close()
    print(f"FETCH_DONE ok {ok} skipped {skipped} failed {bad} of {len(need)}", flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
