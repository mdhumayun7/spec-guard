"""Index the members of a remote ZIP (UCF-Crime, about 103 GB) by HTTP range requests, without downloading it,
and match them to the source videos needed by the SurveillanceVQA-589K test split.

Reads only the end-of-central-directory records and the central directory (a few MB). Handles ZIP64.
Byte ranges are fetched with curl (Python urllib stalled on this network before; curl did not).

Usage (login node):
  python scripts/dataprep/ucf_zip_index.py \
      --url https://www.crcv.ucf.edu/data1/chenchen/UCF_Crimes.zip \
      --split-root /home/mazaveri/hpc-prog/humayun/Dessertation/data/surveillancevqa/split \
      --out manifests/ucf_zip_index.csv
Outputs: the full member index (CSV), and a summary of the needed source videos: found / missing, compressed size
by normal and abnormal, written beside the CSV as <out>.summary.json. Nothing is downloaded except index bytes.
"""
import time
import argparse, csv, json, os, re, struct, subprocess, sys
from collections import defaultdict


def fetch(url, start, end, attempts=10, timeout=600):
    """Bytes [start, end] inclusive."""
    if url.startswith("file://"):
        with open(url[7:], "rb") as f:
            f.seek(start)
            return f.read(end - start + 1)
    # Each attempt is killed after `timeout` s (a stalled connection otherwise hangs curl indefinitely) and retried.
    last = None
    for k in range(attempts):
        try:
            r = subprocess.run(["curl", "-s", "-f", "--retry", "5", "--retry-delay", "5", "-r", f"{start}-{end}", url],
                               capture_output=True, check=True, timeout=timeout)
            if len(r.stdout) == end - start + 1:
                return r.stdout
            last = RuntimeError(f"range {start}-{end}: got {len(r.stdout)} bytes")
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
            last = e
        time.sleep(min(60, 5 * (k + 1)))
    raise RuntimeError(f"range {start}-{end}: failed after {attempts} attempts: {last}")


def total_size(url):
    if url.startswith("file://"):
        return os.path.getsize(url[7:])
    h = subprocess.run(["curl", "-sI", "-f", url], capture_output=True, text=True, check=True).stdout
    m = re.search(r"(?im)^content-length:\s*(\d+)", h)
    if not m:
        raise RuntimeError("no Content-Length")
    return int(m.group(1))


def read_central_directory(url):
    size = total_size(url)
    tail_len = min(size, 1 << 17)
    tail = fetch(url, size - tail_len, size - 1)
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        raise RuntimeError("end of central directory not found")
    (_, _, _, n_this, n_total, cd_size, cd_off, _) = struct.unpack("<IHHHHIIH", tail[i:i + 22])
    if n_total == 0xFFFF or cd_size == 0xFFFFFFFF or cd_off == 0xFFFFFFFF:
        j = tail.rfind(b"PK\x06\x07", 0, i)
        if j < 0:
            raise RuntimeError("ZIP64 locator not found")
        (_, _, z64_off, _) = struct.unpack("<IIQI", tail[j:j + 20])
        z = fetch(url, z64_off, z64_off + 55)
        if z[:4] != b"PK\x06\x06":
            raise RuntimeError("ZIP64 end record not found")
        (_, _, _, _, _, _, n_this, n_total, cd_size, cd_off) = struct.unpack("<IQHHIIQQQQ", z[:56])
    cd = fetch(url, cd_off, cd_off + cd_size - 1)
    out, p = [], 0
    while p < len(cd):
        if cd[p:p + 4] != b"PK\x01\x02":
            raise RuntimeError(f"bad central directory signature at {p}")
        (_, _, _, flags, method, _, _, crc, csize, usize, nlen, elen, clen, _, _, _, lho) = struct.unpack(
            "<IHHHHHHIIIHHHHHII", cd[p:p + 46])
        name = cd[p + 46:p + 46 + nlen].decode("utf-8" if flags & 0x800 else "cp437")
        extra = cd[p + 46 + nlen:p + 46 + nlen + elen]
        q = 0
        while q + 4 <= len(extra):
            hid, hlen = struct.unpack("<HH", extra[q:q + 4])
            if hid == 0x0001:
                vals, r = [], q + 4
                for need in (usize == 0xFFFFFFFF, csize == 0xFFFFFFFF, lho == 0xFFFFFFFF):
                    if need:
                        vals.append(struct.unpack("<Q", extra[r:r + 8])[0]); r += 8
                k = 0
                if usize == 0xFFFFFFFF: usize = vals[k]; k += 1
                if csize == 0xFFFFFFFF: csize = vals[k]; k += 1
                if lho == 0xFFFFFFFF: lho = vals[k]; k += 1
            q += 4 + hlen
        out.append({"name": name, "method": method, "compressed": csize, "uncompressed": usize,
                    "local_header_offset": lho, "crc32": f"{crc:08x}"})
        p += 46 + nlen + elen + clen
    if len(out) != n_total:
        raise RuntimeError(f"entries parsed {len(out)} != declared {n_total}")
    return size, out


def needed_sources(split_root):
    """Source-video stems of UCF test clips: file name = <source>_<segment index>.json (1-based index)."""
    need = defaultdict(lambda: {"normal": 0, "abnormal": 0})
    for root, _, files in os.walk(split_root):
        base = os.path.basename(root)
        if not base.upper().startswith("UCF"):
            continue
        kind = "abnormal" if "abnormal" in base.lower() else "normal"
        if "test_datasets_add" in root:  # same clips as test_datasets, extra questions only
            continue
        for fn in files:
            if fn.endswith(".json"):
                src = re.sub(r"_\d+$", "", fn[:-5])
                need[src][kind] += 1
    return need


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--split-root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    size, members = read_central_directory(a.url)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(members[0]))
        w.writeheader(); w.writerows(members)
    by_stem = defaultdict(list)
    for m in members:
        if not m["name"].endswith("/"):
            by_stem[os.path.splitext(os.path.basename(m["name"]))[0]].append(m)
    need = needed_sources(a.split_root)
    found, missing, dup = {}, [], []
    for s in need:
        if s not in by_stem: missing.append(s)
        else:
            found[s] = by_stem[s][0]
            if len(by_stem[s]) > 1: dup.append(s)
    def gb(x): return round(x / 1e9, 2)
    summ = {"zip_bytes": size, "members": len(members), "video_members": sum(1 for m in members if m["name"].lower().endswith((".mp4", ".avi"))),
            "needed_sources": len(need), "found": len(found), "missing": len(missing), "missing_examples": sorted(missing)[:20],
            "stems_in_zip_more_than_once": len(dup), "dup_examples": sorted(dup)[:10],
            "needed_clips_normal": sum(v["normal"] for v in need.values()), "needed_clips_abnormal": sum(v["abnormal"] for v in need.values()),
            "compressed_gb_all_needed": gb(sum(m["compressed"] for m in found.values())),
            "compressed_gb_sources_with_abnormal_clips": gb(sum(found[s]["compressed"] for s in found if need[s]["abnormal"])),
            "compressed_gb_sources_normal_only": gb(sum(found[s]["compressed"] for s in found if not need[s]["abnormal"])),
            "store_method_share": round(sum(1 for m in found.values() if m["method"] == 0) / max(1, len(found)), 3)}
    json.dump(summ, open(a.out + ".summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
