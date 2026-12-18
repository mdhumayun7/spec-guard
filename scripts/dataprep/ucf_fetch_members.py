"""Fetch selected members of the remote UCF-Crime ZIP by HTTP range requests, without downloading the whole archive.

For each needed source video (from the SurveillanceVQA-589K test split), reads the member's local header, streams
its compressed bytes in chunks, inflates them (stored or deflate), and checks size and CRC-32 against the central
directory before the file is kept. Sources with abnormal test clips come first, then normal-only sources; within
each group the order is the zip index order. Keeps at most --budget-gb of source videos on disk at once and never lets the user's quota fall below
--reserve-gb free; with --wait it waits for the cutter (scripts/dataprep/svqa_cut_ucf.py) to remove processed sources.
A stem that occurs more than once in the zip with different CRC-32 is skipped and reported (ambiguous source).
Already-verified files are skipped, so the script can be stopped and restarted.

Usage (login node, in tmux):
  python scripts/dataprep/ucf_fetch_members.py --url https://www.crcv.ucf.edu/data1/chenchen/UCF_Crimes.zip \
     --index manifests/ucf_zip_index.csv --split-root <.../test_datasets/extracted> \
     --out-dir /home/mazaveri/hpc-prog/humayun/Dessertation/data/ucf_crime/sources \
     --manifest manifests/ucf_fetch_manifest.csv --budget-gb 12 --wait
"""
import argparse, csv, hashlib, os, struct, subprocess, sys, time, zlib
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ucf_zip_index import fetch, needed_sources  # noqa: E402

CHUNK = 64 << 20


def quota_free_gb():
    """Free space under the user's quota (GB), from `quota -w` (1 KiB blocks); None if it cannot be read."""
    try:
        out = subprocess.run(["quota", "-w"], capture_output=True, text=True, timeout=30).stdout.split("\n")
        for line in out:
            f = line.split()
            if len(f) >= 4 and f[0].startswith("/dev/"):
                used, limit = int(f[1].rstrip("*")), int(f[3])
                return round((limit - used) * 1024 / 1e9, 2) if limit > 0 else None
    except Exception:  # noqa: BLE001
        return None
    return None


def stem(name):
    return os.path.splitext(os.path.basename(name))[0]


def fetch_member(url, m, dst):
    off, csize, usize, method = int(m["local_header_offset"]), int(m["compressed"]), int(m["uncompressed"]), int(m["method"])
    h = fetch(url, off, off + 29)
    if h[:4] != b"PK\x03\x04":
        raise RuntimeError("bad local header signature")
    nlen, elen = struct.unpack("<HH", h[26:30])
    start = off + 30 + nlen + elen
    if method not in (0, 8):
        raise RuntimeError(f"unsupported compression method {method}")
    dec = zlib.decompressobj(-15) if method == 8 else None
    crc, written, sha = 0, 0, hashlib.sha256()
    tmp = dst + ".part"
    with open(tmp, "wb") as f:
        pos = 0
        while pos < csize:
            n = min(CHUNK, csize - pos)
            raw = fetch(url, start + pos, start + pos + n - 1)
            pos += n
            data = dec.decompress(raw) if dec else raw
            f.write(data); crc = zlib.crc32(data, crc); written += len(data); sha.update(data)
        if dec:
            data = dec.flush()
            f.write(data); crc = zlib.crc32(data, crc); written += len(data); sha.update(data)
    if written != usize or f"{crc & 0xFFFFFFFF:08x}" != m["crc32"]:
        os.remove(tmp)
        raise RuntimeError(f"verification failed: size {written}/{usize}, crc {crc & 0xFFFFFFFF:08x}/{m['crc32']}")
    os.replace(tmp, dst)
    return written, sha.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--split-root", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--budget-gb", type=float, required=True, help="maximum bytes of source videos on disk at once")
    ap.add_argument("--reserve-gb", type=float, default=4.0, help="never let the user's quota fall below this much free space")
    ap.add_argument("--wait", action="store_true", help="when over budget, wait for the cutter to remove sources instead of stopping")
    a = ap.parse_args()
    members = list(csv.DictReader(open(a.index)))
    by_stem = defaultdict(list)
    for m in members:
        if not m["name"].endswith("/"):
            by_stem[stem(m["name"])].append(m)
    need = needed_sources(a.split_root)
    order = [s for s in by_stem if s in need and need[s]["abnormal"]] + [s for s in by_stem if s in need and not need[s]["abnormal"]]
    os.makedirs(a.out_dir, exist_ok=True)
    done = {}
    if os.path.exists(a.manifest):
        for r in csv.DictReader(open(a.manifest)):
            if r["status"] == "ok" and os.path.exists(os.path.join(a.out_dir, r["stem"] + os.path.splitext(r["member"])[1])):
                done[r["stem"]] = int(r["bytes"])
    new = not os.path.exists(a.manifest)
    mf = open(a.manifest, "a", newline="")
    w = csv.writer(mf)
    if new:
        w.writerow(["stem", "member", "group", "bytes", "sha256", "status", "seconds", "utc"])
    budget = int(a.budget_gb * 1e9)
    kept = sum(done.values())
    print(f"needed {len(order)}; already verified {len(done)} ({kept/1e9:.2f} GB); budget {a.budget_gb} GB", flush=True)
    for s in order:
        if s in done:
            continue
        cands = by_stem[s]
        if len({c["crc32"] for c in cands}) > 1:
            w.writerow([s, " | ".join(c["name"] for c in cands), "", 0, "", "ambiguous_crc", 0, time.strftime("%FT%TZ", time.gmtime())]); mf.flush()
            print(f"SKIP ambiguous {s}: {[c['name'] for c in cands]}", flush=True)
            continue
        m = cands[0]
        while True:
            on_disk = sum(os.path.getsize(os.path.join(a.out_dir, f)) for f in os.listdir(a.out_dir))
            free = quota_free_gb()
            if (on_disk == 0 or on_disk + int(m["uncompressed"]) <= budget) and (free is None or free - int(m["uncompressed"]) / 1e9 >= a.reserve_gb):
                break
            if not a.wait:
                print(f"STOP budget: next {s} needs {int(m['uncompressed'])/1e9:.2f} GB, on disk {on_disk/1e9:.2f} GB, quota free {free} GB", flush=True)
                mf.close(); print("FETCH_DONE", flush=True); return
            print(f"WAIT: on disk {on_disk/1e9:.2f} GB, quota free {free} GB; next {s} {int(m['uncompressed'])/1e9:.2f} GB", flush=True)
            time.sleep(300)
        grp = "abnormal" if need[s]["abnormal"] else "normal"
        dst = os.path.join(a.out_dir, s + os.path.splitext(m["name"])[1])
        t0 = time.time()
        try:
            n, sha = fetch_member(a.url, m, dst)
            kept += n
            w.writerow([s, m["name"], grp, n, sha, "ok", round(time.time() - t0, 1), time.strftime("%FT%TZ", time.gmtime())])
            print(f"ok {s} {grp} {n/1e6:.1f} MB in {time.time()-t0:.0f}s; kept {kept/1e9:.2f} GB", flush=True)
        except Exception as e:  # noqa: BLE001
            w.writerow([s, m["name"], grp, 0, "", f"error: {e}"[:200], round(time.time() - t0, 1), time.strftime("%FT%TZ", time.gmtime())])
            print(f"ERROR {s}: {e}", flush=True)
        mf.flush()
    mf.close()
    print("FETCH_DONE", flush=True)


if __name__ == "__main__":
    main()
