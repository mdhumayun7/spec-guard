#!/usr/bin/env python
"""E33: Qwen3-VL-8B with a prompt that states that an empty answer is allowed (registered; docs/experiments.md).

Identical to the S1 condition of E17 and E30 (checkpoint, greedy decoding, max_new_tokens, parser,
0-1000 to pixel scaling, RGB conversion) except for one added sentence in the prompt:
  S1:  Locate every object that matches the description "{expr}". Report bbox coordinates in JSON format.
  S1E: Locate every object that matches the description "{expr}". If no object in the image matches the
       description, answer with an empty list []. Report bbox coordinates in JSON format.
Rows are sharded by position (row i goes to shard i mod n) and resume from their output file.
Usage: python scripts/e33_vlm_prompt.py --split testA --shard 0 --nshards 1
"""
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import openref_qwen3vl as s1  # noqa: E402

PROMPT_S1E = ('Locate every object that matches the description "{expr}". If no object in the image matches the '
              'description, answer with an empty list []. Report bbox coordinates in JSON format.')
assert PROMPT_S1E.replace(" If no object in the image matches the description, answer with an empty list [].", "") == s1.PROMPT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, choices=["testA", "testB", "conf"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="smoke test only")
    a = ap.parse_args()
    man = "e32_grefcoco_conf.jsonl" if a.split == "conf" else f"e30_grefcoco_{a.split}.jsonl"
    rows = [json.loads(l) for l in open(REPO / "eval/sample_ids" / man)]
    rows = [r for i, r in enumerate(rows) if i % a.nshards == a.shard][: a.limit or None]
    out = REPO / f"results/e33/runs/e33_{a.split}_shard{a.shard}of{a.nshards}{'_smoke' if a.limit else ''}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        good = []
        for l in open(out):
            try:
                done.add(json.loads(l)["id"]); good.append(l if l.endswith("\n") else l + "\n")
            except (json.JSONDecodeError, KeyError):
                pass
        out.write_text("".join(good))
    print(f"e33 {a.split} shard {a.shard}/{a.nshards}: {len(rows)} rows, {len(done)} done -> {out}", flush=True)
    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoProcessor
    proc = AutoProcessor.from_pretrained(s1.CKPT)
    model = AutoModelForImageTextToText.from_pretrained(s1.CKPT, dtype=torch.bfloat16, device_map="cuda:0").eval()
    t0, n = time.time(), 0
    with open(out, "a") as f:
        for r in rows:
            if r["id"] in done:
                continue
            rec = {"id": r["id"], "prompt": "S1E"}
            try:
                pil = Image.open(r["image"]).convert("RGB")
                W, H = pil.size
                msgs = [{"role": "user", "content": [{"type": "image", "image": pil},
                                                     {"type": "text", "text": PROMPT_S1E.format(expr=r["expression"])}]}]
                inp = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, return_dict=True,
                                               return_tensors="pt").to("cuda:0")
                with torch.no_grad():
                    o = model.generate(**inp, max_new_tokens=s1.MAX_NEW, do_sample=False)
                gen = o[0][inp["input_ids"].shape[1]:]
                txt = proc.decode(gen, skip_special_tokens=True)
                nb = s1.parse_boxes(txt)
                rec.update({"vlm_boxes": [[b[0] / 1000 * W, b[1] / 1000 * H, b[2] / 1000 * W, b[3] / 1000 * H] for b in (nb or [])],
                            "parsed": nb is not None, "raw": txt[:300], "n_new_tokens": int(gen.shape[0]), "error": None})
                if [W, H] != [r["width"], r["height"]]:
                    rec["error"] = f"image size {[W, H]} differs from the manifest"
            except Exception as e:
                msg = f"{type(e).__name__}: {e}"[:300]
                traceback.print_exc()
                if "out of memory" in str(e).lower() or "CUDA error" in str(e):
                    print(f"[FATAL] {msg}; row {r['id']} not recorded", flush=True)
                    sys.exit(3)
                rec.update({"vlm_boxes": [], "error": msg})
            f.write(json.dumps(rec) + "\n"); f.flush()
            n += 1
            if n % 100 == 0:
                print(f"{n} rows, {(time.time() - t0) / n:.2f} s per row", flush=True)
    print(f"done: {n} rows in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
