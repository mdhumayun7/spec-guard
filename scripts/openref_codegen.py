#!/usr/bin/env python
"""E17 S4: generate programs for OpenRef queries with the Phase 1 / E7 generator.

The generation loop is codegen_analysis.main() (vipergpt_repro, the code every archived
program was produced by) with only the query source replaced: queries come from the
E17 manifest instead of a REFER split. Tokenizer (left padding, pad = eos if unset),
bf16 weights, chat template, greedy decoding, max_new_tokens, batch size and code
extraction are unchanged; extract() and parse_program() are imported, not copied.
Runs in the vipergpt env with PYTHONPATH=<vipergpt>/src.

  python scripts/openref_codegen.py --model deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct \
      --batch-size 2 --set test --prompt prompts/api_depth_desc_c5l.prompt
"""
import argparse, collections, json, os, sys, time
from pathlib import Path

from vipergpt_repro.eval.codegen_analysis import extract, parse_program, is_spatial

REPO = Path(__file__).resolve().parents[1]


def done_ids(path):
    ids, good = set(), []
    if path.exists():
        for line in open(path):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                print("[resume] dropping partial last line", flush=True); break
            good.append(line); ids.add(r["id"])
        with open(path, "w") as fh:
            fh.writelines(good)
    return ids


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--set", choices=["dev", "test"], required=True)
    p.add_argument("--cats", default="ordinal,multi,single")
    p.add_argument("--limit-per-cat", type=int, default=0)
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--max-new-tokens", type=int, default=320)
    p.add_argument("--outdir", default="results/e17/s4_programs")
    p.add_argument("--manifest", default=None,
                   help="E27: read queries from this manifest instead of openref_e17_<set>.jsonl; "
                        "the tag then starts with the manifest stem. The default is unchanged")
    a = p.parse_args()

    cats = a.cats.split(",")
    man_path = Path(a.manifest) if a.manifest else REPO / f"eval/sample_ids/openref_e17_{a.set}.jsonl"
    rows = [json.loads(l) for l in open(man_path)]
    rows = [r for r in rows if r["category"] in cats]
    if a.limit_per_cat:
        seen, keep = collections.Counter(), []
        for r in rows:
            if seen[r["category"]] < a.limit_per_cat:
                keep.append(r); seen[r["category"]] += 1
        rows = keep
    short = a.model.split("/")[-1].replace("Qwen2.5-Coder-", "").replace("-Instruct", "")
    ptag = Path(a.prompt).stem.replace("api_", "").replace("api", "base")
    head = man_path.stem.replace("openref_", "") if a.manifest else a.set
    tag = f"{head}{'_lim%d' % a.limit_per_cat if a.limit_per_cat else ''}_{short}_{ptag}_greedy"
    out_dir = REPO / a.outdir
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{tag}_programs.jsonl"
    have = done_ids(dest)
    todo = [r for r in rows if r["id"] not in have]
    print(f"tag={tag} rows={len(rows)} done={len(have)} todo={len(todo)} out={dest}", flush=True)
    if not todo:
        print(f"generated 0 skipped {len(have)} failed 0"); return 0

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    assert torch.cuda.is_available(), "no GPU"
    tpl = Path(a.prompt).read_text()
    assert "INSERT_QUERY_HERE" in tpl
    tok = AutoTokenizer.from_pretrained(a.model, padding_side="left",
                                        trust_remote_code=("OpenCoder" in a.model))
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    try:
        model = AutoModelForCausalLM.from_pretrained(
            a.model, dtype=torch.bfloat16, device_map="auto", trust_remote_code=("OpenCoder" in a.model))
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(
            a.model, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=("OpenCoder" in a.model))
    model.eval()
    torch.cuda.reset_peak_memory_stats()

    t0, n = time.time(), 0
    with open(dest, "a") as fh:
        for i in range(0, len(todo), a.batch_size):
            chunk = todo[i:i + a.batch_size]
            prompts = [tok.apply_chat_template(
                [{"role": "user", "content": tpl.replace("INSERT_QUERY_HERE", r["expression"])}],
                tokenize=False, add_generation_prompt=True) for r in chunk]
            enc = tok(prompts, return_tensors="pt", padding=True).to(model.device)
            ts = time.time()
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=a.max_new_tokens,
                                     pad_token_id=tok.pad_token_id, do_sample=False)
            dt = (time.time() - ts) / len(chunk)
            for j, r in enumerate(chunk):
                new = gen[j][enc["input_ids"].shape[1]:]
                txt = tok.decode(new, skip_special_tokens=True)
                prog = extract(txt)
                n_new = int((new != tok.pad_token_id).sum())
                fh.write(json.dumps({"id": r["id"], "category": r["category"],
                                     "query": r["expression"], "program": prog,
                                     "is_spatial": is_spatial(r["expression"]),
                                     "n_new_tokens": n_new,
                                     "hit_max_new": n_new >= a.max_new_tokens,
                                     "gen_latency_s": round(dt, 3),
                                     **parse_program(prog)}) + "\n")
                n += 1
            fh.flush()
            if (i // a.batch_size) % 25 == 0:
                print(f"    {min(i + a.batch_size, len(todo))}/{len(todo)}  {time.time()-t0:.0f}s", flush=True)
    meta = {"model": a.model, "prompt": a.prompt, "set": a.set, "tag": tag, "manifest": str(man_path.name),
            "max_new_tokens": a.max_new_tokens, "batch_size": a.batch_size, "decoding": "greedy",
            "peak_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "elapsed_s_this_run": round(time.time() - t0, 1)}
    json.dump(meta, open(out_dir / f"{tag}_meta.json", "w"), indent=1)
    print(json.dumps(meta, indent=1))
    print(f"generated {n} skipped {len(have)} failed 0", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
