"""Cut the SurveillanceVQA-589K UCF-Crime test clips from verified source videos, the same way as the MEVA v2 clips
(scripts/dataprep/svqa_cut_meva_v2.py): no input seek, one decode per source split into trim filters, libx264
veryfast CRF 23, no audio; every clip's frame count checked with ffprobe -count_frames against
round((min(end, decoded_end) - start) * fps) within --frame-tol, where decoded_end = decoded frames / fps of the
source video stream (D51: the container duration can exceed the decoded video, e.g. 120.318 s against 3,603 frames). Segment boundaries: UCF_qwen_category.json
"timestamps", clip index 1-based (test clip <source>_<i>.json is timestamps[i-1]).

A source is processed only after the fetcher has verified it (status ok in the fetch manifest). When every clip of
a source passes, the source file is removed and the removal recorded; otherwise the source is kept and flagged.
The manifest is appended per source, so the script can be stopped and restarted. With --watch it keeps polling for
newly fetched sources until every test source is finished (stop it by hand if the fetcher cannot supply one).

Usage (login node, in tmux):
  python scripts/dataprep/svqa_cut_ucf.py --data-root /home/mazaveri/hpc-prog/humayun/Dessertation/data/surveillancevqa \
     --sources /home/mazaveri/hpc-prog/humayun/Dessertation/data/ucf_crime/sources \
     --fetch-manifest manifests/ucf_fetch_manifest.csv \
     --ffmpeg-bin <dir with ffmpeg and ffprobe> --watch
"""
import argparse, csv, hashlib, json, os, subprocess, sys, time
from collections import defaultdict

