"""
eval/check_programs.py
Pre-flight check of a generated programs.jsonl before any GPU time is spent on it.
usage: python eval/check_programs.py <programs.jsonl> <refcoco|refcoco+|refcocog>
exit 0 = ready, exit 1 = not ready. Prints one line. Reads files only.
"""
import csv, json, sys

MANIFEST = {"refcoco": "eval/sample_ids/refcoco_testA_full_fileorder.tsv",
            "refcoco+": "eval/sample_ids/refcocop_testA_full_fileorder.tsv", "refcocog": "eval/sample_ids/refcocog_test_full_fileorder.tsv"}


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in MANIFEST:
        fail("usage: check_programs.py <programs.jsonl> <refcoco|refcoco+|refcocog>")
    path, ds = sys.argv[1], sys.argv[2]
    with open(MANIFEST[ds], newline="") as f:
        rd = csv.reader(f, delimiter="\t")
        next(rd)
        want = [row[2] for row in rd]
    progs = []
    with open(path) as f:
        for i, line in enumerate(f):
            try:
                progs.append(json.loads(line))
            except Exception:
                fail("bad json at line %d" % (i + 1))
    if len(progs) != len(want):
        fail("count %d, expected %d" % (len(progs), len(want)))
    bad = [i for i in range(len(want)) if progs[i].get("query") != want[i]]
    if bad:
        fail("query differs from manifest at %d indices, first %d" % (len(bad), bad[0]))
    nonempty = sum(1 for p in progs if isinstance(p.get("program"), str) and p["program"].strip())
    parses = sum(1 for p in progs if p.get("parses"))
    print("OK n=%d nonempty_programs=%d parses=%d" % (len(progs), nonempty, parses))


if __name__ == "__main__":
    main()
