"""Cut the SurveillanceVQA-589K MEVA test clips from s3://mevadata-public-01/drop-4-hadcv22/.

Mapping, verified 2026-12-12: category entry <date>_<hour>_<N> is the N-th .avi of the drop
sorted by basename (1-based); clip <entry>_<i> is timestamps[i-1] of that entry (1-based).
Writes clips/MEVA/<clip_id>.mp4 (H.264 veryfast, CRF 23, no audio) and manifests/meva_test_clips.csv.
Resumes: a clip whose duration already matches is not cut again.
Usage: python scripts/dataprep/svqa_cut_meva.py --data-root <dir> --ffmpeg-bin <dir>
"""
import argparse, csv, hashlib, json, os, subprocess, sys, urllib.parse, urllib.request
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


def duration(ffprobe, path):
    out = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return -1.0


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
    ap.add_argument("--tolerance", type=float, default=0.25)
    a = ap.parse_args()
    ffmpeg, ffprobe = os.path.join(a.ffmpeg_bin, "ffmpeg"), os.path.join(a.ffmpeg_bin, "ffprobe")
    cat = json.load(open(os.path.join(a.data_root, "github/6_find_normal_abnormal/output/MEVA_qwen_category.json")))
    tdir = os.path.join(a.data_root, "github/7_qwen_max_caption_to_qa/split/test_datasets/extracted/test_datasets")
    clips = sorted({(f[:-5].rsplit("_", 1)[0], int(f[:-5].rsplit("_", 1)[1]))
                    for s in ("MEVA_normal", "MEVA_abnormal")
                    for f in os.listdir(os.path.join(tdir, s)) if f.endswith(".json")})
    vids = list_drop()
    out_dir = os.path.join(a.data_root, "clips", "MEVA")
    man_dir = os.path.join(a.data_root, "manifests")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(man_dir, exist_ok=True)
    rows, cut, skipped, short, failed = [], 0, 0, 0, 0
    for vid, i in clips:
        key = vids[int(vid.rsplit("_", 1)[1]) - 1]
        s, e = cat[vid]["timestamps"][i - 1]
        exp = round(e - s, 3)
        out = os.path.join(out_dir, f"{vid}_{i}.mp4")
        got = duration(ffprobe, out) if os.path.exists(out) else -1.0
        if got >= 0 and abs(got - exp) <= a.tolerance:
            skipped += 1
        else:
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", str(s), "-i", BUCKET + key,
                                "-t", str(exp), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                                "-threads", "4", out])
            got = duration(ffprobe, out) if r.returncode == 0 and os.path.exists(out) else -1.0
            cut += got > 0
        if got > 0 and abs(got - exp) <= a.tolerance:
            status = "ok"
        elif got > 0:
            status = "short"
            short += 1
        else:
            status = "FAIL"
            failed += 1
        rows.append(dict(clip_id=f"{vid}_{i}", source_key=key, start=s, end=e, expected_s=exp, got_s=round(got, 3),
                         bytes=os.path.getsize(out) if got > 0 else 0,
                         sha256=sha256(out) if got > 0 else "", status=status))
        print(f"{status} {vid}_{i} expected {exp} got {round(got, 3)}", flush=True)
    path = os.path.join(man_dir, "meva_test_clips.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"clips {len(clips)} cut {cut} skipped {skipped} short {short} failed {failed} manifest {path}")


if __name__ == "__main__":
    main()
