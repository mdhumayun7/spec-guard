import sys, csv, json
sys.path.insert(0, "/home/mazaveri/hpc-prog/humayun/vipergpt/src")
from vipergpt_repro.eval.codegen_analysis import load_queries

ROOT = "/home/mazaveri/hpc-prog/humayun/vipergpt_store/data"
for ver, tag, split in [("refcoco", "refcoco", "testA"), ("refcoco+", "refcocop", "testA"), ("refcocog", "refcocog", "test")]:
    q = load_queries(ROOT, ver, split, None)
    b0 = [json.loads(l) for l in open("exp/programs/b0_%s_%s_full.jsonl" % (tag, split))]
    assert len(q) == len(b0), (ver, len(q), len(b0))
    bad = [i for i in range(len(q)) if q[i]["query"] != b0[i]["query"]]
    assert not bad, (ver, bad[:5])
    out = "eval/sample_ids/%s_%s_full_fileorder.tsv" % (tag, split)
    with open(out, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["index", "ref_id", "query"])
        for i, x in enumerate(q):
            w.writerow([i, x["ref_id"], x["query"]])
    print(ver, len(q), "rows, query order matches B0 programs ->", out)
