#!/usr/bin/env python
"""Build E17 sample manifests from OpenRef annotations. Opens no image.

Writes eval/sample_ids/openref_e17_{test,dev}.jsonl, one record per sample:
id, set, source, category, image (path relative to the OpenRef data dir),
width, height, expression, bbox_num, gt (list of [x0, y0, x1, y1] in pixels).
"""
import argparse, collections, hashlib, json, os, zipfile

COMPOSITIONAL = {"drone", "ground", "tcy", "tcy2", "visdrone_seq"}
TEST_CATS = ["ordinal", "multi", "single"]


def prefix(name):
    p = os.path.basename(name).split("_")[0].lower()
    return "visdrone_seq" if p.isdigit() else p


def dev_category(r):
    p, t = prefix(r["image"]), r["relation_type"]
    if p == "ordinal":
        return "ordinal"
    if p in COMPOSITIONAL and t in ("multi", "single"):
        return t
    return None


def to_xyxy(b):
    W, H = b["original_width"], b["original_height"]
    x0, y0 = b["x"] / 100.0 * W, b["y"] / 100.0 * H
    return [x0, y0, x0 + b["width"] / 100.0 * W, y0 + b["height"] / 100.0 * H]


def size_of(r):
    if r["proposal"]:
        return r["proposal"][0]["original_width"], r["proposal"][0]["original_height"]
    return None, None


def record(rid, split, source, cat, path, r):
    W, H = size_of(r)
    return {"id": rid, "set": split, "source": source, "category": cat, "image": path,
            "width": W, "height": H, "expression": r["positive"],
            "bbox_num": r["bbox_num"], "gt": [to_xyxy(b) for b in r["proposal"]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="eval/sample_ids")
    a = ap.parse_args()
    D = a.data

    test_names = set(n for n in zipfile.ZipFile(os.path.join(D, "test.zip")).namelist()
                     if not n.endswith("/"))
    img_index = collections.defaultdict(list)
    for n in zipfile.ZipFile(os.path.join(D, "images.zip")).namelist():
        if not n.endswith("/"):
            img_index[os.path.basename(n)].append(n)

    out = {"test": [], "dev": []}
    problems = collections.Counter()

    for cat in TEST_CATS:
        recs = json.load(open(os.path.join(D, "test", f"{cat}_test_labels.json")))
        pref = collections.Counter(prefix(r["image"]) for r in recs)
        print(f"test {cat}: prefixes {dict(pref)}")
        for i, r in enumerate(recs):
            p = f"test/{cat}/{r['image']}"
            if p not in test_names:
                problems["test_missing"] += 1
                continue
            out["test"].append(record(f"test:{cat}:{i:05d}", "test", "test", cat, p, r))

    for source in ["train", "val"]:
        recs = json.load(open(os.path.join(D, f"{source}.json")))
        for i, r in enumerate(recs):
            cat = dev_category(r)
            if cat is None:
                continue
            hits = img_index.get(os.path.basename(r["image"]), [])
            if len(hits) != 1:
                problems["dev_missing" if not hits else "dev_ambiguous"] += 1
                continue
            out["dev"].append(record(f"dev:{source}:{cat}:{i:05d}", "dev", source, cat,
                                     "images/" + hits[0], r))

    os.makedirs(a.out, exist_ok=True)
    for split, rows in out.items():
        path = os.path.join(a.out, f"openref_e17_{split}.jsonl")
        with open(path, "w") as f:
            for row in rows:
                f.write(json.dumps(row) + "\n")
        c = collections.Counter(r["category"] for r in rows)
        bad = sum(1 for r in rows if r["bbox_num"] != len(r["gt"]))
        sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
        print(f"{split}: {len(rows)} rows {dict(c)}  bbox_num!=len(gt): {bad}  sha256 {sha}")
    print("problems:", dict(problems) or "none")


if __name__ == "__main__":
    main()
