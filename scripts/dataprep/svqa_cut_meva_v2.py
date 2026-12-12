"""Cut the SurveillanceVQA-589K MEVA test clips, version 2.

Version 1 (svqa_cut_meva.py) seeked with -ss before -i. On these timestamp-less AVI files
that dropped frames: 2018-03-08_11_2_3 came out at 481 frames against 541 decoded from the
same source without a seek. Streaming the AVI over HTTP into a filter graph stalled (no bytes
read after 1.5 MB). Version 2 therefore downloads one source at a time to tmp_src/, records its
SHA-256, cuts all of its test segments in one pass with the trim filter on decoded timestamps
(no seek), and removes the temporary copy only when every clip of that source passes the control.
Control: each clip's decoded frame count must lie within --frame-tol of round(duration * fps).
Mapping, verified 2026-12-12: entry <date>_<hour>_<N> is the N-th .avi of drop-4-hadcv22 sorted
by basename (1-based); clip <entry>_<i> is timestamps[i-1] of that entry (1-based).
Writes clips/MEVA_v2/<clip_id>.mp4 (H.264 veryfast, CRF 23, no audio) and
manifests/meva_test_clips_v2.csv. Resumes: a source whose clips all pass is not downloaded again.
Usage: python scripts/dataprep/svqa_cut_meva_v2.py --data-root <dir> --ffmpeg-bin <dir> [--limit-sources N]
"""
import argparse, csv, hashlib, json, os, subprocess, sys, urllib.parse, urllib.request
from collections import defaultdict
import xml.etree.ElementTree as ET

BUCKET = "https://mevadata-public-01.s3.amazonaws.com/"
PREFIX = "drop-4-hadcv22/"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"


def list_drop():
    keys, tok = [], None
    while True:
        q = "?list-type=2&prefix=" + PREFIX + ("&continuation-token=" + urllib.parse.quote(tok) if tok else "")
        root = ET.fromstring(urllib.request.urlopen(BUCKET + q, timeout=60).read())
        keys += [c.find(NS + "Key").text for c in root.findall(NS + "Contents")]
        t = root.find(NS + "NextContinuationToken")
        if t is None:
            break
        tok = t.text
    vids = sorted((k for k in keys if k.endswith(".avi")), key=lambda k: k.split("/")[-1])
    if len(vids) != 201:
        sys.exit(f"[FATAL] expected 201 videos in {PREFIX}, found {len(vids)}")
    return vids


def fetch(url, path):
    part = path + ".part"
    subprocess.run(["curl", "-fsS", "--retry", "1000", "--retry-delay", "5", "--retry-all-errors",
                    "--speed-limit", "100000", "--speed-time", "60", "-C", "-", "-o", part, url], check=True)
    os.replace(part, path)
    return sha256(path)


def probe(ffprobe, src, entries, extra=()):
    out = subprocess.run([ffprobe, "-v", "error", *extra, "-select_streams", "v:0",
                          "-show_entries", entries, "-of", "default=nw=1", src],
                         capture_output=True, text=True).stdout
    d = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            d.setdefault(k, v)
    return d


