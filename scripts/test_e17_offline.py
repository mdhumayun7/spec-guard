import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
root = tempfile.mkdtemp()
os.makedirs(f"{root}/scripts"); os.makedirs(f"{root}/eval/sample_ids"); os.makedirs(f"{root}/results/e17/sam3_pass")
for f in ["e17_offline.py", "openref_score.py", "ordinal_template.py"]:
    shutil.copy(os.path.join(HERE, f), f"{root}/scripts/{f}")
B = lambda x, y: [x, y, x + 10, y + 10]
man, cands = [], []
# ordinal: 3 persons in a row, ask second from left
man.append({"id": "o1", "category": "ordinal", "width": 100, "height": 100, "gt": [B(40, 0)]})
cands.append({"id": "o1", "category": "ordinal", "W": 100, "H": 100,
  "full": {"boxes": [B(0, 0)], "scores": [0.9]},
  "template": {"noun": "person", "clauses": [["left", 2, None]]},
  "noun": {"boxes": [B(80, 0), B(0, 0), B(40, 0), B(41, 0)], "scores": [0.9, 0.8, 0.7, 0.35]}})
# multi: two targets, detector has both at 0.8 and a false one at 0.35
man.append({"id": "m1", "category": "multi", "width": 100, "height": 100, "gt": [B(0, 0), B(50, 50)]})
cands.append({"id": "m1", "category": "multi", "W": 100, "H": 100,
  "full": {"boxes": [B(0, 0), B(50, 50), B(80, 80)], "scores": [0.8, 0.8, 0.35]}})
man.append({"id": "s1", "category": "single", "width": 100, "height": 100, "gt": [B(20, 20)]})
cands.append({"id": "s1", "category": "single", "W": 100, "H": 100,
  "full": {"boxes": [B(20, 20)], "scores": [0.95]}})
for s in ["dev", "test"]:
    open(f"{root}/eval/sample_ids/openref_e17_{s}.jsonl", "w").write("".join(json.dumps(m) + "\n" for m in man))
    open(f"{root}/results/e17/sam3_pass/{s}_cands.jsonl", "w").write("".join(json.dumps(c) + "\n" for c in cands))
out = subprocess.run([sys.executable, f"{root}/scripts/e17_offline.py", "--select"], capture_output=True, text=True)
assert out.returncode == 0, out.stderr
sel = json.load(open(f"{root}/results/e17/selection.json"))
# tau 0.3 keeps the false multi box (F1 0.8); tau 0.4 removes it (F1 1.0) -> 0.4 chosen
assert sel["tau"] == 0.4, sel["tau"]
# at tau 0.4 the duplicate person at 0.35 is gone, so ordinal correct for every alpha -> earliest
assert sel["alpha"] == 0.3 and sel["nms"] == 0.0, sel
out = subprocess.run([sys.executable, f"{root}/scripts/e17_offline.py", "--apply", "--set", "test"], capture_output=True, text=True)
assert out.returncode == 0, out.stderr
p = [json.loads(l) for l in open(f"{root}/results/e17/s3_rule/test_preds.jsonl")]
assert len(p) == 1 and p[0]["boxes"] == [B(40, 0)], p
p = {json.loads(l)["id"]: json.loads(l) for l in open(f"{root}/results/e17/s2_b0_all/test_preds.jsonl")}
assert len(p["m1"]["boxes"]) == 2
p = {json.loads(l)["id"]: json.loads(l) for l in open(f"{root}/results/e17/s2_b0_top1/test_preds.jsonl")}
assert p["m1"]["boxes"] == [B(0, 0)]
print("ALL E17 OFFLINE TESTS PASSED")
