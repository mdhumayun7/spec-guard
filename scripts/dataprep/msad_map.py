"""Map SurveillanceVQA-589K MSAD video keys to files of the official MSAD release (Liyun1009/MSAD).

SurveillanceVQA names MSAD videos with a global number (e.g. MSAD_anomaly_videos_Explosion_16), while the
release names them per class or scenario (e.g. MSAD_anomaly/Explosion/Explosion_1.mp4). The key-to-file order
inside each group is not documented, so three candidate orders are scored against independent evidence: the
last segment end in MSAD_qwen_category.json must not exceed, and should be close to, the file duration
(frame_num / fps from video_msad_all_720.xlsx of the same release). The order is chosen per group only if it is
unambiguous; the result is written as a manifest. No video is downloaded by this script.
"""
import argparse, collections, csv, json, os, re, sys, zipfile
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def norm(stem):
    """Release naming quirks: xlsx 'restaurant&bar' vs files 'restaurant'; files 'perdestrian' (sic)."""
    return stem.replace("restaurant&bar", "restaurant").replace("perdestrian", "pedestrian")


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    sheet = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n))[0]
    rows = []
    for r in ET.fromstring(z.read(sheet)).iter("{%s}row" % NS["m"]):
        vals = {}
        for c in r.findall("m:c", NS):
            col = re.match(r"([A-Z]+)", c.get("r", "")).group(1)
            if c.get("t") == "inlineStr":
                x = "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"]))
            else:
                v = c.find("m:v", NS)
                x = v.text if v is not None else ""
                if c.get("t") == "s" and x:
                    x = ss[int(x)]
            vals[col] = x
        rows.append(vals)
    head, body = rows[0], rows[1:]
    out = {}
    for row in body:
        d = {head[c]: v for c, v in row.items() if c in head}
        stem = norm(os.path.splitext(d["videos"])[0])
        out[stem] = dict(order=len(out), frames=int(d["frame_num"]), fps=float(d["fps"]), scenario=d["scenario"])
    return out


def trailing_int(s):
    m = re.search(r"(\d+)$", s)
    return int(m.group(1)) if m else -1


def svqa_group(key):
    """Return (group, global_number) for a SurveillanceVQA MSAD key."""
    m = re.match(r"^MSAD_anomaly_videos_(.+)_(\d+)$", key)
    if m:
        return ("anomaly/" + m.group(1), int(m.group(2)))
    m = re.match(r"^MSAD_normal_testing_videos_(\d+)$", key)
    if m:
        return ("normal_testing", int(m.group(1)))
    m = re.match(r"^MSAD_normal_training_videos_(.+)_(\d+)$", key)
    if m:
        return ("normal_training/" + m.group(1), int(m.group(2)))
    return (None, None)


