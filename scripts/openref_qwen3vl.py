#!/usr/bin/env python
"""E17 system S1: Qwen3-VL-8B-Instruct direct grounding on OpenRef.

Same checkpoint, dtype and coordinate convention as E9 (normalised 0-1000, D31).
The prompt asks for every matching object, as pre-registered in E17; every box in
the answer is kept. Output is one JSON line per sample, flushed per sample, and the
script resumes from its own output file (a partial last line is truncated).

  python scripts/openref_qwen3vl.py --set test
  python scripts/openref_qwen3vl.py --set dev --limit-per-cat 50   # smoke run
"""
import argparse, ast, collections, json, os, re, sys, time

CKPT = "Qwen/Qwen3-VL-8B-Instruct"
DATA = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store/data/openref")
PROMPT = 'Locate every object that matches the description "{expr}". Report bbox coordinates in JSON format.'
MAX_NEW = 1536
NUM = r"-?\d+(?:\.\d+)?"


def parse_boxes(txt):
    """Return a list of [x0,y0,x1,y1] in the model's 0-1000 frame, or None if unparsable."""
    t = re.sub(r"```(?:json)?", "", txt).replace("```", "").strip()
    obj = None
    for loader in (json.loads, ast.literal_eval):
        try:
            obj = loader(t); break
        except Exception:
            pass
    out = []
    if obj is not None:
        items = obj if isinstance(obj, list) else [obj]
        if len(items) == 4 and all(isinstance(v, (int, float)) for v in items):
            items = [items]
        for it in items:
            if isinstance(it, dict):
                for k in ("bbox_2d", "bbox", "box", "bbox_xyxy"):
                    if k in it and isinstance(it[k], (list, tuple)) and len(it[k]) == 4:
                        out.append([float(v) for v in it[k]]); break
            elif isinstance(it, (list, tuple)) and len(it) == 4 and all(isinstance(v, (int, float)) for v in it):
                out.append([float(v) for v in it])
        return out
    # Unparsable as a whole (for example truncated): recover every complete 4-number list.
    found = re.findall(r"\[\s*(%s)\s*,\s*(%s)\s*,\s*(%s)\s*,\s*(%s)\s*\]" % (NUM, NUM, NUM, NUM), t)
    if found:
        return [[float(v) for v in f] for f in found]
    return None


def load_done(path):
    done = {}
    if not os.path.exists(path):
        return done
    good = 0
    with open(path, "rb") as fh:
        data = fh.read()
    lines = data.split(b"\n")
    for ln in lines:
        if not ln.strip():
            good += len(ln) + 1; continue
        try:
            r = json.loads(ln)
        except Exception:
            break
        done[r["id"]] = r
        good += len(ln) + 1
    good = min(good, len(data))
    if good < len(data):
        with open(path, "r+b") as fh:
            fh.truncate(good)
        print(f"[resume] truncated partial tail at byte {good}", flush=True)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["test", "dev"], required=True)
    ap.add_argument("--cats", default="ordinal,multi,single")
    ap.add_argument("--limit-per-cat", type=int, default=0)
    ap.add_argument("--outdir", default="results/e17/s1_qwen3vl")
    ap.add_argument("--manifest", default=None,
                    help="E27: read samples from this manifest; the tag is then its stem. Default unchanged")
    a = ap.parse_args()

    cats = a.cats.split(",")
    man_path = a.manifest or f"eval/sample_ids/openref_e17_{a.set}.jsonl"
    rows = [json.loads(l) for l in open(man_path)]
    rows = [r for r in rows if r["category"] in cats]
    if a.limit_per_cat:
        seen = collections.Counter(); keep = []
        for r in rows:
            if seen[r["category"]] < a.limit_per_cat:
                keep.append(r); seen[r["category"]] += 1
        rows = keep
    head = os.path.basename(man_path)[:-6].replace("openref_", "") if a.manifest else a.set
    tag = head + (f"_lim{a.limit_per_cat}" if a.limit_per_cat else "")
    os.makedirs(a.outdir, exist_ok=True)
    out_path = f"{a.outdir}/{tag}_preds.jsonl"
    done = load_done(out_path)
    todo = [r for r in rows if r["id"] not in done]
    print(f"set={a.set} cats={cats} rows={len(rows)} done={len(done)} todo={len(todo)} out={out_path}", flush=True)
    if not todo:
        print("generated 0 skipped %d failed 0" % len(done)); return

    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoProcessor
    assert torch.cuda.is_available(), "no GPU"
    print("loading", CKPT, flush=True)
    proc = AutoProcessor.from_pretrained(CKPT)
    model = AutoModelForImageTextToText.from_pretrained(
        CKPT, dtype=torch.bfloat16, device_map="cuda:0").eval()
    torch.cuda.reset_peak_memory_stats()

    n_ok = n_fail = 0; t0 = time.time()
    with open(out_path, "a") as fh:
        for k, r in enumerate(todo):
            ts = time.time()
            try:
                pil = Image.open(os.path.join(DATA, r["image"])).convert("RGB")
                W, H = pil.size
                assert (W, H) == (r["width"], r["height"]), f"size {W,H} vs manifest"
                msgs = [{"role": "user", "content": [
                    {"type": "image", "image": pil},
                    {"type": "text", "text": PROMPT.format(expr=r["expression"])}]}]
                inputs = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                                  return_dict=True, return_tensors="pt").to("cuda:0")
                with torch.no_grad():
                    out = model.generate(**inputs, max_new_tokens=MAX_NEW, do_sample=False)
                gen = out[0][inputs["input_ids"].shape[1]:]
                txt = proc.decode(gen, skip_special_tokens=True)
                nb = parse_boxes(txt)
                boxes = [[b[0] / 1000 * W, b[1] / 1000 * H, b[2] / 1000 * W, b[3] / 1000 * H]
                         for b in (nb or [])]   # D31
                rec = {"id": r["id"], "category": r["category"], "boxes": boxes,
                       "parsed": nb is not None, "n_new_tokens": int(gen.shape[0]),
                       "hit_max_new": int(gen.shape[0]) >= MAX_NEW, "raw": txt[:4000],
                       "latency_s": round(time.time() - ts, 3), "error": None}
                n_ok += 1
            except Exception as e:
                rec = {"id": r["id"], "category": r["category"], "boxes": [], "parsed": False,
                       "error": f"{type(e).__name__}: {e}"[:300]}
                n_fail += 1
            fh.write(json.dumps(rec) + "\n"); fh.flush()
            if (k + 1) % 100 == 0:
                print(f"    {k+1}/{len(todo)}  {time.time()-t0:.0f}s  peak {torch.cuda.max_memory_allocated()/2**20:.0f} MiB", flush=True)

    meta = {"set": a.set, "tag": tag, "manifest": os.path.basename(man_path), "checkpoint": CKPT, "prompt": PROMPT, "max_new_tokens": MAX_NEW,
            "scaling": "normalised 0-1000 (D31)", "rows": len(rows),
            "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "elapsed_s_this_run": round(time.time() - t0, 1)}
    json.dump(meta, open(f"{a.outdir}/{tag}_meta.json", "w"), indent=1)
    print(json.dumps(meta, indent=1))
    print(f"generated {n_ok} skipped {len(done)} failed {n_fail}", flush=True)


if __name__ == "__main__":
    main()
