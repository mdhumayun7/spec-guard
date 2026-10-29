import os, sys
import numpy as np, torch
from PIL import Image
sys.path.insert(0, "src")
from specguard.tools.modern.sam3 import SAM3Model

class _D(dict):
    def __getattr__(self, k):
        v = self[k]; return _D(v) if isinstance(v, dict) else v

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
for name in ("COCO_train2014_000000581282.jpg", "COCO_train2014_000000000009.jpg"):
    f = f"{STORE}/data/coco/train2014/{name}"
    pil = Image.open(f).convert("RGB"); W, H = pil.size
    t = torch.from_numpy(np.asarray(pil).transpose(2,0,1).astype("float32"))
    print(f"\n{name}  size={(W,H)}")
    for src in ("box", "mask"):
        m = SAM3Model(_D({"device":"cuda:0", "sam3_box_source":src}))
        for phrase in ("person", "cat"):
            b = m.find(t, phrase)
            print(f"  [{src:4}] '{phrase}': {len(b)} boxes  top3 "
                  f"{[round(s,3) for s in m.last_scores[:3]]}")
            if b:
                print(f"         first box {b[0]}  (left,lower,right,upper), H={H}")
