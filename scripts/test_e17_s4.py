import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openref_execute as ex
import make_c5l_prompt as mk

class P:  # ImagePatch stand-in, bottom-left origin
    def __init__(s, l, lo, r, u): s.left, s.lower, s.right, s.upper = l, lo, r, u

H = 100
assert ex.convert(P(10, 70, 30, 90), None, H) == ("patch", [[10.0, 10.0, 30.0, 30.0]], 1, 0)
k, b, n, d = ex.convert([P(0, 90, 10, 100), "x", P(50, 0, 60, 10)], None, H)
assert (k, n, d) == ("list", 3, 1) and b == [[0.0, 0.0, 10.0, 10.0], [50.0, 90.0, 60.0, 100.0]], b
assert ex.convert([], None, H) == ("list", [], 0, 0)
assert ex.convert(None, "TimeoutError: x", H)[0:2] == ("error", [])
assert ex.convert("yes", None, H)[0:2] == ("str", [])
assert ex.convert(True, None, H)[0:2] == ("bool", [])
assert ex.convert(None, None, H)[0:2] == ("none", [])

# prompt builder: one paragraph replaced, rest byte-identical, guards fire
src = "HEAD\n" + mk.OLD + "TAIL\nQuery: INSERT_QUERY_HERE\n"
out = mk.build(src)
assert out.startswith("HEAD\n") and out.endswith("TAIL\nQuery: INSERT_QUERY_HERE\n")
assert "List[ImagePatch]" in out and "or a list" not in out
try:
    mk.build("no paragraph here INSERT_QUERY_HERE"); raise AssertionError("guard did not fire")
except SystemExit:
    pass
print("ALL E17 S4 TESTS PASSED")
