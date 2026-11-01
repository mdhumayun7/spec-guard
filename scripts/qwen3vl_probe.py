"""Calibrate the Qwen3-VL box convention before any baseline run.

Three candidates: absolute pixels on the original image, absolute pixels on the
processor-resized image, and normalised 0-1000. All three are scored on the
same 100 samples so the convention is decided by evidence, as the depth sign
was. Guessing it wrong yields an exactly-zero table, the failure signature this
project treats as a coordinate bug.
"""
import ast, json, os, re
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

CKPT = "Qwen/Qwen3-VL-8B-Instruct"
STORE = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")

proc = AutoProcessor.from_pretrained(CKPT)
model = AutoModelForImageTextToText.from_pretrained(
    CKPT, dtype=torch.bfloat16, device_map="cuda:0").eval()
print("model:", type(model).__name__, "| processor:", type(proc).__name__)

def iou(a, b):
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2-ix1) * max(0.0, iy2-iy1)
    ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter/ua if ua > 0 else 0.0

def parse_box(txt):
    t = re.sub(r"```(?:json)?", "", txt).replace("```", "").strip()
    obj = None
    for loader in (json.loads, ast.literal_eval):
        try:
            obj = loader(t); break
        except Exception:
            pass
    if obj is None:
        m = re.search(r"\[\s*\d+(?:\.\d+)?(?:\s*,\s*\d+(?:\.\d+)?){3}\s*\]", t)
        return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m.group())] if m else None
    if isinstance(obj, dict):
        obj = [obj]
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        for k in ("bbox_2d", "bbox", "box", "bbox_xyxy"):
            if k in obj[0]:
                return [float(v) for v in obj[0][k]]
        return None
    if isinstance(obj, list) and len(obj) == 4 and all(isinstance(v, (int, float)) for v in obj):
        return [float(v) for v in obj]
    return None

rows = [l.rstrip("\n").split("\t") for l in open("eval/sample_ids/e8_sample.tsv")][1:]
res = {"orig": 0, "resized": 0, "norm1000": 0}
parsed = 0
samples = []
for i, (img_id, ref_id, cat, x1, y1, x2, y2, sent) in enumerate(rows):
    f = f"{STORE}/data/coco/train2014/COCO_train2014_{int(img_id):012d}.jpg"
    pil = Image.open(f).convert("RGB"); W, H = pil.size
    gt = (float(x1), float(y1), float(x2), float(y2))
    msgs = [{"role": "user", "content": [
        {"type": "image", "image": pil},
        {"type": "text",
         "text": f"Locate {sent}. Report bbox coordinates in JSON format."}]}]
    inputs = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                      return_dict=True, return_tensors="pt").to("cuda:0")
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=96, do_sample=False)
    txt = proc.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    grid = inputs.get("image_grid_thw")
    rh = rw = None
    if grid is not None:
        g = grid[0].tolist()
        ps = getattr(getattr(proc, "image_processor", None), "patch_size", 16) or 16
        rh, rw = g[1]*ps, g[2]*ps
    if i < 4:
        print(f"  [{i}] '{sent}' -> {txt[:120]!r}")
        print(f"       orig {(W,H)}  resized {(rw,rh)}")
    b = parse_box(txt)
    if b is None:
        continue
    parsed += 1
    cands = {"orig": b,
             "norm1000": [b[0]/1000*W, b[1]/1000*H, b[2]/1000*W, b[3]/1000*H]}
    if rw:
        cands["resized"] = [b[0]/rw*W, b[1]/rh*H, b[2]/rw*W, b[3]/rh*H]
    for k, v in cands.items():
        res[k] += 1 if iou(v, gt) >= 0.5 else 0
    samples.append({"sent": sent, "raw": txt[:200], "box": b, "gt": gt,
                    "orig": [W, H], "resized": [rw, rh]})

n = len(rows)
print(f"\nparsed {parsed}/{n}")
for k, v in res.items():
    print(f"  {k:<9} acc@0.5 = {100.0*v/n:5.1f}   ({v}/{n})")
os.makedirs("results/phase2a_qwen3vl", exist_ok=True)
json.dump({"n": n, "parsed": parsed, "acc": res, "samples": samples[:20]},
          open("results/phase2a_qwen3vl/convention_probe.json", "w"), indent=1)
print("wrote results/phase2a_qwen3vl/convention_probe.json")
