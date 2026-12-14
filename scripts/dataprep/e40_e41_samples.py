"""E40 link 2 and E41 samples (registered c9f9e9c, amendment 1). Deterministic; login node; no GPU."""
import csv, glob, hashlib, json, random, re
from pathlib import Path

D = "/home/mazaveri/hpc-prog/humayun/Dessertation/data"
NEXT_CSV = f"{D}/nextgqa/official/datasets/nextgqa/test.csv"
NEXT_VID = f"{D}/nextgqa/mirror"
SVQA = f"{D}/surveillancevqa/github/7_qwen_max_caption_to_qa/split/test_datasets/extracted"
CLIPS = f"{D}/surveillancevqa/clips/MEVA_v2"
MEVA_MAN = "eval/sample_ids/svqa_meva_test_clips_v2.csv"
OUT = Path("eval/sample_ids")
N_LINK2 = 50

COCO = ["person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat", "traffic light",
        "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow",
        "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
        "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard",
        "tennis racket", "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
        "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
        "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse", "remote", "keyboard",
        "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator", "book", "clock", "vase", "scissors",
        "teddy bear", "hair drier", "toothbrush"]
assert len(COCO) == 80 and len(set(COCO)) == 80
IRREG = {"person": ["people", "persons"], "bus": ["buses"], "sheep": [], "skis": [], "scissors": [],
         "knife": ["knives"], "mouse": ["mice"], "wine glass": ["wine glasses"], "sandwich": ["sandwiches"],
         "couch": ["couches"], "bench": ["benches"], "toothbrush": ["toothbrushes"], "hair drier": ["hair driers"],
         "tv": ["tvs"], "sports ball": ["sports balls"]}
FORMS = {}
for n in COCO:
    FORMS[n] = n
    for p in IRREG.get(n, [n + "s"]):
        FORMS[p] = n
PAT = re.compile(r"\b(" + "|".join(re.escape(f) for f in sorted(FORMS, key=len, reverse=True)) + r")\b")
PERSON = ["person", "people", "man", "men", "woman", "women", "pedestrian", "pedestrians", "individual",
          "individuals", "boy", "girl", "child", "someone", "somebody"]
PPAT = re.compile(r"\b(" + "|".join(PERSON) + r")\b")

def prompts(texts):
    out = []
    for t in texts:
        for m in PAT.finditer(t.lower()):
            c = FORMS[m.group(1)]
            if c not in out:
                out.append(c)
            if len(out) == 2:
                return out
    return out

def svqa_questions(cid):
    files = sorted(glob.glob(f"{SVQA}/*/MEVA_*/{cid}.json"))
    qs = []
    for f in files:
        d = json.load(open(f))
        for k in sorted(d):
            qs += [it["Q"] for it in d[k] if isinstance(it, dict) and "Q" in it]
    return files, qs

# NExT-GQA
rows = list(csv.DictReader(open(NEXT_CSV)))
nq = {}
for r in rows:
    nq.setdefault(r["video_id"], []).append(r["question"])
vids = sorted(nq); random.Random(4).shuffle(vids)
index = {Path(p).stem: p for p in glob.glob(f"{NEXT_VID}/**/*.mp4", recursive=True)}
assert index, f"no .mp4 under {NEXT_VID}"
next_rows, next_skipped = [], 0
for rank, v in enumerate(vids):
    pr = prompts(nq[v])
    if not pr:
        next_skipped += 1
        continue
    assert v in index, f"video {v} missing from mirror"
    next_rows.append({"draw_rank": rank, "video_id": v, "path": index[v], "prompts": "|".join(pr), "n_questions": len(nq[v])})
    if len(next_rows) == N_LINK2:
        break

# MEVA
man = list(csv.DictReader(open(MEVA_MAN)))
cids = sorted(r["clip_id"] for r in man)
assert len(cids) == 412
mq = {}
for c in cids:
    files, qs = svqa_questions(c)
    assert files and qs, f"no questions for {c}"
    mq[c] = (files, qs)
draw = list(cids); random.Random(4).shuffle(draw)
meva_rows, meva_skipped = [], 0
for rank, c in enumerate(draw):
    pr = prompts(mq[c][1])
    if not pr:
        meva_skipped += 1
        continue
    meva_rows.append({"draw_rank": rank, "clip_id": c, "path": f"{CLIPS}/{c}.mp4", "prompts": "|".join(pr), "n_questions": len(mq[c][1])})
    if len(meva_rows) == N_LINK2:
        break

# E41 labels, all 412 clips
e41 = []
for c in cids:
    words = sorted({m.group(1) for q in mq[c][1] for m in PPAT.finditer(q.lower())})
    e41.append({"clip_id": c, "path": f"{CLIPS}/{c}.mp4", "person_positive": int(bool(words)),
                "matched_words": "|".join(words), "n_questions": len(mq[c][1]), "n_files": len(mq[c][0])})

def write(name, recs):
    p = OUT / name
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    return p
outs = [write("e40_link2_nextgqa.csv", next_rows), write("e40_link2_meva.csv", meva_rows), write("e41_meva_person_labels.csv", e41)]
cp = OUT / "e40_coco_names.json"
cp.write_text(json.dumps({"coco_80": COCO, "forms": FORMS, "person_words_e41": PERSON}, indent=1))
outs.append(cp)
sha = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in outs}
(OUT / "e40_e41_samples_sha256.json").write_text(json.dumps(sha, indent=1))

def dist(recs):
    c = {}
    for r in recs:
        for p in r["prompts"].split("|"):
            c[p] = c.get(p, 0) + 1
    return dict(sorted(c.items(), key=lambda x: -x[1]))
print("NExT-GQA link 2:", len(next_rows), "videos; skipped for no COCO match:", next_skipped)
print("  prompts:", dist(next_rows))
print("MEVA link 2:", len(meva_rows), "clips; skipped:", meva_skipped)
print("  prompts:", dist(meva_rows))
print("  'orange' prompts:", sum("orange" in r["prompts"].split("|") for r in next_rows + meva_rows))
pp = sum(r["person_positive"] for r in e41)
print("E41: person-positive", pp, "of", len(e41), "| unlabelled", len(e41) - pp, "| abnormal clips with 2 files:", sum(r["n_files"] == 2 for r in e41))
print("smoke clip 2018-03-08_10_1_4:", [r for r in e41 if r["clip_id"] == "2018-03-08_10_1_4"][0]["matched_words"])
print("sha256:", json.dumps(sha, indent=1))
