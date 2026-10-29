import os, sys, glob
import numpy as np, torch
from PIL import Image
sys.path.insert(0, "src")
from specguard.tools.legacy.depth import DepthModel

class _D(dict):
    def __getattr__(self, k):
        v = self[k]; return _D(v) if isinstance(v, dict) else v

CFG = _D({"device":"cuda:0","depth_model": os.environ.get("DEPTH_MODEL","Intel/dpt-hybrid-midas"),"depth_center_fraction":0.5})
d = DepthModel(CFG)
f = sorted(glob.glob(os.path.expanduser("~/hpc-prog/humayun/vipergpt_store/data/coco/train2014/*.jpg")))[0]
pil = Image.open(f).convert("RGB"); W, H = pil.size
t = torch.from_numpy(np.asarray(pil).transpose(2,0,1).astype("float32"))
m = d._inverse_depth_map(t)
print("image", f.split("/")[-1], "size", (W,H))
print("map shape", None if m is None else m.shape, "expected", (H,W))
if m is not None:
    print("map min/med/max: %.4f %.4f %.4f" % (m.min(), np.median(m), m.max()))
    print("unique values:", len(np.unique(m)))
    top = m[:H//3,:].mean(); bot = m[2*H//3:,:].mean()
    print("mean top third %.4f   mean bottom third %.4f" % (top, bot))
    print("bottom>top (expected for inverse depth, floor nearer):", bot > top)
print("compute_depth whole image:", d.compute_depth(t))