def n_frames(ffprobe, path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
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
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--ffmpeg-bin", required=True)
    ap.add_argument("--frame-tol", type=int, default=2)
    ap.add_argument("--limit-sources", type=int, default=0)
    ap.add_argument("--shard", default="0/1")
    a = ap.parse_args()
    ffmpeg, ffprobe = os.path.join(a.ffmpeg_bin, "ffmpeg"), os.path.join(a.ffmpeg_bin, "ffprobe")
    cat = json.load(open(os.path.join(a.data_root, "github/6_find_normal_abnormal/output/MEVA_qwen_category.json")))
    tdir = os.path.join(a.data_root, "github/7_qwen_max_caption_to_qa/split/test_datasets/extracted/test_datasets")
    by_src = defaultdict(set)
    for s in ("MEVA_normal", "MEVA_abnormal"):
        for f in os.listdir(os.path.join(tdir, s)):
            if f.endswith(".json"):
                vid, i = f[:-5].rsplit("_", 1)
                by_src[vid].add(int(i))
    vids = list_drop()
    out_dir = os.path.join(a.data_root, "clips", "MEVA_v2")
    tmp_dir = os.path.join(a.data_root, "tmp_src")
    man_dir = os.path.join(a.data_root, "manifests")
    for d in (out_dir, tmp_dir, man_dir):
        os.makedirs(d, exist_ok=True)
    si, sn = map(int, a.shard.split("/"))
    sources = [v for k, v in enumerate(sorted(by_src)) if k % sn == si][: a.limit_sources or None]
    rows, tally = [], defaultdict(int)
    for vid in sources:
        key = vids[int(vid.rsplit("_", 1)[1]) - 1]
        src = os.path.join(tmp_dir, key.split("/")[-1])
        try:
            src_sha = fetch(BUCKET + key, src) if not os.path.exists(src) else sha256(src)
        except subprocess.CalledProcessError as err:
            print(f"[SKIP] {vid} download failed: {err}", flush=True)
            tally["source_download_failed"] += 1
            continue
        info = probe(ffprobe, src, "stream=avg_frame_rate:format=duration")
        num, den = info["avg_frame_rate"].split("/")
        fps, dur = float(num) / float(den), float(info["duration"])
        first_pts = probe(ffprobe, src, "frame=best_effort_timestamp_time", ("-read_intervals", "%+#1")).get(
            "best_effort_timestamp_time", "")
        plan = []
        for i in sorted(by_src[vid]):
            s, e = cat[vid]["timestamps"][i - 1]
            exp = round((min(e, dur) - s) * fps)
            out = os.path.join(out_dir, f"{vid}_{i}.mp4")
            plan.append((i, s, e, exp, out, abs(n_frames(ffprobe, out) - exp) <= a.frame_tol))
        todo = [p for p in plan if not p[5]]
        if todo:
            graph = [f"[0:v]split={len(todo)}" + "".join(f"[s{k}]" for k in range(len(todo)))]
            graph += [f"[s{k}]trim=start={s}:end={e},setpts=PTS-STARTPTS[o{k}]" for k, (i, s, e, *_) in enumerate(todo)]
            cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", src,
                   "-filter_complex", ";".join(graph)]
            for k, p in enumerate(todo):
                cmd += ["-map", f"[o{k}]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                        "-threads", "4", p[4]]
            subprocess.run(cmd)
        all_ok = True
        for i, s, e, exp, out, was_ok in plan:
            n = n_frames(ffprobe, out)
            if n >= 0 and abs(n - exp) <= a.frame_tol:
                status = "ok"
            elif n > 0:
                status = "short" if n < exp else "long"
            else:
                status = "FAIL"
            all_ok &= status == "ok"
            tally[status] += 1
            tally["skipped"] += was_ok
            rows.append(dict(clip_id=f"{vid}_{i}", source_key=key, source_sha256=src_sha,
                             source_duration_s=round(dur, 3), source_fps=round(fps, 3),
                             source_first_pts=first_pts, start=s, end=e, end_beyond_source=e > dur,
                             expected_frames=exp, frames=n, bytes=os.path.getsize(out) if n > 0 else 0,
                             sha256=sha256(out) if n > 0 else "", status=status,
                             method="download-trim-no-seek-v2"))
            print(f"{status} {vid}_{i} frames {n} expected {exp}", flush=True)
        if all_ok:
            os.remove(src)
        else:
            print(f"[KEEP] {src} retained: not every clip passed", flush=True)
    name = "meva_test_clips_v2.csv" if sn == 1 else f"meva_test_clips_v2_shard{si}of{sn}.csv"
    path = os.path.join(man_dir, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"sources {len(sources)} clips {len(rows)} " + " ".join(f"{k} {v}" for k, v in sorted(tally.items()))
          + f" manifest {path}")


if __name__ == "__main__":
    main()

