"""End-to-end check of the modern stack through ModuleBus."""
import os, sys
import numpy as np, torch
from PIL import Image
sys.path.insert(0, "src")
from specguard.api.vision_bus import ModuleBus

class _D(dict):
    def __getattr__(self, k):
        v = self[k]; return _D(v) if isinstance(v, dict) else v

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
rows = [l.rstrip("\n").split("\t") for l in open("eval/sample_ids/e8_sample.tsv")][1:]
img_id, _, cat, x1, y1, x2, y2, sent = rows[0]
f = f"{STORE}/data/coco/train2014/COCO_train2014_{int(img_id):012d}.jpg"
pil = Image.open(f).convert("RGB"); W, H = pil.size
t = torch.from_numpy(np.asarray(pil).transpose(2,0,1).astype("float32"))
crop_t = t[:, int(float(y1)):int(float(y2)), int(float(x1)):int(float(x2))]
print(f"image {f.split('/')[-1]} {(W,H)} | category {cat} | sentence '{sent}'")

CFG = _D({
    "paths": {"pretrained_models": STORE + "/pretrained_models"},
    "detect_thresholds": {"glip": 0.2, "sam3": 0.3},
    "load_models": {"glip": True, "clip": True, "depth": True,
                    "xvlm": False, "blip2": False, "llm_qa": False},
    "crop_larger_margin": False,
    "ratio_box_area_to_image_area": 0.0,
    "device": "cuda:0",
    "max_detections": 0,
    "find_nms_iou": 0.0,
    "stack": "modern",
})

bus = ModuleBus(CFG)
print("loaded:", sorted(bus._loaded))
print("handlers:", sorted(bus._handlers))

boxes = bus.call("find", t, cat)
print(f"find('{cat}') -> {len(boxes)} boxes; first {boxes[0] if boxes else None}")
print("verify_property(gt crop, '%s', 'standing') ->" % cat,
      bus.call("verify_property", crop_t, cat, "standing"))
print("best_text_match ->",
      bus.call("best_text_match", crop_t, [cat, "zebra", "fire hydrant"]))
if boxes:
    crops = [t[:, max(H-b[3],0):max(H-b[1],1), max(b[0],0):max(b[2],1)] for b in boxes[:5]]
    print("best_image_match over 5 crops ->", bus.call("best_image_match", crops, cat))
print("compute_depth(whole image) ->", bus.call("compute_depth", t))
print("D10 fallback simple_query ->", repr(bus.call("simple_query", t, "what is this?")))