def file_group(path):
    p = path.split("/")
    if p[0] == "MSAD_anomaly" and len(p) == 3:
        return "anomaly/" + p[1]
    if p[0] == "MSAD_normal_testing_videos" and len(p) == 2:
        return "normal_testing"
    if p[0] == "MSAD_normal_training" and len(p) == 3:
        return "normal_training/" + p[1]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--category", required=True)
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--files", required=True, help="text file: one release path per line, with size, tab-separated")
    ap.add_argument("--test-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol-over", type=float, default=0.5, help="last segment end may exceed duration by this (s)")
    ap.add_argument("--tol-close", type=float, default=1.0, help="close means |duration - last end| <= this (s)")
    ap.add_argument("--force-order", choices=["numeric", "lexicographic", "xlsx_row"],
                    help="use this order in every group (decision recorded elsewhere); scores are still reported")
    a = ap.parse_args()

    cat = json.load(open(a.category))
    meta = read_xlsx(a.xlsx)
    files = {}
    for line in open(a.files):
        path, size = line.rstrip("\n").split("\t")
        if path.endswith(".mp4") and not path.startswith("VALU_"):
            files[path] = int(size)
    need = set()
    for s in os.listdir(a.test_dir):
        if "msad" in s.lower():
            for f in os.listdir(os.path.join(a.test_dir, s)):
                if f.endswith(".json"):
                    need.add(f[:-5].rsplit("_", 1)[0])

    keys_by_group = collections.defaultdict(list)
    for k in cat:
        g, n = svqa_group(k)
        if g is None:
            sys.exit(f"[FATAL] unparsed key {k}")
        keys_by_group[g.replace(" ", "_")].append((n, k))
    files_by_group = collections.defaultdict(list)
    for p in files:
        g = file_group(p)
        if g:
            files_by_group[g.replace(" ", "_")].append(p)

    def stem(p):
        return norm(os.path.splitext(os.path.basename(p))[0])

    orders = {
        "numeric": lambda ps: sorted(ps, key=lambda p: (trailing_int(stem(p)), stem(p))),
        "lexicographic": lambda ps: sorted(ps, key=stem),
        "xlsx_row": lambda ps: sorted(ps, key=lambda p: meta.get(stem(p), {}).get("order", 10 ** 9)),
    }
    mapping, report, fatal = {}, [], []
    for g in sorted(keys_by_group):
        ks = [k for _, k in sorted(keys_by_group[g])]
        ps = files_by_group.get(g, [])
        if len(ks) != len(ps):
            fatal.append(f"{g}: {len(ks)} keys vs {len(ps)} files")
            continue
        scores = {}
        for name, fn in orders.items():
            pairs = list(zip(ks, fn(ps)))
            over = close = missing = 0
            for k, p in pairs:
                m = meta.get(stem(p))
                if m is None:
                    missing += 1
                    continue
                dur = m["frames"] / m["fps"]
                end = max(e for _, e in cat[k]["timestamps"])
                over += end > dur + a.tol_over
                close += abs(dur - end) <= a.tol_close
            scores[name] = dict(pairs=pairs, over=over, close=close, missing=missing)
        if any(s["missing"] for s in scores.values()):
            fatal.append(f"{g}: files without xlsx metadata")
            continue
        if a.force_order:
            report.append((g, len(ks), {n: (s["over"], s["close"]) for n, s in scores.items()}, a.force_order, []))
            for k, p in scores[a.force_order]["pairs"]:
                mapping[k] = (p, a.force_order)
            continue
        valid = [n for n, s in scores.items() if s["over"] == 0 and s["missing"] == 0]
        best = max(valid, key=lambda n: scores[n]["close"]) if valid else None
        tie = [n for n in valid if best and scores[n]["close"] == scores[best]["close"]
               and dict(scores[n]["pairs"]) != dict(scores[best]["pairs"])]
        report.append((g, len(ks), {n: (s["over"], s["close"]) for n, s in scores.items()}, best, tie))
        if best is None or tie:
            fatal.append(f"{g}: no unambiguous order (valid {valid}, tie {tie})")
            continue
        for k, p in scores[best]["pairs"]:
            mapping[k] = (p, best)
    for g, n, sc, best, tie in report:
        print(f"{g:40s} n={n:3d} (over, close): {sc}  -> {best}{'  TIE ' + str(tie) if tie else ''}")
    miss_need = sorted(k for k in need if k not in mapping)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["svqa_key", "release_path", "bytes", "order", "duration_s", "last_segment_end_s", "needed_for_test"])
        for k in sorted(mapping):
            p, o = mapping[k]
            m = meta[stem(p)]
            w.writerow([k, p, files[p], o, round(m["frames"] / m["fps"], 3),
                        max(e for _, e in cat[k]["timestamps"]), k in need])
    sel = [mapping[k][0] for k in need if k in mapping]
    print(f"keys {len(cat)}, mapped {len(mapping)}; test sources needed {len(need)}, mapped {len(sel)}, "
          f"unmapped {len(miss_need)}; needed GB {sum(files[p] for p in sel) / 1e9:.2f}")
    if fatal or miss_need:
        print("[FATAL] " + "; ".join(fatal + ([f"unmapped needed: {miss_need[:10]}"] if miss_need else [])))
        sys.exit(1)
    print("MAP_OK")


if __name__ == "__main__":
    main()
