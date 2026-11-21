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

    def __init__(self, cfg, with_vlm=False, mock=False, generate_fn=None):
        self.cfg, self.mock, self.with_vlm = cfg, mock, with_vlm
        self.cold = {}
        t0 = time.time()
        self.prompts = {k: (REPO / v).read_text() for k, v in cfg["prompts"].items()}
        for k, v in self.prompts.items():
            assert "INSERT_QUERY_HERE" in v, f"{k} prompt has no INSERT_QUERY_HERE"
        if cfg.get("vipergpt_src") and cfg["vipergpt_src"] not in sys.path:
            sys.path.insert(0, cfg["vipergpt_src"])
        if generate_fn is not None:                  # tests only
            self._gen, self.extract = generate_fn, (lambda txt: txt)
        else:
            from vipergpt_repro.eval.codegen_analysis import extract
            self.extract = extract
            self._load_coder()
        self.cold["coder_s"] = round(time.time() - t0, 2)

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
    def _load_coder(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        name = self.cfg["models"]["coder"]
        self.tok = AutoTokenizer.from_pretrained(name, padding_side="left")
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        try:
            self.model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16, device_map="cuda:0").eval()
        except TypeError:
            self.model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.bfloat16, device_map="cuda:0").eval()

        def gen(prompt_text, max_new):
            msgs = [{"role": "user", "content": prompt_text}]
            text = self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = self.tok([text], return_tensors="pt", padding=True).to(self.model.device)
            with torch.no_grad():
                out = self.model.generate(**enc, max_new_tokens=max_new, do_sample=False,
                                          pad_token_id=self.tok.pad_token_id)
            return self.tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
        self._gen = gen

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

    def run(self, pil, query, spec_guard_fallback=False, compare_vlm=False):
        import numpy as np
        from openref_execute import convert
        self.check_inputs(pil, query)
        pil = pil.convert("RGB")
        W, H = pil.size
        rec = {"query": query, "image_size": [W, H], "commit": git_commit(), "stages_ms": {}}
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
            raw_p = self._gen(self.prompts["program"].replace("INSERT_QUERY_HERE", query), self.cfg["decoding"]["program_max_new_tokens"])
            program, source = self.extract(raw_p), "generated by Qwen2.5-Coder-7B with prompt C5-G"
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
            import torch
            t = time.time()
            msgs = [{"role": "user", "content": [{"type": "image", "image": pil},
                                                 {"type": "text", "text": self.s1.PROMPT.format(expr=query)}]}]
            inp = self.vlm_proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                                    return_dict=True, return_tensors="pt").to("cuda:0")
            with torch.no_grad():
                out = self.vlm.generate(**inp, max_new_tokens=self.s1.MAX_NEW, do_sample=False)
            txt = self.vlm_proc.decode(out[0][inp["input_ids"].shape[1]:], skip_special_tokens=True)
            nb = self.s1.parse_boxes(txt) or []
            rec["vlm"] = {"boxes": [[b[0] / 1000 * W, b[1] / 1000 * H, b[2] / 1000 * W, b[3] / 1000 * H] for b in nb],
                          "raw": txt[:500]}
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
