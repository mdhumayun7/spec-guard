import os, sys, pickle, json
import numpy as np, torch
from PIL import Image
from transformers import AutoModel, AutoProcessor

CKPT = "google/siglip2-so400m-patch14-384"
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")

rows = [l.rstrip("\n").split("\t") for l in open("eval/sample_ids/e8_sample.tsv")][1:]
img_id, _, cat, x1, y1, x2, y2, sent = rows[0]
f = f"{STORE}/data/coco/train2014/COCO_train2014_{int(img_id):012d}.jpg"
pil = Image.open(f).convert("RGB")
crop = pil.crop((float(x1), float(y1), float(x2), float(y2)))
print("image:", f.split("/")[-1], pil.size, "| category:", cat, "| sentence:", sent)
print("gt crop size:", crop.size)

proc = AutoProcessor.from_pretrained(CKPT)
model = AutoModel.from_pretrained(CKPT).to("cuda:0").eval()
print("model:", type(model).__name__, "| logit_scale:",
      float(model.logit_scale.exp()), "| logit_bias:", float(model.logit_bias))

texts = [f"a photo of a {cat}", "a photo of a zebra", "a photo of a fire hydrant"]
for pad in [True, "max_length"]:
    try:
        inputs = proc(text=texts, images=crop, padding=pad, return_tensors="pt")
        ids = inputs["input_ids"]
        inputs = {k: v.to("cuda:0") for k, v in inputs.items()}
        with torch.no_grad():
            out = model(**inputs)
        lg = out.logits_per_image[0].float().cpu()
        print(f"\npadding={str(pad):11} input_ids={tuple(ids.shape)}")
        for t, l in zip(texts, lg):
            print(f"   logit {l:8.3f}  sigmoid {torch.sigmoid(l):.4f}  softmax-rank  {t}")
    except Exception as e:
        print(f"\npadding={str(pad):11} -> {type(e).__name__}: {e}")