FIELDS = ["clip_id", "source", "source_sha256", "source_duration_s", "source_fps", "start", "end", "end_beyond_source",
          "expected_frames", "frames", "bytes", "sha256", "status", "method", "source_removed"]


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
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--sources", required=True)
    ap.add_argument("--fetch-manifest", required=True)
    ap.add_argument("--ffmpeg-bin", required=True)
    ap.add_argument("--frame-tol", type=int, default=2)
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--poll-s", type=int, default=120)
    a = ap.parse_args()
    ffmpeg, ffprobe = os.path.join(a.ffmpeg_bin, "ffmpeg"), os.path.join(a.ffmpeg_bin, "ffprobe")
    cat = json.load(open(os.path.join(a.data_root, "github/6_find_normal_abnormal/output/UCF_qwen_category.json")))
    tdir = os.path.join(a.data_root, "github/7_qwen_max_caption_to_qa/split/test_datasets/extracted/test_datasets")
    by_src = defaultdict(set)
    for s in ("UCF_normal", "UCF_abnormal"):
        for f in os.listdir(os.path.join(tdir, s)):
            if f.endswith(".json"):
                vid, i = f[:-5].rsplit("_", 1)
                by_src[vid].add(int(i))
    out_dir = os.path.join(a.data_root, "clips", "UCF")
    man = os.path.join(a.data_root, "manifests", "ucf_test_clips.csv")
    os.makedirs(out_dir, exist_ok=True); os.makedirs(os.path.dirname(man), exist_ok=True)
    finished = set()
    if os.path.exists(man):
        per = defaultdict(list)
        for r in csv.DictReader(open(man)):
            per[r["source"]].append(r)
        # D51: the manifest is append-only; the last row for each clip_id is authoritative
        last = {s: {r["clip_id"]: r for r in rs} for s, rs in per.items()}
        finished = {s for s, d in last.items() if d and all(r["source_removed"] == "True" for r in d.values())}
    new = not os.path.exists(man)
    mf = open(man, "a", newline="")
    w = csv.DictWriter(mf, fieldnames=FIELDS)
    if new:
        w.writeheader()
    missing_cat = sorted(v for v in by_src if v not in cat)
    if missing_cat:
        sys.exit(f"[FATAL] {len(missing_cat)} test sources not in UCF_qwen_category.json, e.g. {missing_cat[:5]}")
    probe_csv = os.path.join(a.data_root, "manifests", "ucf_source_probe.csv")
    new_probe = not os.path.exists(probe_csv)
    pf = open(probe_csv, "a", newline="")
    pw = csv.DictWriter(pf, fieldnames=["source", "source_sha256", "container_duration_s", "fps", "decoded_frames", "decoded_end_s"])
    if new_probe:
        pw.writeheader()
    kept = set()  # sources retained in this run are not retried until the next run (no duplicate rows)
    print(f"test sources {len(by_src)}, clips {sum(len(v) for v in by_src.values())}; finished earlier {len(finished)}", flush=True)
    while True:
        verified = {}
        if os.path.exists(a.fetch_manifest):
            for r in csv.DictReader(open(a.fetch_manifest)):
                if r["status"] == "ok":
                    verified[r["stem"]] = r
        todo_src = [s for s in verified if s in by_src and s not in finished and s not in kept
                    and os.path.exists(os.path.join(a.sources, s + os.path.splitext(verified[s]["member"])[1]))]
        for vid in todo_src:
            src = os.path.join(a.sources, vid + os.path.splitext(verified[vid]["member"])[1])
            src_sha = verified[vid]["sha256"]
            info = probe(ffprobe, src, "stream=avg_frame_rate:format=duration")
            num, den = info["avg_frame_rate"].split("/")
            fps, dur = float(num) / float(den), float(info["duration"])
            nf = n_frames(ffprobe, src)
            if nf <= 0:
                print(f"[KEEP] {src} retained: decoded frame count unavailable", flush=True)
                kept.add(vid); continue
            dec_end = nf / fps
            pw.writerow(dict(source=vid, source_sha256=src_sha, container_duration_s=round(dur, 3), fps=round(fps, 3),
                             decoded_frames=nf, decoded_end_s=round(dec_end, 3))); pf.flush()
            plan = []
            for i in sorted(by_src[vid]):
                s, e = cat[vid]["timestamps"][i - 1]
                exp = round((min(e, dec_end) - s) * fps)
                out = os.path.join(out_dir, f"{vid}_{i}.mp4")
                plan.append((i, s, e, exp, out, abs(n_frames(ffprobe, out) - exp) <= a.frame_tol))
            todo = [p for p in plan if not p[5]]
            if todo:
                graph = [f"[0:v]split={len(todo)}" + "".join(f"[s{k}]" for k in range(len(todo)))]
                graph += [f"[s{k}]trim=start={s}:end={e},setpts=PTS-STARTPTS[o{k}]" for k, (i, s, e, *_) in enumerate(todo)]
                cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-filter_complex", ";".join(graph)]
                for k, p in enumerate(todo):
                    cmd += ["-map", f"[o{k}]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-threads", "4", p[4]]
                subprocess.run(cmd)
            rows, all_ok = [], True
            for i, s, e, exp, out, _ in plan:
                n = n_frames(ffprobe, out)
                status = "ok" if n >= 0 and abs(n - exp) <= a.frame_tol else ("short" if 0 < n < exp else ("long" if n > 0 else "FAIL"))
                all_ok &= status == "ok"
                rows.append(dict(clip_id=f"{vid}_{i}", source=vid, source_sha256=src_sha, source_duration_s=round(dur, 3),
                                 source_fps=round(fps, 3), start=s, end=e, end_beyond_source=e > dec_end, expected_frames=exp,
                                 frames=n, bytes=os.path.getsize(out) if n > 0 else 0, sha256=sha256(out) if n > 0 else "",
                                 status=status, method="zip-member-trim-no-seek-v2", source_removed=False))
                print(f"{status} {vid}_{i} frames {n} expected {exp}", flush=True)
            if all_ok:
                os.remove(src)
                for r in rows:
                    r["source_removed"] = True
                finished.add(vid)
            else:
                print(f"[KEEP] {src} retained: not every clip passed", flush=True)
                kept.add(vid)
            w.writerows(rows); mf.flush()
        left = [s for s in by_src if s not in finished]
        if not a.watch or not [s for s in left if s not in kept]:
            print(f"CUT_DONE finished {len(finished)} of {len(by_src)} sources; not finished {len(left)}; kept {len(kept)}", flush=True)
            break
        time.sleep(a.poll_s)
    mf.close(); pf.close()


if __name__ == "__main__":
    main()
