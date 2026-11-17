"""E6 (D35): the vlm find() contract. CPU only, no model.

1. 0-1000 boxes -> bottom-left pixel boxes: scaling, corner order, clipping, dropping.
2. End to end through ImagePatch with the D34 crop: the box crops the object's pixels,
   at the root and in a nested find on a crop; an unflipped box would not.
3. Output order kept, scores 1/(1+i).
4. Cache: one generation per (image, argument); persisted; partial line dropped; lock.
5. Prompt, token limit and checkpoint are the frozen S1 ones.
"""
import os, sys, tempfile
from pathlib import Path
import torch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from specguard.api.image_patch import ImagePatch  # noqa: E402
from specguard.tools.modern import qwen3vl_find as qf  # noqa: E402
from openref_execute import to_box  # noqa: E402

# 5. frozen S1 settings
assert qf.S1.PROMPT == 'Locate every object that matches the description "{expr}". Report bbox coordinates in JSON format.'
assert qf.S1.MAX_NEW == 1536 and qf.S1.CKPT == "Qwen/Qwen3-VL-8B-Instruct"

# 1. conversion
W, H = 200, 100
assert qf.to_bottom_left([[200, 100, 400, 300]], W, H) == [(40, 70, 80, 90)]
assert qf.to_bottom_left([[400, 300, 200, 100]], W, H) == [(40, 70, 80, 90)]
assert qf.to_bottom_left([[-50, -10, 1200, 1100]], W, H) == [(0, 0, 200, 100)]
assert qf.to_bottom_left([[500, 500, 502, 900]], W, H) == []
assert qf.to_bottom_left(None, W, H) == [] and qf.to_bottom_left([], W, H) == []


def make(cache=None, answers=None):
    f = qf.Qwen3VLFind({"vlm_find_cache": cache})
    calls = []

    def gen(pil, name):
        calls.append((pil.size, name))
        return {"boxes_1000": answers[(pil.size, name)], "parsed": True,
                "n_new_tokens": 10, "hit_max_new": False, "raw": ""}
    f._generate = gen
    return f, calls


class Bus:
    def __init__(self, f):
        self.f = f

    def call(self, name, img, *a):
        assert name == "find", name
        return self.f.find(img, *a)


red = lambda p: float(p.cropped_image[0].mean())

# 2a. root find: object in array rows 10..30, columns 40..80
img = torch.zeros(3, H, W)
img[0, 10:30, 40:80] = 255.0
f, _ = make(answers={((200, 100), "peach"): [[200, 100, 400, 300]]})
ch = ImagePatch(img, bus=Bus(f)).find("peach")[0]
assert (ch.left, ch.lower, ch.right, ch.upper) == (40, 70, 80, 90)
assert red(ch) == 255.0, red(ch)
assert to_box(ch, H) == [40.0, 10.0, 80.0, 30.0]
assert red(ImagePatch(img, 40, 10, 80, 30)) == 0.0   # an unflipped box crops the wrong rows

# 2b. nested find: only the top half of the object is red
img2 = torch.zeros(3, H, W)
img2[0, 10:20, 40:80] = 255.0
f2, _ = make(answers={((200, 100), "box"): [[200, 100, 400, 300]],
                      ((40, 20), "top"): [[0, 0, 1000, 500]]})
c2 = ImagePatch(img2, bus=Bus(f2)).find("box")[0]
g = c2.find("top")[0]
assert (g.left, g.lower, g.right, g.upper) == (40, 80, 80, 90), (g.left, g.lower, g.right, g.upper)
assert red(g) == 255.0, red(g)

# 3. order and scores
f3, _ = make(answers={((200, 100), "x"): [[500, 0, 600, 100], [0, 0, 100, 100], [800, 800, 900, 900]]})
assert f3.find(img, "x") == [(100, 90, 120, 100), (0, 90, 20, 100), (160, 10, 180, 20)]
assert f3.last_scores == [1.0, 0.5, 1 / 3]

# 4. cache and lock
cp = os.path.join(tempfile.mkdtemp(), "c.jsonl")
f4, calls4 = make(cache=cp, answers={((200, 100), "peach"): [[200, 100, 400, 300]]})
f4.find(img, "peach"); f4.find(img, "peach")
assert len(calls4) == 1 and f4.n_cache_hits == 1
try:
    qf.Qwen3VLFind({"vlm_find_cache": cp})
    raise AssertionError("lock not enforced")
except RuntimeError:
    pass
f4.close()
with open(cp, "a") as fh:
    fh.write('{"key": "trunc')
f5, calls5 = make(cache=cp, answers={})
assert f5.find(img, "peach") == [(40, 70, 80, 90)] and calls5 == []
txt = open(cp).read()
assert txt.count("\n") == 1 and "trunc" not in txt
f5.close()
img_b = img.clone(); img_b[1, 0, 0] = 1.0
f6, calls6 = make(cache=cp, answers={((200, 100), "peach"): [[0, 0, 1000, 1000]]})
f6.find(img_b, "peach")
assert len(calls6) == 1
f6.close()
print("E6 VLM FIND TESTS PASSED")
