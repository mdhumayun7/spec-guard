#!/usr/bin/env python
"""E22 (D36): generate a PropTest-style property test per RefCOCO query.

Same tokenizer settings, chat template, bf16 weights and greedy decoding as the program
generator (scripts/openref_codegen.py); queries in the order of load_refcoco, so the index joins
the program records. Output: results/e22/tests_<version>_<split>[_limN].jsonl, resumable.
Runs in the vipergpt env.

  python scripts/proptest_gen.py --version refcoco --split val
"""
import argparse, json, os, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from proptest_extract import extract_test  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct")
    ap.add_argument("--prompt", default="prompts/proptest_refcoco.prompt")
    ap.add_argument("--version", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--max-new-tokens", type=int, default=192)
    ap.add_argument("--store", default=os.path.expanduser("~/hpc-prog/humayun/vipergpt_store"))
    a = ap.parse_args()

    from specguard.eval.execute_refcoco import load_refcoco
    gts = load_refcoco(os.path.join(a.store, "data"), a.version, a.split)
    n = min(a.limit, len(gts)) if a.limit else len(gts)
    tag = f"{a.version}_{a.split}" + (f"_lim{a.limit}" if a.limit else "")
    dest = REPO / f"results/e22/tests_{tag}.jsonl"
    dest.parent.mkdir(parents=True, exist_ok=True)
    done, good = set(), []
    if dest.exists():
        for line in open(dest):
            try:
                r = json.loads(line); done.add(r["index"]); good.append(line)
            except json.JSONDecodeError:
                break
        open(dest, "w").writelines(good)
    todo = [i for i in range(n) if i not in done]
    print(f"tag={tag} n={n} done={len(done)} todo={len(todo)} out={dest}", flush=True)
    if not todo:
        return 0

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    assert torch.cuda.is_available(), "no GPU"
    tpl = (REPO / a.prompt).read_text()
    assert "INSERT_QUERY_HERE" in tpl
    tok = AutoTokenizer.from_pretrained(a.model, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    try:
        model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map="auto")
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, device_map="auto")
    model.eval()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    with open(dest, "a") as fh:
        for s in range(0, len(todo), a.batch_size):
            chunk = todo[s:s + a.batch_size]
            prompts = [tok.apply_chat_template(
                [{"role": "user", "content": tpl.replace("INSERT_QUERY_HERE", gts[i]["query"])}],
                tokenize=False, add_generation_prompt=True) for i in chunk]
            enc = tok(prompts, return_tensors="pt", padding=True).to(model.device)
            ts = time.time()
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=a.max_new_tokens,
                                     pad_token_id=tok.pad_token_id, do_sample=False)
            dt = (time.time() - ts) / len(chunk)
            for j, i in enumerate(chunk):
                new = gen[j][enc["input_ids"].shape[1]:]
                txt = tok.decode(new, skip_special_tokens=True)
                n_new = int((new != tok.pad_token_id).sum())
                fh.write(json.dumps({"index": i, "query": gts[i]["query"], "test": extract_test(txt),
                                     "raw": txt[:1500], "n_new_tokens": n_new,
                                     "hit_max_new": n_new >= a.max_new_tokens,
                                     "gen_latency_s": round(dt, 3)}) + "\n")
            fh.flush()
            if (s // a.batch_size) % 200 == 0:
                print(f"    {s + len(chunk)}/{len(todo)}  {time.time()-t0:.0f}s", flush=True)
    meta = {"tag": tag, "model": a.model, "prompt": a.prompt, "batch_size": a.batch_size,
            "max_new_tokens": a.max_new_tokens, "n": n,
            "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "elapsed_s_this_run": round(time.time() - t0, 1)}
    json.dump(meta, open(dest.with_name(f"tests_{tag}_meta.json"), "w"), indent=1)
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
