"""Fixed 100-image sample for E8. Seeded, archived, CPU only."""
import json, os, pickle, random

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
VDIR = STORE + "/data/refcoco/refcoco"
OUT = "eval/sample_ids/e8_sample.tsv"
SEED = 4  # the project's established seed

refs = pickle.load(open(VDIR + "/refs(unc).p", "rb"))
inst = json.load(open(VDIR + "/instances.json"))
ann = {a["id"]: a for a in inst["annotations"]}
cat = {c["id"]: c["name"] for c in inst["categories"]}

testA = [r for r in refs if r.get("split") == "testA"]
# one referent per image, so candidate counts are per image not per expression
by_img = {}
for r in testA:
    by_img.setdefault(r["image_id"], r)
items = sorted(by_img.items())
random.Random(SEED).shuffle(items)
items = items[:100]

os.makedirs(os.path.dirname(OUT), exist_ok=True)
n = 0
with open(OUT, "w") as f:
    f.write("image_id\tref_id\tcategory\tgt_x1\tgt_y1\tgt_x2\tgt_y2\tsentence\n")
    for img_id, r in items:
        a = ann[r["ann_id"]]
        x, y, w, h = a["bbox"]                      # COCO xywh, top-left origin
        c = cat[a["category_id"]]
        s = r["sentences"][0]["sent"].replace("\t", " ")
        f.write(f"{img_id}\t{r['ref_id']}\t{c}\t{x:.2f}\t{y:.2f}\t{x+w:.2f}\t{y+h:.2f}\t{s}\n")
        n += 1
print(f"wrote {n} rows to {OUT} (seed {SEED})")
import collections
print("category counts:", collections.Counter(
    l.split("\t")[2] for l in open(OUT).readlines()[1:]).most_common(8))
