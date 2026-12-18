#!/usr/bin/env python
"""SurveillanceVQA judge (D54): published SVQA 10_get_score prompts, offline judge model.
Prompts are parsed from the SVQA files with ast (never executed)."""
import argparse, ast, glob, hashlib, json, os, random, statistics, sys, time

DIMS = {"CI": "1_get_score_CI.py", "DO": "2_get_score_DO.py", "CU": "3_get_score_CU.py", "TU": "4_get_score_TU.py"}

def _esc(s):
    return s.replace("{", "{{").replace("}", "}}")

def _template(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return _esc(node.value)
    if isinstance(node, ast.JoinedStr):
        out = []
        for v in node.values:
            if isinstance(v, ast.Constant):
                out.append(_esc(v.value))
            elif (isinstance(v, ast.FormattedValue) and isinstance(v.value, ast.Name)
                  and v.conversion == -1 and v.format_spec is None):
                out.append("{" + v.value.id + "}")
            else:
                raise ValueError("unsupported f-string part")
        return "".join(out)
    raise ValueError("unsupported node " + type(node).__name__)

def load_prompts(score_dir):
    P = {}
    for dim, fn in DIMS.items():
        path = os.path.join(score_dir, fn)
        src = open(path, encoding="utf-8").read()
        a0 = src.index("\ndef get_score(") + 1
        a1 = src.find("\ndef ", a0 + 1)
        seg = src[a0:] if a1 < 0 else src[a0:a1 + 1]  # get_score only: 2_get_score_DO.py is truncated after it
        calls = [n for n in ast.walk(ast.parse(seg)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and n.func.attr == "create"]
        assert len(calls) == 1, (fn, len(calls))
        kw = {k.arg: k.value for k in calls[0].keywords}
        model, temp = ast.literal_eval(kw["model"]), ast.literal_eval(kw["temperature"])
        assert model == "glm-4-flash" and temp == 0.0, (fn, model, temp)
        msgs = []
        for d in kw["messages"].elts:
            vals = dict(zip([ast.literal_eval(k) for k in d.keys], d.values))
            msgs.append((ast.literal_eval(vals["role"]), _template(vals["content"])))
        assert [r for r, _ in msgs] == ["system", "user"], fn
        sys_t, user_t = msgs[0][1].format(), msgs[1][1]
        for f in ("{question}", "{answer}", "{pred}"):
            assert user_t.count(f) == 1, (fn, f)
        P[dim] = dict(system=sys_t, user=user_t, source=fn,
                      source_sha256=hashlib.sha256(src.encode()).hexdigest(), api_model=model, api_temperature=temp)
    return P

def svqa_parse(content):
    try:
        s = int(content.replace("\n", "").strip())
    except ValueError:
        return None
    return s if 0 <= s <= 5 else None

def load_items(test_dir):
    items = []
    for f in sorted(glob.glob(os.path.join(test_dir, "*", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        for cat, lst in d.items():
            for i, qa in enumerate(lst):
                if isinstance(qa, dict) and "Q" in qa and "A" in qa:
                    items.append(dict(file=os.path.relpath(f, test_dir), cat=cat, i=i, Q=str(qa["Q"]), A=str(qa["A"])))
    return items

def smoke_set(items, n, seed):
    rng = random.Random(seed)
    def pick(kind):
        pool = [it for it in items if it["file"].split("/")[0].endswith(kind)]
        rng.shuffle(pool); out, seen = [], set()
        for it in pool:
            if it["file"] not in seen:
                out.append(it); seen.add(it["file"])
            if len(out) == n // 2:
                return out
        raise SystemExit("not enough files for " + kind)
    chosen = pick("_normal") + pick("_abnormal")
    for it in chosen:
        cand = [o for o in items if o["file"] != it["file"] and o["cat"] != it["cat"] and o["A"].strip() != it["A"].strip()]
        it["mismatch_from"] = rng.choice(cand)
    return chosen

class Judge:
    def __init__(self, path, thinking_off):
        import torch
        from transformers import AutoTokenizer
        self.torch, self.thinking_off = torch, thinking_off
        self.tok = AutoTokenizer.from_pretrained(path)
        self.model = None
        self.path = path
    def load_model(self):
        torch = self.torch
        try:
            from transformers import AutoModelForCausalLM
            self.model = AutoModelForCausalLM.from_pretrained(self.path, dtype=torch.bfloat16, device_map="cuda").eval()
        except (ValueError, KeyError):
            from transformers import AutoModelForImageTextToText
            self.model = AutoModelForImageTextToText.from_pretrained(self.path, dtype=torch.bfloat16, device_map="cuda").eval()
    def render(self, system, user):
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        kw = {"enable_thinking": False} if self.thinking_off else {}
        return self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw)
    def generate(self, text):
        torch = self.torch
        enc = self.tok(text, return_tensors="pt", add_special_tokens=False).to("cuda")
        with torch.inference_mode():
            out = self.model.generate(**enc, do_sample=False, max_new_tokens=8)
        return self.tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--score-dir", required=True)
    ap.add_argument("--test-dir", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--full-out", required=True)
    ap.add_argument("--summary-out", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--thinking-off", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="tokenizer and prompts only, no model")
    a = ap.parse_args()

    P = load_prompts(a.score_dir)
    items = load_items(a.test_dir)
    chosen = smoke_set(items, a.n, a.seed)
    print("prompts", list(P), "items", len(items), "chosen", len(chosen), flush=True)
    J = Judge(a.model, a.thinking_off)
    first = J.render(P["CI"]["system"], P["CI"]["user"].format(question=chosen[0]["Q"], answer=chosen[0]["A"], pred=chosen[0]["A"]))
    if a.dry_run:
        print("=== rendered prompt (CI, item 0, identity) ===\n" + first)
        print("parse checks:", [svqa_parse(x) for x in ["4", " 5\n", "4.", "{'score': 4}", "6", "-1"]])
        print("EXIT 0 (dry run)"); return
    J.load_model()
    rows, t0 = [], time.time()
    for k, it in enumerate(chosen):
        for cond, pred in (("identity", it["A"]), ("mismatch", it["mismatch_from"]["A"])):
            for dim, p in P.items():
                raw = J.generate(J.render(p["system"], p["user"].format(question=it["Q"], answer=it["A"], pred=pred)))
                rows.append(dict(file=it["file"], cat=it["cat"], i=it["i"], cond=cond, dim=dim, raw=raw, score=svqa_parse(raw),
                                 mismatch_file=it["mismatch_from"]["file"], mismatch_cat=it["mismatch_from"]["cat"]))
        print(f"{k+1}/{len(chosen)} {time.time()-t0:.0f}s", flush=True)
    summ = {}
    for dim in P:
        for cond in ("identity", "mismatch"):
            sc = [r["score"] for r in rows if r["dim"] == dim and r["cond"] == cond]
            ok = [s for s in sc if s is not None]
            summ[f"{dim}_{cond}"] = dict(n=len(sc), parse_fail=len(sc) - len(ok),
                                         median=statistics.median(ok) if ok else None,
                                         hist={str(v): ok.count(v) for v in range(6)})
    pf = sum(v["parse_fail"] for v in summ.values())
    passed = pf == 0 and all(summ[f"{d}_identity"]["median"] is not None and summ[f"{d}_identity"]["median"] >= 4
                             and summ[f"{d}_mismatch"]["median"] is not None and summ[f"{d}_mismatch"]["median"] <= 1 for d in P)
    meta = dict(tag=a.tag, model=a.model, model_class=type(J.model).__name__, thinking_off=a.thinking_off, seed=a.seed, n_items=len(chosen),
                n_calls=len(rows), decoding="greedy, max_new_tokens 8", parse_fail_total=pf, passed=passed,
                prompt_sources={d: dict(source=p["source"], sha256=p["source_sha256"]) for d, p in P.items()},
                pass_rule="parse_fail 0; median identity >= 4 and median mismatch <= 1 in every dimension (D54)")
    os.makedirs(os.path.dirname(a.full_out), exist_ok=True)
    json.dump(dict(meta=meta, rendered_first_prompt=first, rows=rows), open(a.full_out, "w"), indent=1, ensure_ascii=False)
    os.chmod(a.full_out, 0o600)
    json.dump(dict(meta=meta, summary=summ), open(a.summary_out, "w"), indent=1)
    print("SMOKE", "PASSED" if passed else "FAILED", "parse_fail", pf); print("EXIT 0")

if __name__ == "__main__":
    main()
