import os, sys, glob
import numpy as np, torch
from PIL import Image
sys.path.insert(0, "src")
from specguard.tools.modern.sam3 import SAM3Model
from specguard.tools.legacy.glip import GLIPModel

class _D(dict):
    def __getattr__(self, k):
        v = self[k]; return _D(v) if isinstance(v, dict) else v

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
f = sorted(glob.glob(STORE + "/data/coco/train2014/*.jpg"))[0]
pil = Image.open(f).convert("RGB"); W, H = pil.size
t = torch.from_numpy(np.asarray(pil).transpose(2,0,1).astype("float32"))
print("image", f.split("/")[-1], "size", (W,H))

for src in ("box", "mask"):
    m = SAM3Model(_D({"device":"cuda:0", "sam3_box_source":src}))
    for phrase in ("person", "the man on the left"):
        b = m.find(t, phrase)
        print(f"  sam3[{src:4}] '{phrase}': {len(b)} boxes, top3 scores "
              f"{[round(s,3) for s in m.last_scores[:3]]}")
        for box in b[:2]:
            print(f"      {box}   (left, lower, right, upper), H={H}")
