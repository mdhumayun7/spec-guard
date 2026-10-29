import os, sys, glob, pickle
import numpy as np, torch
from PIL import Image
from transformers import Sam3Model, Sam3Processor

STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
CKPT = "facebook/sam3"

# pick a RefCOCO testA image whose annotation mentions a person-like noun
refs = pickle.load(open(STORE + "/data/refcoco/refcoco/refs(unc).p", "rb"))
pick = None
for r in refs:
    if r.get("split") != "testA":
        continue
    s = r["sentences"][0]["sent"]
    if "man" in s or "woman" in s or "person" in s:
        pick = (r, s); break
r, sent = pick
img_id = r["image_id"]
f = STORE + f"/data/coco/train2014/COCO_train2014_{img_id:012d}.jpg"
pil = Image.open(f).convert("RGB")
print("image:", f.split("/")[-1], pil.size)
print("refcoco sentence:", sent)

proc = Sam3Processor.from_pretrained(CKPT)
model = Sam3Model.from_pretrained(CKPT).to("cuda:0").eval()
print("model class :", type(model).__name__)
print("config class:", type(model.config).__name__)

for phrase in ("person", "man", "cat"):
    inputs = proc(images=pil, text=phrase, return_tensors="pt")
    inputs = {k: (v.to("cuda:0") if hasattr(v, "to") else v) for k, v in inputs.items()}
    with torch.no_grad():
        out = model(**inputs)
    fields = [k for k in dir(out) if not k.startswith("_") and k not in ("to_tuple",)]
    if phrase == "person":
        print("output fields:", fields)
    pl = getattr(out, "pred_logits", None)
    if pl is not None:
        p = pl.sigmoid().flatten()
        print(f"  '{phrase}': pred_logits {tuple(pl.shape)} | sigmoid max {p.max():.4f} "
              f"mean {p.mean():.4f} | >0.3: {(p>0.3).sum().item()} >0.05: {(p>0.05).sum().item()}")
    pres = getattr(out, "presence_logits", None)
    if pres is not None:
        print(f"      presence sigmoid: {pres.sigmoid().flatten()[:4].tolist()}")
    for th in (0.3, 0.05, 0.0):
        res = proc.post_process_object_detection(out, threshold=th,
                                                 target_sizes=[(pil.size[1], pil.size[0])])[0]
        print(f"      th={th:<5} boxes={len(res['boxes'])}"
              + (f" top score {res['scores'].max().item():.4f}" if len(res['boxes']) else ""))
