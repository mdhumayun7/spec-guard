"""Cut the SurveillanceVQA-589K MSAD test clips from verified MSAD release videos, by the same method as the MEVA v2
and UCF clips: no input seek, one decode per source split into trim filters, libx264 veryfast CRF 23, no audio.
Every clip's frame count is checked with ffprobe -count_frames against round((min(end, decoded_end) - start) * fps)
within --frame-tol, where decoded_end = decoded frames / fps of the source video stream (D51).

Sources: the mapping manifest of msad_map.py (D52, provisional) gives the release file for each SurveillanceVQA key;
only files with status ok in the fetch manifest of msad_fetch.py (size and SHA-256 checked) are used. Segment
boundaries: MSAD_qwen_category.json "timestamps"; clip index 1-based (test clip <key>_<i>.json is timestamps[i-1]).
Clips are named <key>_<i>.mp4 under <data-root>/clips/MSAD. Sources are kept (the mapping is provisional and a
re-cut must stay possible). The clip manifest is append-only; the last row per clip_id is authoritative.
"""
import argparse, csv, hashlib, json, os, subprocess, sys
from collections import defaultdict

FIELDS = ["clip_id", "svqa_key", "release_path", "source_sha256", "container_duration_s", "source_fps", "decoded_frames",
          "start", "end", "end_beyond_source", "expected_frames", "frames", "bytes", "sha256", "status", "method"]


def probe(ffprobe, src, entries, extra=()):
    out = subprocess.run([ffprobe, "-v", "error", *extra, "-select_streams", "v:0", "-show_entries", entries,
                          "-of", "json", src], capture_output=True, text=True).stdout
    j = json.loads(out or "{}")
    d = {}
    for k in ("streams", "frames"):
        if j.get(k):
            d.update(j[k][0])
    d.update(j.get("format", {}))
    return d


def n_frames(ffprobe, path):
    if not os.path.exists(path):
        return -1
    try:
        return int(probe(ffprobe, path, "stream=nb_read_frames", ("-count_frames",)).get("nb_read_frames", "-1"))
    except ValueError:
        return -1


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True, help="surveillancevqa data root (github/ and clips/ below it)")
    ap.add_argument("--videos", required=True, help="directory holding the MSAD release tree")
    ap.add_argument("--map", required=True)
    ap.add_argument("--fetch-manifest", required=True)
    ap.add_argument("--ffmpeg-bin", required=True)
    ap.add_argument("--frame-tol", type=int, default=2)
    a = ap.parse_args()
    ffmpeg, ffprobe = os.path.join(a.ffmpeg_bin, "ffmpeg"), os.path.join(a.ffmpeg_bin, "ffprobe")
    cat = json.load(open(os.path.join(a.data_root, "github/6_find_normal_abnormal/output/MSAD_qwen_category.json")))
    tdir = os.path.join(a.data_root, "github/7_qwen_max_caption_to_qa/split/test_datasets/extracted/test_datasets")
    by_key = defaultdict(set)
    for s in ("MSAD_normal", "MSAD_abnormal"):
        for f in os.listdir(os.path.join(tdir, s)):
            if f.endswith(".json"):
                k, i = f[:-5].rsplit("_", 1)
                by_key[k].add(int(i))
    mp = {r["svqa_key"]: r for r in csv.DictReader(open(a.map))}
    ok_files = {r["release_path"]: r["sha256"] for r in csv.DictReader(open(a.fetch_manifest)) if r["status"] == "ok"}
    bad = [k for k in by_key if k not in mp or k not in cat]
    if bad:
        sys.exit(f"[FATAL] {len(bad)} test keys without mapping or timestamps, e.g. {bad[:3]}")
    out_dir = os.path.join(a.data_root, "clips", "MSAD")
    man = os.path.join(a.data_root, "manifests", "msad_test_clips.csv")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(man), exist_ok=True)
    new = not os.path.exists(man)
    mf = open(man, "a", newline="")
    w = csv.DictWriter(mf, fieldnames=FIELDS)
    if new:
        w.writeheader()
    print(f"test keys {len(by_key)}, clips {sum(len(v) for v in by_key.values())}", flush=True)
    counts = defaultdict(int)
    for key in sorted(by_key):
        rp = mp[key]["release_path"]
        src = os.path.join(a.videos, rp)
        if rp not in ok_files or not os.path.exists(src):
            counts["source_missing"] += len(by_key[key])
            print(f"[SKIP] {key}: source not fetched ({rp})", flush=True)
            continue
        info = probe(ffprobe, src, "stream=avg_frame_rate:format=duration")
        num, den = info["avg_frame_rate"].split("/")
        fps, dur = float(num) / float(den), float(info["duration"])
        nf = n_frames(ffprobe, src)
        if nf <= 0:
            counts["source_undecodable"] += len(by_key[key])
            print(f"[SKIP] {key}: decoded frame count unavailable", flush=True)
            continue
        dec_end = nf / fps
        plan = []
        for i in sorted(by_key[key]):
            s, e = cat[key]["timestamps"][i - 1]
            exp = round((min(e, dec_end) - s) * fps)
            out = os.path.join(out_dir, f"{key}_{i}.mp4")
            plan.append((i, s, e, exp, out, exp > 0 and abs(n_frames(ffprobe, out) - exp) <= a.frame_tol))
        todo = [p for p in plan if not p[5] and p[3] > 0]
        if todo:
            graph = [f"[0:v]split={len(todo)}" + "".join(f"[s{k}]" for k in range(len(todo)))]
            graph += [f"[s{k}]trim=start={s}:end={e},setpts=PTS-STARTPTS[o{k}]" for k, (i, s, e, *_) in enumerate(todo)]
            cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-filter_complex", ";".join(graph)]
            for k, p in enumerate(todo):
                cmd += ["-map", f"[o{k}]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-threads", "4", p[4]]
            subprocess.run(cmd)
        for i, s, e, exp, out, _ in plan:
            if exp <= 0:
                n, status = -1, "START_BEYOND_SOURCE"
            else:
                n = n_frames(ffprobe, out)
                status = "ok" if n >= 0 and abs(n - exp) <= a.frame_tol else ("short" if 0 < n < exp else ("long" if n > 0 else "FAIL"))
            counts[status] += 1
            w.writerow(dict(clip_id=f"{key}_{i}", svqa_key=key, release_path=rp, source_sha256=ok_files[rp],
                            container_duration_s=round(dur, 3), source_fps=round(fps, 3), decoded_frames=nf, start=s, end=e,
                            end_beyond_source=e > dec_end, expected_frames=exp, frames=n,
                            bytes=os.path.getsize(out) if n > 0 else 0, sha256=sha256(out) if n > 0 else "",
                            status=status, method="msad-release-trim-no-seek-v2"))
            print(f"{status} {key}_{i} frames {n} expected {exp}", flush=True)
        mf.flush()
    mf.close()
    print("CUT_DONE " + " ".join(f"{k} {v}" for k, v in sorted(counts.items())), flush=True)


if __name__ == "__main__":
    main()
