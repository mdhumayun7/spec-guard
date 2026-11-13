import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from openref_score import iou, match, f1, clip, score_sample

def eq(a, b, msg): assert abs(a - b) < 1e-9, (msg, a, b)

# IoU
eq(iou([0,0,10,10],[0,0,10,10]), 1.0, "identical")
eq(iou([0,0,10,10],[5,0,15,10]), 50/150, "half overlap")
eq(iou([0,0,10,10],[10,0,20,10]), 0.0, "touching")
# matching
assert match([[0,0,10,10]], [[0,0,10,10]]) == (1,0,0)
assert match([[0,0,10,10]], []) == (0,0,1)
assert match([], [[0,0,10,10]]) == (0,1,0)
assert match([[0,0,10,10]], [[0,0,10,10],[0,0,10,10]]) == (1,1,0), "one-to-one"
assert match([[0,0,10,10],[20,0,30,10]], [[0,0,10,10]]) == (1,0,1)
assert match([[0,0,10,10]], [[5,0,15,10]]) == (0,1,1), "IoU 0.33 below thr"
# exactly 0.5: [0,0,10,10] vs [0,0,10,20] -> 100/200
assert match([[0,0,10,10]], [[0,0,10,20]]) == (1,0,0), "IoU exactly 0.5 counts"
# greedy picks highest IoU first
g = [[0,0,10,10],[2,0,12,10]]; p = [[1,0,11,10]]
assert match(g, p) == (1,0,1)
# F1
eq(f1(1,0,0), 1.0, "f1 perfect"); eq(f1(1,1,0), 2/3, "f1 one fp"); eq(f1(0,0,1), 0.0, "f1 miss")
eq(f1(3,2,1), 6/9, "f1 mixed")
# clipping: box fully outside -> zero area -> unmatched GT
row = {"id":"x","category":"multi","width":500,"height":733,
       "gt":[[558.9,517.9,617.9,670.7],[0,0,50,50]]}
s = score_sample(row, [[0,0,50,50]])
assert (s["tp"], s["fp"], s["fn"]) == (1,0,1), s
# reversed coords normalised
assert clip([10,10,0,0], 100, 100) == [0,0,10,10]
# percent->pixel conversion matches manifest builder
def to_xyxy(b):
    W,H=b["original_width"],b["original_height"]; x0,y0=b["x"]/100*W,b["y"]/100*H
    return [x0,y0,x0+b["width"]/100*W,y0+b["height"]/100*H]
eq(to_xyxy({"x":50,"y":25,"width":10,"height":20,"original_width":800,"original_height":400})[2], 480.0, "conv")

# end-to-end CLI with a missing prediction and per-category CI
d = tempfile.mkdtemp()
man = os.path.join(d,"m.jsonl"); pr = os.path.join(d,"p.jsonl"); out = os.path.join(d,"s.json")
rows = [{"id":"a","category":"ordinal","width":100,"height":100,"gt":[[0,0,10,10]]},
        {"id":"b","category":"ordinal","width":100,"height":100,"gt":[[0,0,10,10]]},
        {"id":"c","category":"multi","width":100,"height":100,"gt":[[0,0,10,10],[50,50,60,60]]}]
open(man,"w").write("".join(json.dumps(r)+"\n" for r in rows))
open(pr,"w").write(json.dumps({"id":"a","boxes":[[0,0,10,10]]})+"\n"+json.dumps({"id":"c","boxes":[[0,0,10,10],[80,80,90,90]]})+"\n")
subprocess.check_call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),"openref_score.py"),
    "--manifest",man,"--pred",pr,"--out",out,"--draws","200"], stdout=subprocess.DEVNULL)
s = json.load(open(out))
eq(s["categories"]["ordinal"]["f1"], 50.0, "ordinal mean f1")
eq(s["categories"]["multi"]["f1"], 50.0, "multi f1 = 2*1/(2+1+1)")
assert s["missing_predictions"] == 1
# duplicate id must abort
open(pr,"a").write(json.dumps({"id":"a","boxes":[]})+"\n")
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),"openref_score.py"),
    "--manifest",man,"--pred",pr,"--out",out], capture_output=True)
assert r.returncode != 0 and b"ABORT" in r.stderr
print("ALL SCORER TESTS PASSED")
