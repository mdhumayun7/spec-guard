#!/usr/bin/env python
"""E27 baseline S3-N, step 1: an LLM rewrites each expression into the E17 template format.

The same code model as the primary generator (Qwen2.5-Coder-7B-Instruct), greedy decoding, the
chat template and the prompt prompts/e27_normalise.prompt (format description and three examples
whose phrasing differs from the E27 grammar and whose nouns do not occur in OpenRef ordinals).
The first line of the answer is kept. Step 2, scripts/e27_rule.py s3n, reads it with the unchanged
E17 parser and applies the E17 rule. Runs in the vipergpt env. Resumable.
Usage: python scripts/e27_normalise.py --manifest eval/sample_ids/openref_e27_test.jsonl
"""
import argparse
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"
PROMPT = REPO / "prompts/e27_normalise.prompt"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--outdir", default="results/e27/s3n")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=48)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.manifest)]
    out = REPO / a.outdir
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(a.manifest).stem.replace("openref_", "")
    dest = out / f"{stem}_normalised.jsonl"
    have = set()
    if dest.exists():
        good = []
        for line in open(dest):
            try:
                have.add(json.loads(line)["id"]); good.append(line)
            except json.JSONDecodeError:
                break
        dest.write_text("".join(good))
    todo = [r for r in rows if r["id"] not in have]
    print(f"rows={len(rows)} done={len(have)} todo={len(todo)} out={dest}", flush=True)
    if not todo:
        return 0
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    assert torch.cuda.is_available(), "no GPU"
    tpl = PROMPT.read_text()
    assert "INSERT_QUERY_HERE" in tpl
    tok = AutoTokenizer.from_pretrained(MODEL, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    try:
        model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="auto").eval()
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, device_map="auto").eval()
    t0 = time.time()
    with open(dest, "a") as fh:
        for i in range(0, len(todo), a.batch_size):
            chunk = todo[i:i + a.batch_size]
            prompts = [tok.apply_chat_template([{"role": "user", "content": tpl.replace("INSERT_QUERY_HERE", r["expression"])}],
                                               tokenize=False, add_generation_prompt=True) for r in chunk]
            enc = tok(prompts, return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=a.max_new_tokens, do_sample=False, pad_token_id=tok.pad_token_id)
            for j, r in enumerate(chunk):
                txt = tok.decode(gen[j][enc["input_ids"].shape[1]:], skip_special_tokens=True)
                line = next((s.strip() for s in txt.strip().splitlines() if s.strip()), "")
                line = line[len("Answer:"):].strip() if line.startswith("Answer:") else line
                fh.write(json.dumps({"id": r["id"], "expression": r["expression"], "normalised": line,
                                     "raw": txt[:300]}) + "\n")
            fh.flush()
            if (i // a.batch_size) % 25 == 0:
                print(f"    {min(i + a.batch_size, len(todo))}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
    json.dump({"model": MODEL, "prompt": str(PROMPT.relative_to(REPO)), "manifest": Path(a.manifest).name,
               "decoding": "greedy", "max_new_tokens": a.max_new_tokens, "batch_size": a.batch_size,
               "elapsed_s_this_run": round(time.time() - t0, 1)},
              open(out / f"{stem}_normalised_meta.json", "w"), indent=1)
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
