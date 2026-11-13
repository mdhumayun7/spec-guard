import os, sys, json, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from openref_qwen3vl import parse_boxes, load_done
assert parse_boxes('```json\n[{"bbox_2d": [10, 20, 30, 40], "label": "a"}]\n```') == [[10,20,30,40]]
assert parse_boxes('[{"bbox_2d": [1,2,3,4]}, {"bbox_2d": [5,6,7,8]}]') == [[1,2,3,4],[5,6,7,8]]
assert parse_boxes('{"bbox_2d": [1,2,3,4]}') == [[1,2,3,4]]
assert parse_boxes('[1, 2, 3, 4]') == [[1,2,3,4]]
assert parse_boxes('[[1,2,3,4],[5,6,7,8]]') == [[1,2,3,4],[5,6,7,8]]
# truncated output: recover complete boxes only
assert parse_boxes('[{"bbox_2d": [1,2,3,4]}, {"bbox_2d": [5,6,7,8]}, {"bbox_2d": [9,10') == [[1,2,3,4],[5,6,7,8]]
assert parse_boxes('[]') == []
assert parse_boxes('no object here') is None
assert parse_boxes('[{"label": "x"}]') == []
# resume truncation
d = tempfile.mkdtemp(); p = os.path.join(d, "x.jsonl")
open(p, "w").write(json.dumps({"id": "a"}) + "\n" + json.dumps({"id": "b"}) + "\n" + '{"id": "c", "bo')
done = load_done(p)
assert set(done) == {"a", "b"}, done
assert open(p).read().endswith('"b"}\n')
print("ALL S1 PARSER TESTS PASSED")
