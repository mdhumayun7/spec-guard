"""Spec-Guard D1 pipeline: the E28 router, run on one image and one query, with a full audit record.

This module is shared by deploy/app.py (interactive demo) and deploy/bench.py (latency table and
parity check). It imports the experiment code instead of copying it, so the demo and the paper
cannot disagree (roadmap Section 16.3):
  - normaliser prompt and route: scripts/e27_rule.read_normalised, scripts/e28_route.preserved and
    template_program (E27 amendment 1, E28 amendment 1);
  - program writer: prompts/api_depth_desc_c5g.prompt and vipergpt_repro extract() (E25);
  - execution: specguard.api.executor.execute_program with the E25 primitives, the modern stack and
    the SAM 3 threshold of results/e17/selection.json; result conversion from scripts/openref_execute;
  - Spec-Guard checks: specguard.guard.checks g1, g2, g4 (specified 2 November);
  - VLM comparison: the frozen S1 prompt and parser of scripts/openref_qwen3vl.py.
Two calls are re-implemented in a few lines because the experiment scripts keep them inside main():
the greedy chat-template generation call and the namespace patch that adds the primitives. Both are
checked against archived outputs by deploy/bench.py (parity control).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (REPO / "src", REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import yaml  # noqa: E402

from e27_rule import read_normalised  # noqa: E402
from e28_route import preserved, template_program  # noqa: E402
from specguard.guard.checks import g1_fires, g2_fires, g4_fires  # noqa: E402


def load_config(path=REPO / "configs/deploy.yaml"):
    cfg = yaml.safe_load(open(path))
    cfg["tau"] = float(json.load(open(REPO / cfg["detector"]["selection_file"]))["tau"])
    return cfg


def git_commit():
    try:
        head = (REPO / ".git/HEAD").read_text().strip()
        if head.startswith("ref:"):
            return (REPO / ".git" / head.split()[1]).read_text().strip()[:7]
        return head[:7]
    except OSError:
        return "unknown"


class Pipeline:
    """Loads every model once (cold start is timed) and answers queries."""

    def __init__(self, cfg, with_vlm=False, mock=False, generate_fn=None, coders=("qwen",)):
        self.cfg, self.mock, self.with_vlm = cfg, mock, with_vlm
        self.cold = {}
        t0 = time.time()
        self.prompts = {k: (REPO / v).read_text() for k, v in cfg["prompts"].items()}
        self.prompts_refcoco = {k: (REPO / v).read_text() for k, v in cfg["prompts_refcoco"].items()}
        for k, v in {**self.prompts, **self.prompts_refcoco}.items():
            assert "INSERT_QUERY_HERE" in v, f"{k} prompt has no INSERT_QUERY_HERE"
        if cfg.get("vipergpt_src") and cfg["vipergpt_src"] not in sys.path:
            sys.path.insert(0, cfg["vipergpt_src"])
        assert "qwen" in coders, "the normaliser (E27, E28) needs Qwen2.5-Coder-7B"
        self.gens = {}
        if generate_fn is not None:                  # tests only
            self.extract = lambda txt: txt
            self.gens = {k: generate_fn for k in coders}
        else:
            from vipergpt_repro.eval.codegen_analysis import extract
            self.extract = extract
            for k in coders:
                t = time.time()
                self.gens[k] = self._load_coder(cfg["coders"][k]["name"])
                self.cold[f"coder_{k}_s"] = round(time.time() - t, 2)
        self._gen = self.gens["qwen"]
        self.cold["coders_s"] = round(time.time() - t0, 2)

        t1 = time.time()
        import specguard.api.executor as ex
        from specguard.api import grouping
        from specguard.api.vision_bus import ModuleBus
        from specguard.eval.execute_refcoco import _D
        base = ex.build_namespace

        def ns_with_grouping(bus):               # as scripts/openref_execute.py --primitives grouping
            ns = base(bus)
            ns["group_lines"] = grouping.group_lines
            ns["order_from"] = grouping.order_from
            return ns
        ex.build_namespace = ns_with_grouping
        # The executor's timeout uses SIGALRM, which Python allows only in the main thread; Gradio
        # runs handlers in worker threads. The executor is left unchanged: it is given a signal
        # namespace without SIGALRM (so it skips the alarm) and the timeout is enforced here with a
        # watchdog thread instead (_execute below).
        import types
        ex.signal = types.SimpleNamespace()
        self._ex = ex
        store = os.path.expanduser("~/hpc-prog/humayun/vipergpt_store")
        self.bus = ModuleBus(cfg=_D({
            "paths": {"pretrained_models": os.path.join(store, "pretrained_models")},
            "detect_thresholds": {"glip": 0.2, "sam3": cfg["tau"]}, "stack": "modern",
            "load_models": {"glip": True, "clip": True, "depth": True, "xvlm": False, "blip2": False, "llm_qa": False},
            "crop_larger_margin": False, "ratio_box_area_to_image_area": 0.0, "device": "cuda:0",
            "max_detections": 0, "find_nms_iou": 0.0}), mock=mock)
        self.trace = []
        call = self.bus.call

        def traced(name, *args):
            ts = time.time()
            out = call(name, *args)
            arg = next((a for a in args if isinstance(a, str)), None)
            self.trace.append({"call": name, "argument": arg, "n_out": len(out) if hasattr(out, "__len__") else None,
                               "ms": round(1000 * (time.time() - ts), 1)})
            return out
        self.bus.call = traced
        self.cold["perception_s"] = round(time.time() - t1, 2)

        self.vlm = None
        if with_vlm and not mock:
            t2 = time.time()
            self._load_vlm()
            self.cold["vlm_s"] = round(time.time() - t2, 2)
        self.cold["total_s"] = round(time.time() - t0, 2)

    # ------------------------------------------------------------------ models
    def _load_coder(self, name):
        """One code model, loaded as scripts/openref_codegen.py loads it (bf16, greedy, chat template)."""
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(name, padding_side="left")
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        try:
            model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16, device_map="cuda:0").eval()
        except TypeError:
            model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.bfloat16, device_map="cuda:0").eval()

        def gen(prompt_text, max_new):
            msgs = [{"role": "user", "content": prompt_text}]
            text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok([text], return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=tok.pad_token_id)
            return tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
        return gen

    def _load_vlm(self):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        import openref_qwen3vl as s1
        self.s1 = s1
        self.vlm_proc = AutoProcessor.from_pretrained(s1.CKPT)
        self.vlm = AutoModelForImageTextToText.from_pretrained(s1.CKPT, dtype=torch.bfloat16, device_map="cuda:0").eval()

    def _execute(self, program, image, timeout_s):
        """execute_program in a watchdog thread: same namespace and result, timeout without SIGALRM.
        A program still running at the timeout is abandoned (daemon thread) and reported as a timeout."""
        import threading
        box = {}

        def work():
            box["res"] = self._ex.execute_program(program, image, self.bus, timeout_s=timeout_s)
        th = threading.Thread(target=work, daemon=True)
        th.start()
        th.join(timeout_s)
        if th.is_alive() or "res" not in box:
            return self._ex.ExecResult(None, f"timeout after {timeout_s}s", program)
        return box["res"]

    # ------------------------------------------------------------------ query
    def check_inputs(self, pil, query):
        lim = self.cfg["limits"]
        if pil is None or not query or not query.strip():
            raise ValueError("an image and a query are required")
        if len(query) > lim["max_query_chars"]:
            raise ValueError(f"query longer than {lim['max_query_chars']} characters")
        W, H = pil.size
        if W * H > lim["max_image_pixels"] or max(W, H) > lim["max_image_side"]:
            raise ValueError("image larger than the configured limit")

    def run(self, pil, query, spec_guard_fallback=False, compare_vlm=False, writer="qwen"):
        import numpy as np
        from openref_execute import convert
        self.check_inputs(pil, query)
        pil = pil.convert("RGB")
        W, H = pil.size
        rec = {"mode": "openref", "writer": writer, "query": query, "image_size": [W, H], "commit": git_commit(), "stages_ms": {}}
        cuda = None
        if not self.mock:
            import torch
            cuda = torch.cuda
            cuda.reset_peak_memory_stats()
        t_all = time.time()

        t = time.time()                                    # 1. normaliser (E27 prompt)
        raw = self._gen(self.prompts["normaliser"].replace("INSERT_QUERY_HERE", query), self.cfg["decoding"]["normaliser_max_new_tokens"])
        line = next((s.strip() for s in raw.strip().splitlines() if s.strip()), "")
        line = line[len("Answer:"):].strip() if line.startswith("Answer:") else line
        rec["stages_ms"]["normaliser"] = round(1000 * (time.time() - t), 1)
        rec["normalised"] = line

        t = time.time()                                    # 2. route (E28, amendment 1)
        tmpl, how = read_normalised(line)
        keep = tmpl is not None and preserved(query, tmpl)
        rec["route"] = "T" if keep else "P"
        rec["route_reason"] = ("template read and stated in the query" if keep else
                               "normaliser line not read by the E17 parser" if tmpl is None else
                               "query-preservation check failed: the template states something the query does not")
        rec["template"] = tmpl and {"noun": tmpl["noun"], "clauses": [list(c) for c in tmpl["clauses"]], "read": how}
        rec["stages_ms"]["route"] = round(1000 * (time.time() - t), 1)

        t = time.time()                                    # 3. program
        if keep:
            program, source = template_program(tmpl), "template program (no language model)"
        else:
            if writer not in self.gens:
                raise ValueError(f"program writer {writer} is not loaded in this session")
            raw_p = self.gens[writer](self.prompts["program"].replace("INSERT_QUERY_HERE", query), self.cfg["decoding"]["program_max_new_tokens"])
            program = self.extract(raw_p)
            if writer == "deepseek":     # E17 amendment 3 rule, applied to every DeepSeek program in E25 to E29
                from e17_strip_doctest import strip
                program = strip(program)
            source = f"generated by {self.cfg['coders'][writer]['label']} with prompt C5-G"
        rec["program"], rec["program_source"] = program, source
        rec["stages_ms"]["program"] = round(1000 * (time.time() - t), 1)

        g1, g1r = g1_fires(program)                        # 4. Spec-Guard checks before execution
        if keep:   # G2 checks a generated program's find() arguments; a template program is built from the parse
            g2, g2r = False, "not applicable: template program built from the parsed query"
        else:
            g2, g2r = g2_fires(program, query)
        rec["spec_guard"] = {"G1 output contract": {"fires": g1, "reason": g1r or "passed"},
                             "G2 query preservation in find()": {"fires": g2, "reason": g2r or "passed"}}

        t = time.time()                                    # 5. execution with live SAM 3
        self.trace = []
        chw = __import__("torch").from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32")) if not self.mock \
            else np.asarray(pil).transpose(2, 0, 1).astype("float32")
        res = self._execute(program, chw, self.cfg["execution"]["timeout_s"])
        kind, boxes, n_items, n_drop = convert(res.result, res.error, H)
        rec["stages_ms"]["execution"] = round(1000 * (time.time() - t), 1)
        rec["execution"] = {"kind": kind, "error": res.error, "n_items": n_items, "n_dropped": n_drop}
        rec["trace"] = list(self.trace)
        g4, g4r = g4_fires(kind, boxes[0] if boxes else None, W, H)
        rec["spec_guard"]["G4 fallback condition (single referent)"] = {
            "fires": g4, "reason": (g4r or "passed") + ("; a list answer is expected for multi-target expressions" if kind == "list" else "")}

        final, used_fallback = boxes, False                # 6. optional single-referent Spec-Guard
        if spec_guard_fallback and (g1 or g2 or g4):
            t = time.time()
            det = self.bus.call("find", chw, query)
            final = [[float(l), float(H - u), float(r), float(H - lo)] for (l, lo, r, u) in det[:1]]
            used_fallback = True
            rec["stages_ms"]["fallback"] = round(1000 * (time.time() - t), 1)
        rec["answer_boxes"], rec["fallback_used"] = final, used_fallback

        if compare_vlm and self.vlm is not None:           # 7. optional Qwen3-VL-8B, frozen S1 prompt
            t = time.time()
            rec["vlm"] = self._vlm(pil, query, W, H)
            rec["stages_ms"]["vlm"] = round(1000 * (time.time() - t), 1)

        rec["total_ms"] = round(1000 * (time.time() - t_all), 1)
        rec["peak_gpu_mib"] = round(cuda.max_memory_allocated() / 2**20) if cuda else None
        return rec


    def _vlm(self, pil, query, W, H):
        """Qwen3-VL-8B with the frozen S1 prompt and parser of scripts/openref_qwen3vl.py (E17)."""
        import torch
        msgs = [{"role": "user", "content": [{"type": "image", "image": pil},
                                             {"type": "text", "text": self.s1.PROMPT.format(expr=query)}]}]
        inp = self.vlm_proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                                return_dict=True, return_tensors="pt").to("cuda:0")
        with torch.no_grad():
            out = self.vlm.generate(**inp, max_new_tokens=self.s1.MAX_NEW, do_sample=False)
        txt = self.vlm_proc.decode(out[0][inp["input_ids"].shape[1]:], skip_special_tokens=True)
        nb = self.s1.parse_boxes(txt) or []
        return {"boxes": [[b[0] / 1000 * W, b[1] / 1000 * H, b[2] / 1000 * W, b[3] / 1000 * H] for b in nb], "raw": txt[:500]}

    # ------------------------------------------------------------------ RefCOCO single-referent mode
    def _sam3(self):
        return getattr(self.bus, "_loaded", {}).get("sam3")

    def _with_threshold(self, thr, fn):
        """Run fn with the SAM 3 threshold set to thr, then restore the session value."""
        d = self._sam3()
        old = d.threshold if d is not None else None
        if d is not None:
            d.threshold = thr
        try:
            return fn()
        finally:
            if d is not None:
                d.threshold = old

    def _proptest(self, code, chw, box, H, timeout_s):
        """scripts/proptest_exec.run_test on the program's patch, unchanged; its SIGALRM timeout is
        replaced by a watchdog thread because the server runs handlers outside the main thread."""
        import threading
        import types
        import proptest_exec as pe
        from specguard.api.executor import _SAFE_BUILTINS
        from specguard.api.image_patch import ImagePatch
        pe.signal = types.SimpleNamespace(SIGALRM=None, signal=lambda *a: None, alarm=lambda *a: None)
        x0, y0, x1, y1 = (int(round(v)) for v in box)
        patch = ImagePatch(chw, x0, H - y1, x1, H - y0, bus=self.bus)
        res = {}

        def work():
            res["r"] = pe.run_test(code, patch, dict(_SAFE_BUILTINS), timeout_s)
        th = threading.Thread(target=work, daemon=True)
        th.start()
        th.join(timeout_s)
        return res.get("r", ("test_error", "timeout"))

    def run_refcoco(self, pil, query, writer="deepseek", condition="c5", proptest=True, compare_vlm=False):
        """E24 Spec-Guard on one image: program (prompt C1 to C5, modern stack, SAM 3 at 0.3 as in
        E7 and E24), whole-image rule, PropTest-style property test (DeepSeek-Coder-V2-Lite,
        prompts/proptest_refcoco.prompt, E22), fallback to the corrected detector-only answer B0
        (top detection for the full expression, E14). Route rule identical to scripts/e24_analyze.py."""
        import numpy as np
        from openref_execute import convert
        from proptest_extract import extract_test
        self.check_inputs(pil, query)
        if writer not in self.gens:
            raise ValueError(f"program writer {writer} is not loaded in this session")
        if condition not in self.prompts_refcoco:
            raise ValueError("unknown prompt condition")
        pil = pil.convert("RGB")
        W, H = pil.size
        rc = self.cfg["refcoco"]
        rec = {"mode": "refcoco", "writer": writer, "condition": condition, "query": query, "image_size": [W, H],
               "commit": git_commit(), "stages_ms": {}}
        cuda = None
        if not self.mock:
            import torch
            cuda = torch.cuda
            cuda.reset_peak_memory_stats()
        t_all = time.time()
        chw = __import__("torch").from_numpy(np.asarray(pil).transpose(2, 0, 1).astype("float32")) if not self.mock \
            else np.asarray(pil).transpose(2, 0, 1).astype("float32")

        t = time.time()                                    # 1. program
        raw = self.gens[writer](self.prompts_refcoco[condition].replace("INSERT_QUERY_HERE", query), rc["program_max_new_tokens"])
        program = self.extract(raw)
        rec["program"] = program
        rec["program_source"] = f"generated by {self.cfg['coders'][writer]['label']} with prompt {condition.upper()}"
        rec["stages_ms"]["program"] = round(1000 * (time.time() - t), 1)
        g1, g1r = g1_fires(program)
        g2, g2r = g2_fires(program, query)

        t = time.time()                                    # 2. execution, modern stack, SAM 3 at 0.3
        self.trace = []
        res = self._with_threshold(rc["sam3_threshold"], lambda: self._execute(program, chw, self.cfg["execution"]["timeout_s"]))
        kind, boxes, _, _ = convert(res.result, res.error, H)
        rec["stages_ms"]["execution"] = round(1000 * (time.time() - t), 1)
        rec["execution"] = {"kind": kind, "error": res.error}
        rec["trace"] = list(self.trace)
        box = boxes[0] if kind == "patch" else None
        whole = box is not None and all(abs(u - v) <= 1 for u, v in zip(box, [0, 0, W, H]))

        test_code, outcome, detail = None, None, None     # 3. property test
        if proptest and "deepseek" in self.gens:
            t = time.time()
            raw_t = self.gens["deepseek"](self.prompts_refcoco["proptest"].replace("INSERT_QUERY_HERE", query), rc["proptest_max_new_tokens"])
            test_code = extract_test(raw_t)
            rec["stages_ms"]["test generation"] = round(1000 * (time.time() - t), 1)
            t = time.time()
            if box is None or res.error:
                outcome, detail = "program_fail", res.error
            elif not test_code:
                outcome = "no_test"
            else:
                outcome, detail = self._with_threshold(rc["sam3_threshold"], lambda: self._proptest(test_code, chw, box, H, rc["test_timeout_s"]))
            rec["stages_ms"]["test execution"] = round(1000 * (time.time() - t), 1)
        elif box is None or res.error:
            outcome, detail = "program_fail", res.error
        rec["property_test"] = {"code": test_code, "outcome": outcome, "detail": detail,
                                "generated": bool(proptest and "deepseek" in self.gens)}

        t = time.time()                                    # 4. corrected B0: top detection, threshold 0
        self.trace_b0 = []
        det = self._with_threshold(0.0, lambda: self.bus.call("find", chw, query))
        b0 = [[float(l), float(H - u), float(r), float(H - lo)] for (l, lo, r, u) in det[:1]]
        rec["b0_box"] = b0[0] if b0 else None
        # Diagnostic only (not part of the method): the detector's five best candidates and scores,
        # so a wrong detector answer can be read off the screen.
        sc = list(getattr(self._sam3(), "last_scores", []) or [])
        rec["b0_candidates"] = [{"box": [float(l), float(H - u), float(r), float(H - lo)], "score": float(sc[k]) if k < len(sc) else None}
                                for k, (l, lo, r, u) in enumerate(det[:5])]
        rec["stages_ms"]["detector only"] = round(1000 * (time.time() - t), 1)

        routes = {"program_fail", "no_test", "test_error", "assert_fail"}
        why = []
        if whole:
            why.append("the program returned the whole image")
        if outcome in routes:
            why.append({"program_fail": "the program failed or returned no patch", "no_test": "no property test was generated",
                        "test_error": "the property test raised an error", "assert_fail": "the property test failed"}[outcome])
        # With the property test: E24 "both" (test outcome or whole image). Without it: the E21 rule alone.
        routed = bool(why) if rec["property_test"]["generated"] else whole
        rec["spec_guard"] = {
            "G1 output contract": {"fires": g1, "reason": g1r or "passed"},
            "G2 query preservation in find()": {"fires": g2, "reason": g2r or "passed"},
            "Whole-image rule (G4, E21)": {"fires": whole, "reason": "the patch covers the whole image" if whole else "passed"},
            "Property test (E22)": {"fires": outcome in routes, "reason": (outcome or "not run") + (f": {detail}" if detail else "")
                                    if rec["property_test"]["generated"] else "not applicable: DeepSeek-Coder-V2-Lite is not loaded"},
        }
        rec["routed"], rec["route_reasons"] = routed, why
        rec["program_box"] = box
        rec["answer_boxes"] = [rec["b0_box"]] if routed and rec["b0_box"] else ([box] if box else [])
        rec["fallback_used"] = routed
        rec["route"] = "B0" if routed else "program"
        rec["route_reason"] = "; ".join(why) if why else "every check passed"
        if compare_vlm and self.vlm is not None:
            t = time.time()
            rec["vlm"] = self._vlm(pil, query, W, H)
            rec["stages_ms"]["vlm"] = round(1000 * (time.time() - t), 1)
        rec["total_ms"] = round(1000 * (time.time() - t_all), 1)
        rec["peak_gpu_mib"] = round(cuda.max_memory_allocated() / 2**20) if cuda else None
        return rec


def draw(pil, rec):
    """Answer boxes in green labelled Spec-Guard; VLM boxes in orange labelled Qwen3-VL. Labels carry
    the meaning, so colour is not the only cue."""
    from PIL import ImageDraw
    im = pil.convert("RGB").copy()
    d = ImageDraw.Draw(im)
    w = max(2, round(min(im.size) / 200))
    for b in rec.get("vlm", {}).get("boxes", []):
        d.rectangle(b, outline=(230, 120, 20), width=w)
        d.text((b[0] + 3, b[3] - 14), "Qwen3-VL", fill=(230, 120, 20))
    for i, b in enumerate(rec.get("answer_boxes", [])):
        d.rectangle(b, outline=(20, 160, 60), width=w + 1)
        d.text((b[0] + 3, b[1] + 3), f"Spec-Guard {i + 1}" if len(rec["answer_boxes"]) > 1 else "Spec-Guard", fill=(20, 160, 60))
    return im
